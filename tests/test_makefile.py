# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Tests of the Makefile target check (FR-AUD-004)."""

from __future__ import annotations

from pathlib import Path

import pytest

from belaypin import makefile


def rule(name: str, prerequisites: str = "") -> str:
    return f"{name}: {prerequisites} ## {name}\n\t@true\n"


def write(
    root: Path,
    targets: tuple[str, ...] = makefile.TARGETS,
    check: str = " ".join(makefile.CHECK),
    phony: tuple[str, ...] | None = None,
) -> Path:
    phony = targets if phony is None else phony
    text = "UV ?= uv\nX := y\n.PHONY: " + " \\\n\t".join(phony) + "\n\n"
    text += "".join(rule(name, check if name == "check" else "") for name in targets)
    (root / "Makefile").write_text(text, "utf-8")
    return root


def with_extra(after: str, extra: str) -> tuple[str, ...]:
    index = makefile.TARGETS.index(after) + 1
    return (*makefile.TARGETS[:index], extra, *makefile.TARGETS[index:])


def test_conforming_makefile(tmp_path: Path) -> None:
    assert makefile.check(write(tmp_path)) == []


def test_file_rules_are_not_targets(tmp_path: Path) -> None:
    write(tmp_path)
    with (tmp_path / "Makefile").open("a", encoding="utf-8") as file:
        file.write("dist/app.zip: src\n\tzip\npackage-lock.json: package.json\n\tnpm i\n")
    assert makefile.check(tmp_path) == []


def test_missing_makefile(tmp_path: Path) -> None:
    assert makefile.check(tmp_path) == ["Makefile is missing"]


def test_renamed_targets(tmp_path: Path) -> None:
    targets = tuple(
        name.replace("version-", "version-integration-") if name.endswith("patch") else name
        for name in makefile.TARGETS
    )
    problems = makefile.check(write(tmp_path, targets))
    assert "Makefile lacks target(s) version-patch" in problems
    assert any("version-integration-patch are not belaypin targets" in p for p in problems)


def test_order(tmp_path: Path) -> None:
    targets = list(makefile.TARGETS)
    targets.remove("build")
    targets.insert(targets.index("check") + 1, "build")
    problems = makefile.check(write(tmp_path, tuple(targets)))
    assert problems == [
        "Makefile targets are not in the template order: " + " ".join(makefile.TARGETS)
    ]


def test_extra_targets(tmp_path: Path) -> None:
    write(tmp_path, with_extra("build", "dev-bundle"))
    assert makefile.check(tmp_path, ("dev-bundle",)) == []
    assert any("dev-bundle are not belaypin targets" in p for p in makefile.check(tmp_path))
    assert makefile.check(tmp_path, ("dev-bundle", "version-pin")) == [
        "extra-make-targets version-pin are not in the Makefile"
    ]


def test_help_and_phony(tmp_path: Path) -> None:
    write(tmp_path, phony=makefile.TARGETS[1:])
    with (tmp_path / "Makefile").open("a", encoding="utf-8") as file:
        file.write(".PHONY: tidy\ntidy:\n\t@true\n")
    assert makefile.check(tmp_path, ("tidy",)) == [
        "Makefile target(s) tidy lack a ## help text",
        "Makefile target(s) help are not .PHONY",
    ]


@pytest.mark.parametrize(
    ("check", "extra", "message"),
    [
        ("lint test", (), "check must run"),
        (" ".join(reversed(makefile.CHECK)), (), "check must run"),
        (" ".join(makefile.CHECK) + " format", (), "check runs format"),
    ],
)
def test_check_prerequisites(
    tmp_path: Path, check: str, extra: tuple[str, ...], message: str
) -> None:
    problems = makefile.check(write(tmp_path, check=check), extra)
    assert len(problems) == 1
    assert message in problems[0]


def test_extra_check_gate(tmp_path: Path) -> None:
    check = " ".join(makefile.CHECK).replace("test", "test test-groovy", 1)
    write(tmp_path, with_extra("test", "test-groovy"), check=check)
    assert makefile.check(tmp_path, ("test-groovy",)) == []
