# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Read-only check of GitHub repository settings against the conventions (FR-AUD-001..003)."""

from __future__ import annotations

import base64
from collections.abc import Callable
import json
import re
import shutil
import subprocess
from typing import Any

from belaypin.config import AuditConfig

MAIN_RULES = ("deletion", "non_fast_forward", "pull_request", "required_status_checks")
DEV_RULES = ("deletion",)
TAG_RULES = ("deletion", "non_fast_forward", "update")
TAG_PATTERN = "v*"
MANUAL = (
    "check by hand that automatic Copilot code review is off in the account settings "
    "(not readable through the API)"
)

_ECOSYSTEM_RE = re.compile(r"^\s*-\s*package-ecosystem\s*:", re.MULTILINE)
_TARGET_RE = re.compile(r"^\s*target-branch\s*:\s*[\"']?([^\"'\s#]+)", re.MULTILINE)

Api = Callable[[str], Any]


class AuditError(Exception):
    """Raised when a GitHub API request fails."""


def gh_api(path: str) -> Any:
    """Return the JSON answer of a read-only ``gh api`` GET request."""
    gh = shutil.which("gh")
    if gh is None:
        raise AuditError("gh (GitHub CLI) is not installed")
    # A fixed GET request; ``path`` is built from the validated configuration.
    result = subprocess.run(  # noqa: S603
        [gh, "api", "--method", "GET", path], capture_output=True, text=True, check=False
    )
    if result.returncode != 0:
        message = result.stderr.strip().splitlines()
        raise AuditError(f"{path}: {message[-1] if message else 'request failed'}")
    return json.loads(result.stdout)


def _rules(ruleset: dict[str, Any]) -> set[str]:
    return {rule.get("type", "") for rule in ruleset.get("rules", [])}


def _includes(ruleset: dict[str, Any]) -> list[str]:
    return list(ruleset.get("conditions", {}).get("ref_name", {}).get("include", []))


def _common(ruleset: dict[str, Any], label: str, required: tuple[str, ...]) -> list[str]:
    problems = []
    if ruleset.get("enforcement") != "active":
        problems.append(f"{label} is not active")
    if ruleset.get("bypass_actors"):
        problems.append(f"{label} has bypass actors")
    if missing := [rule for rule in required if rule not in _rules(ruleset)]:
        problems.append(f"{label} lacks rule(s) {', '.join(missing)}")
    return problems


def _branch(rulesets: list[dict[str, Any]], name: str, refs: tuple[str, ...]) -> list[str]:
    found = [item for item in rulesets if item.get("name") == name]
    if not found:
        return [f"ruleset {name} is missing"]
    ruleset = found[0]
    problems = []
    if ruleset.get("target") != "branch":
        problems.append(f"ruleset {name} does not target branches")
    if not set(refs) & set(_includes(ruleset)):
        problems.append(f"ruleset {name} does not include {refs[0]}")
    required = MAIN_RULES if name == "protect_main" else DEV_RULES
    problems += _common(ruleset, f"ruleset {name}", required)
    if name == "protect_main":
        for rule in ruleset.get("rules", []):
            if rule.get("type") == "required_status_checks" and not rule.get("parameters", {}).get(
                "required_status_checks"
            ):
                problems.append("ruleset protect_main requires no status checks")
    return problems


def _tags(rulesets: list[dict[str, Any]]) -> list[str]:
    ref = f"refs/tags/{TAG_PATTERN}"
    found = [item for item in rulesets if item.get("target") == "tag" and ref in _includes(item)]
    if not found:
        return [f"no tag ruleset includes {ref}"]
    return _common(found[0], f"tag ruleset {found[0].get('name')}", TAG_RULES)


def _rulesets(api: Api, repository: str) -> list[str]:
    summaries = api(f"repos/{repository}/rulesets")
    rulesets = [api(f"repos/{repository}/rulesets/{item['id']}") for item in summaries]
    problems = _branch(rulesets, "protect_main", ("refs/heads/main", "~DEFAULT_BRANCH"))
    problems += _branch(rulesets, "protect_dev", ("refs/heads/dev",))
    problems += _tags(rulesets)
    problems += [
        f"ruleset {item.get('name')} requests Copilot code review automatically"
        for item in rulesets
        if "copilot_code_review" in _rules(item)
    ]
    return problems


def _environment(api: Api, config: AuditConfig) -> list[str]:
    name = config.release_environment
    base = f"repos/{config.repository}/environments/{name}"
    environment = api(base)
    label = f"environment {name}"
    problems = []
    reviewers = [
        reviewer.get("reviewer", {}).get("login", "").lower()
        for rule in environment.get("protection_rules", [])
        if rule.get("type") == "required_reviewers"
        for reviewer in rule.get("reviewers", [])
        if reviewer.get("type") == "User"
    ]
    if config.reviewer.lower() not in reviewers:
        problems.append(f"{label} does not require review by {config.reviewer}")
    if environment.get("can_admins_bypass", True):
        problems.append(f"{label} lets administrators bypass its protection rules")
    policy = environment.get("deployment_branch_policy") or {}
    if not policy.get("custom_branch_policies") or policy.get("protected_branches"):
        problems.append(f"{label} must deploy only from selected tags")
        return problems
    policies = api(f"{base}/deployment-branch-policies").get("branch_policies", [])
    if [(item.get("name"), item.get("type")) for item in policies] != [(TAG_PATTERN, "tag")]:
        problems.append(f"{label} must allow exactly the tag rule {TAG_PATTERN}")
    return problems


def _dependabot(api: Api, repository: str) -> list[str]:
    answer = api(f"repos/{repository}/contents/.github/dependabot.yml")
    text = base64.b64decode(answer.get("content", "")).decode("utf-8")
    blocks = _ECOSYSTEM_RE.split(text)[1:]
    if not blocks:
        return ["Dependabot configuration has no updates"]
    problems = []
    for index, block in enumerate(blocks):
        match = _TARGET_RE.search(block)
        if match is None or match.group(1) != "dev":
            problems.append(f"Dependabot update {index + 1} does not target dev")
    return problems


def _repository(api: Api, repository: str) -> list[str]:
    settings = api(f"repos/{repository}")
    problems = []
    if settings.get("has_wiki") is not False:
        problems.append("the wiki is enabled")
    if "delete_branch_on_merge" not in settings:
        problems.append("delete_branch_on_merge is not readable (needs admin access)")
    elif not settings["delete_branch_on_merge"]:
        problems.append("merged head branches are not deleted automatically")
    return problems


def run(config: AuditConfig, api: Api | None = None) -> list[str]:
    """Return every deviation of the repository settings from the conventions."""
    api = api or gh_api
    problems: list[str] = []
    checks: tuple[Callable[[], list[str]], ...] = (
        lambda: _repository(api, config.repository),
        lambda: _rulesets(api, config.repository),
        lambda: _environment(api, config),
        lambda: _dependabot(api, config.repository),
    )
    for check in checks:
        try:
            problems += check()
        except AuditError as err:
            problems.append(str(err))
    return problems
