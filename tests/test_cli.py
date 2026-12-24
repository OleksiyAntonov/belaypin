# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Tests of the command-line interface (FR-CLI-001..002)."""

from __future__ import annotations

import io
from pathlib import Path
import runpy

import pytest

from belaypin import __version__
from belaypin.cli import main
from tests.conftest import Writer


def test_version_option(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])
    assert exit_info.value.code == 0
    assert capsys.readouterr().out == f"belaypin {__version__}\n"


def test_trace_writes_and_checks(project: Writer, capsys: pytest.CaptureFixture[str]) -> None:
    root = project()
    assert main(["--root", str(root), "trace", "--check"]) == 1
    assert "is stale" in capsys.readouterr().err
    assert main(["--root", str(root), "trace"]) == 0
    assert main(["--root", str(root), "trace", "--check"]) == 0
    assert main(["--root", str(root), "trace", "--require-verified"]) == 1
    assert "belaypin trace: release requires Verified: FR-DEM-002" in capsys.readouterr().err


def test_root_is_found_from_cwd(
    project: Writer, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = project()
    monkeypatch.chdir(root / "docs")
    assert main(["version", "show"]) == 0
    assert capsys.readouterr().out == "demo 1.2.3\n"


def test_config_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--root", str(tmp_path), "version", "show"]) == 1
    assert capsys.readouterr().err.startswith("belaypin config: ")


def test_version_commands(
    project: Writer, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = str(project())
    assert main(["--root", root, "version", "check"]) == 0
    assert capsys.readouterr().out == "Version consistent.\n"

    monkeypatch.setattr("sys.stdin", io.StringIO("v1.2.3\nv1.2.2\n"))
    assert main(["--root", root, "version", "release-tag", "v1.2.3"]) == 0
    assert capsys.readouterr().out == "v1.2.3 is the latest release tag.\n"

    monkeypatch.setattr("sys.stdin", io.StringIO("v1.2.2\n"))
    assert main(["--root", root, "version", "release-tag", "v1.2.3"]) == 1
    assert "does not exist" in capsys.readouterr().err

    assert main(["--root", root, "version", "bump", "minor"]) == 0
    assert capsys.readouterr().out == "demo 1.3.0; nothing committed or tagged.\n"

    assert main(["--root", root, "version", "bump", "patch"]) == 1
    assert "Unreleased section is empty" in capsys.readouterr().err


def test_version_error_is_reported(project: Writer, capsys: pytest.CaptureFixture[str]) -> None:
    root = project(files={"CHANGELOG.md": "# Changelog\n"})
    (root / "pyproject.toml").write_text(
        (root / "pyproject.toml").read_text().replace('version = "1.2.3"\n', "")
    )
    assert main(["--root", str(root), "version", "show"]) == 1
    assert capsys.readouterr().err.startswith("belaypin version: pyproject.toml: expected exactly")


def test_version_check_reports_problems(
    project: Writer, capsys: pytest.CaptureFixture[str]
) -> None:
    root = project()
    (root / "CHANGELOG.md").unlink()
    assert main(["--root", str(root), "version", "check"]) == 1
    assert capsys.readouterr().err == "belaypin version: CHANGELOG.md: missing\n"


def test_module_entry_point(project: Writer, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("sys.argv", ["belaypin", "--root", str(project()), "version", "check"])
    with pytest.raises(SystemExit) as exit_info:
        runpy.run_module("belaypin", run_name="__main__")
    assert exit_info.value.code == 0
