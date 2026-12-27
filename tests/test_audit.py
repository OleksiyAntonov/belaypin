# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Tests of the read-only repository settings audit (FR-AUD-001..003)."""

from __future__ import annotations

import base64
import json
import shutil
import subprocess
from typing import Any

import pytest

from belaypin import audit
from belaypin.cli import main
from belaypin.config import AuditConfig, ConfigError, load
from tests.conftest import BASE, Writer
from tests.test_makefile import write

REPO = "o/r"
CONFIG = AuditConfig(repository=REPO, reviewer="Maintainer", release_environment="pypi")
AUDIT = """
[tool.belaypin.audit]
repository = "o/r"
reviewer = "maintainer"
release-environment = "pypi"
"""
DEPENDABOT = """\
version: 2
updates:
  - package-ecosystem: "pip"
    directory: "/"
    target-branch: "dev"
  - package-ecosystem: github-actions
    directory: "/"
    target-branch: dev # persistent integration branch
"""


def _rule(kind: str, **parameters: Any) -> dict[str, Any]:
    return {"type": kind, "parameters": parameters} if parameters else {"type": kind}


def _ruleset(
    identifier: int, name: str, target: str, ref: str, rules: list[dict[str, Any]]
) -> dict[str, Any]:
    return {
        "id": identifier,
        "name": name,
        "target": target,
        "enforcement": "active",
        "bypass_actors": [],
        "conditions": {"ref_name": {"include": [ref], "exclude": []}},
        "rules": rules,
    }


def _answers() -> dict[str, Any]:
    rulesets = [
        _ruleset(
            1,
            "protect_main",
            "branch",
            "~DEFAULT_BRANCH",
            [
                _rule("deletion"),
                _rule("non_fast_forward"),
                _rule("pull_request", required_approving_review_count=0),
                _rule("required_status_checks", required_status_checks=[{"context": "ci"}]),
            ],
        ),
        _ruleset(2, "protect_dev", "branch", "refs/heads/dev", [_rule("deletion")]),
        _ruleset(
            3,
            "protect_tags",
            "tag",
            "refs/tags/v*",
            [_rule("deletion"), _rule("non_fast_forward"), _rule("update")],
        ),
    ]
    environment = f"repos/{REPO}/environments/pypi"
    return {
        f"repos/{REPO}": {"has_wiki": False, "delete_branch_on_merge": True},
        f"repos/{REPO}/rulesets": [{"id": item["id"]} for item in rulesets],
        **{f"repos/{REPO}/rulesets/{item['id']}": item for item in rulesets},
        environment: {
            "can_admins_bypass": False,
            "protection_rules": [
                {"type": "wait_timer", "wait_timer": 0},
                {
                    "type": "required_reviewers",
                    "reviewers": [
                        {"type": "Team", "reviewer": {"slug": "maintainers"}},
                        {"type": "User", "reviewer": {"login": "maintainer"}},
                    ],
                },
            ],
            "deployment_branch_policy": {
                "custom_branch_policies": True,
                "protected_branches": False,
            },
        },
        f"{environment}/deployment-branch-policies": {
            "branch_policies": [{"name": "v*", "type": "tag"}]
        },
        f"repos/{REPO}/contents/.github/dependabot.yml": {
            "content": base64.b64encode(DEPENDABOT.encode()).decode()
        },
    }


def _api(answers: dict[str, Any]) -> audit.Api:
    def api(path: str) -> Any:
        if path not in answers:
            raise audit.AuditError(f"{path}: HTTP 404")
        return answers[path]

    return api


def _audit(change: Any = None) -> list[str]:
    answers = _answers()
    if change is not None:
        change(answers)
    return audit.run(CONFIG, _api(answers))


def _ruleset_of(answers: dict[str, Any], identifier: int) -> dict[str, Any]:
    ruleset: dict[str, Any] = answers[f"repos/{REPO}/rulesets/{identifier}"]
    return ruleset


def test_conforming_repository_passes() -> None:
    assert _audit() == []


def test_repository_settings() -> None:
    def change(answers: dict[str, Any]) -> None:
        answers[f"repos/{REPO}"] = {"has_wiki": True, "delete_branch_on_merge": False}

    assert _audit(change) == [
        "the wiki is enabled",
        "merged head branches are not deleted automatically",
    ]


def test_unreadable_branch_deletion_setting() -> None:
    def change(answers: dict[str, Any]) -> None:
        answers[f"repos/{REPO}"] = {"has_wiki": False}

    assert _audit(change) == ["delete_branch_on_merge is not readable (needs admin access)"]


def test_missing_rulesets() -> None:
    def change(answers: dict[str, Any]) -> None:
        answers[f"repos/{REPO}/rulesets"] = []

    assert _audit(change) == [
        "ruleset protect_main is missing",
        "ruleset protect_dev is missing",
        "no tag ruleset includes refs/tags/v*",
    ]


def test_weak_main_ruleset() -> None:
    def change(answers: dict[str, Any]) -> None:
        ruleset = _ruleset_of(answers, 1)
        ruleset.update(
            target="tag",
            enforcement="evaluate",
            bypass_actors=[{"actor_type": "RepositoryRole"}],
            conditions={"ref_name": {"include": ["refs/heads/other"]}},
        )
        ruleset["rules"] = [
            _rule("deletion"),
            _rule("required_status_checks", required_status_checks=[]),
            _rule("copilot_code_review"),
        ]

    assert _audit(change) == [
        "ruleset protect_main does not target branches",
        "ruleset protect_main does not include refs/heads/main",
        "ruleset protect_main is not active",
        "ruleset protect_main has bypass actors",
        "ruleset protect_main lacks rule(s) non_fast_forward, pull_request",
        "ruleset protect_main requires no status checks",
        "ruleset protect_main requests Copilot code review automatically",
    ]


def test_weak_dev_and_tag_rulesets() -> None:
    def change(answers: dict[str, Any]) -> None:
        _ruleset_of(answers, 2)["rules"] = []
        _ruleset_of(answers, 3)["rules"] = [_rule("deletion")]

    assert _audit(change) == [
        "ruleset protect_dev lacks rule(s) deletion",
        "tag ruleset protect_tags lacks rule(s) non_fast_forward, update",
    ]


def test_weak_environment() -> None:
    def change(answers: dict[str, Any]) -> None:
        environment = answers[f"repos/{REPO}/environments/pypi"]
        environment["can_admins_bypass"] = True
        environment["protection_rules"] = []
        environment["deployment_branch_policy"] = None

    assert _audit(change) == [
        "environment pypi does not require review by Maintainer",
        "environment pypi lets administrators bypass its protection rules",
        "environment pypi must deploy only from selected tags",
    ]


def test_environment_tag_rules() -> None:
    def change(answers: dict[str, Any]) -> None:
        policies = answers[f"repos/{REPO}/environments/pypi/deployment-branch-policies"]
        policies["branch_policies"].append({"name": "main", "type": "branch"})

    assert _audit(change) == ["environment pypi must allow exactly the tag rule v*"]


def test_dependabot_targets() -> None:
    def change(answers: dict[str, Any]) -> None:
        text = DEPENDABOT.replace('target-branch: "dev"', "target-branch: main")
        answers[f"repos/{REPO}/contents/.github/dependabot.yml"]["content"] = (
            base64.b64encode(text.replace("    target-branch: dev # persistent", "#").encode())
        ).decode()

    assert _audit(change) == [
        "Dependabot update 1 does not target dev",
        "Dependabot update 2 does not target dev",
    ]


def test_dependabot_without_updates() -> None:
    def change(answers: dict[str, Any]) -> None:
        answers[f"repos/{REPO}/contents/.github/dependabot.yml"]["content"] = ""

    assert _audit(change) == ["Dependabot configuration has no updates"]


def test_api_errors_are_reported_per_check() -> None:
    def change(answers: dict[str, Any]) -> None:
        del answers[f"repos/{REPO}/environments/pypi"]
        del answers[f"repos/{REPO}/contents/.github/dependabot.yml"]

    assert _audit(change) == [
        f"repos/{REPO}/environments/pypi: HTTP 404",
        f"repos/{REPO}/contents/.github/dependabot.yml: HTTP 404",
    ]


def _completed(code: int, out: str = "", err: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess([], code, out, err)


def test_gh_api_runs_a_get_request(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []

    def run(command: list[str], **_: Any) -> subprocess.CompletedProcess[str]:
        calls.append(command)
        return _completed(0, json.dumps({"ok": True}))

    monkeypatch.setattr(shutil, "which", lambda _: "/bin/gh")
    monkeypatch.setattr(subprocess, "run", run)
    assert audit.gh_api("repos/o/r") == {"ok": True}
    assert calls == [["/bin/gh", "api", "--method", "GET", "repos/o/r"]]


@pytest.mark.parametrize(
    ("stderr", "message"),
    [("warn\ngh: Not Found (HTTP 404)\n", "repos/o/r: gh: Not Found"), ("", "request failed")],
)
def test_gh_api_failure(monkeypatch: pytest.MonkeyPatch, stderr: str, message: str) -> None:
    monkeypatch.setattr(shutil, "which", lambda _: "/bin/gh")
    monkeypatch.setattr(subprocess, "run", lambda *_, **__: _completed(1, err=stderr))
    with pytest.raises(audit.AuditError, match=message):
        audit.gh_api("repos/o/r")


def test_gh_api_without_gh(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(shutil, "which", lambda _: None)
    with pytest.raises(audit.AuditError, match=r"gh .* is not installed"):
        audit.gh_api("repos/o/r")


def test_load_audit_defaults(project: Writer) -> None:
    config = load(project(BASE + '\n[tool.belaypin.audit]\nrepository = "o/r"\nreviewer = "a"\n'))
    assert config.audit == AuditConfig(repository="o/r", reviewer="a")


def test_load_extra_make_targets(project: Writer) -> None:
    table = 'repository = "o/r"\nreviewer = "a"\nextra-make-targets = ["dev-bundle"]\n'
    config = load(project(BASE + "\n[tool.belaypin.audit]\n" + table))
    assert config.audit is not None
    assert config.audit.extra_make_targets == ("dev-bundle",)


@pytest.mark.parametrize(
    ("table", "message"),
    [
        ('repository = "o"\nreviewer = "a"', "repository must be OWNER/NAME"),
        ('repository = "o/r"\nreviewer = "-a"', "invalid GitHub login"),
        ('repository = "o/r"\nreviewer = "a"\nrelease-environment = "a b"', "invalid name"),
        ('repository = "o/r"', "reviewer"),
        ('repository = "o/r"\nreviewer = "a"\nextra = 1', "extra"),
        ('repository = "o/r"\nreviewer = "a"\nextra-make-targets = []', "non-empty list"),
        ('repository = "o/r"\nreviewer = "a"\nextra-make-targets = ["Pin"]', "invalid target"),
        ('repository = "o/r"\nreviewer = "a"\nextra-make-targets = ["test"]', "invalid target"),
        ('repository = "o/r"\nreviewer = "a"\nextra-make-targets = ["a", "a"]', "duplicates"),
    ],
)
def test_invalid_audit_configuration(project: Writer, table: str, message: str) -> None:
    with pytest.raises(ConfigError, match=message):
        load(project(BASE + "\n[tool.belaypin.audit]\n" + table + "\n"))


def test_cli_audit(
    project: Writer, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = write(project(BASE + AUDIT))
    monkeypatch.setattr(audit, "gh_api", _api(_answers()))
    assert main(["--root", str(root), "audit"]) == 0
    out = capsys.readouterr().out
    assert "manual: check by hand that automatic Copilot code review is off" in out
    assert "o/r follows the repository conventions." in out


def test_cli_audit_reports_problems(
    project: Writer, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    answers = _answers()
    answers[f"repos/{REPO}"]["has_wiki"] = True
    monkeypatch.setattr(audit, "gh_api", _api(answers))
    assert main(["--root", str(project(BASE + AUDIT)), "audit"]) == 1
    err = capsys.readouterr().err
    assert "belaypin audit: Makefile is missing" in err
    assert "belaypin audit: the wiki is enabled" in err


def test_cli_audit_requires_configuration(
    project: Writer, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["--root", str(project(BASE)), "audit"]) == 1
    assert "tool.belaypin.audit is required for audit" in capsys.readouterr().err
