# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Check of the repository Makefile against the template targets (FR-AUD-004)."""

from __future__ import annotations

from pathlib import Path
import re

MAKEFILE = "Makefile"

# Targets of template/Makefile.jinja, in its order.
TARGETS = (
    "help",
    "setup",
    "ci-deps",
    "lint",
    "markdownlint",
    "spell",
    "format",
    "typecheck",
    "reuse",
    "test",
    "build",
    "traceability",
    "traceability-check",
    "audit",
    "version-show",
    "version-check",
    "version-bump",
    "version-major",
    "version-minor",
    "version-patch",
    "docs",
    "docs-serve",
    "check",
    "clean",
)
# Prerequisites of the template's check target, in its order.
CHECK = (
    "lint",
    "markdownlint",
    "spell",
    "typecheck",
    "reuse",
    "test",
    "traceability-check",
    "version-check",
    "build",
    "docs",
)

# An explicit rule "name: prerequisites"; skips recipes, ":=" and "::" rules.
_RULE_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9_.-]*)\s*:(?![:=])(.*)$")
_PHONY_RE = re.compile(r"^\.PHONY\s*:(.*)$")


def _lines(text: str) -> list[str]:
    """Return the logical lines, joining backslash continuations."""
    joined = re.sub(r"\\\n[ \t]*", " ", text)
    return joined.splitlines()


def _parse(text: str) -> tuple[dict[str, tuple[str, bool]], list[str], set[str]]:
    rules: dict[str, tuple[str, bool]] = {}
    order: list[str] = []
    phony: set[str] = set()
    for line in _lines(text):
        if line.startswith("\t"):
            continue
        if match := _PHONY_RE.match(line):
            phony.update(match.group(1).split())
            continue
        if match := _RULE_RE.match(line):
            name = match.group(1)
            body, separator, _ = match.group(2).partition("##")
            if name not in rules:
                order.append(name)
            rules[name] = (body.strip(), bool(separator))
    return rules, order, phony


def _subsequence(expected: tuple[str, ...], items: list[str]) -> bool:
    remaining = iter(items)
    return all(name in remaining for name in expected)


def check(root: Path, extra: tuple[str, ...] = ()) -> list[str]:
    """Return every deviation of ``root/Makefile`` from the template targets."""
    path = root / MAKEFILE
    if not path.is_file():
        return [f"{MAKEFILE} is missing"]
    rules, order, phony = _parse(path.read_text("utf-8"))
    # Public targets are the documented or phony ones; file rules are recipes.
    order = [name for name in order if rules[name][1] or name in phony]
    rules = {name: rules[name] for name in order}
    problems = []
    if missing := [name for name in TARGETS if name not in rules]:
        problems.append(f"{MAKEFILE} lacks target(s) {', '.join(missing)}")
    if unknown := [name for name in order if name not in TARGETS and name not in extra]:
        problems.append(
            f"{MAKEFILE} target(s) {', '.join(unknown)} are not belaypin targets; "
            "list repository targets in extra-make-targets"
        )
    if absent := [name for name in extra if name not in rules]:
        problems.append(f"extra-make-targets {', '.join(absent)} are not in the {MAKEFILE}")
    template = [name for name in order if name in TARGETS]
    if template != [name for name in TARGETS if name in rules]:
        problems.append(f"{MAKEFILE} targets are not in the template order: {' '.join(TARGETS)}")
    if undocumented := [name for name in order if not rules[name][1]]:
        problems.append(f"{MAKEFILE} target(s) {', '.join(undocumented)} lack a ## help text")
    if not_phony := [name for name in order if name not in phony]:
        problems.append(f"{MAKEFILE} target(s) {', '.join(not_phony)} are not .PHONY")
    if "check" in rules:
        prerequisites = rules["check"][0].split()
        if not _subsequence(CHECK, prerequisites):
            problems.append(f"check must run {' '.join(CHECK)} in this order")
        if foreign := [name for name in prerequisites if name not in CHECK and name not in extra]:
            problems.append(
                f"check runs {', '.join(foreign)}, which are neither template gates "
                "nor extra-make-targets"
            )
    return problems
