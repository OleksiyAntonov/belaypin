# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Tests of exported and imported stakeholder needs, manifest snapshots and ``pull``.

Covers FR-TRC-012..014 with a synthetic ``upstream`` project; the network is never used.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any
import urllib.request

import pytest

from belaypin import trace
from belaypin.cli import main
from belaypin.config import load
from belaypin.trace import TraceabilityError, pull, run, snapshot_digest
from tests.conftest import BASE, STAKEHOLDER, TRACE, Writer

MATRIX = "docs/requirements/traceability.md"
SNAPSHOT = "docs/requirements/upstream.json"
URL = "https://raw.githubusercontent.com/acme/upstream/v1.0.0/src/upstream/requirements.json"

CONSUMER = """
[tool.belaypin.trace]

[[tool.belaypin.trace.documents]]
file = "functional.md"
title = "Functional"
prefixes = ["FR-SYS"]

[[tool.belaypin.trace.imports]]
package = "upstream"
title = "Upstream"
needs = true
snapshot = { file = "docs/requirements/upstream.json", repository = "acme/upstream", \
ref = "v1.0.0", path = "src/upstream/requirements.json" }
"""

MIXED = CONSUMER.replace(
    "needs = true\n", 'needs = true\nprefixes = ["FR-UP"]\nowner = "Upstream"\n'
)

OTHER = """
[[tool.belaypin.trace.imports]]
package = "other"
title = "Other"
needs = true
snapshot = { file = "docs/requirements/other.json", repository = "acme/other", \
ref = "v2.0.0", path = "requirements.json" }
"""

FUNCTIONAL = """\
# Functional

| ID | Requirement | Source | Status |
| --- | --- | --- | --- |
| FR-SYS-001 | The system shall brew. | STK-001 | Verified |

| Requirement | Design element | Verification |
| --- | --- | --- |
| FR-SYS-001 | `brew` | `test_brew` |
"""

UPSTREAM: dict[str, Any] = {
    "schema": 1,
    "package": "upstream",
    "needs": [
        {"id": "STK-001", "need": "Users can brew."},
        {"id": "STK-002", "need": "Users can stop."},
    ],
    "requirements": [
        {
            "id": "FR-UP-001",
            "document": "functional.md",
            "requirement": "The upstream shall heat.",
            "status": "Verified",
            "sources": ["STK-002"],
            "owner": "Upstream",
        }
    ],
}


def _manifest(package: str = "upstream", **changes: Any) -> dict[str, Any]:
    manifest: dict[str, Any] = copy.deepcopy(UPSTREAM)
    manifest["package"] = package
    manifest.update(changes)
    return manifest


def _snapshot(manifest: Any = None, **source: str) -> str:
    data = _manifest() if manifest is None else manifest
    origin = {
        "repository": "acme/upstream",
        "ref": "v1.0.0",
        "path": "src/upstream/requirements.json",
        "sha256": snapshot_digest(data),
    }
    return json.dumps({"source": origin | source, "manifest": data})


def _consumer(project: Writer, pyproject: str = BASE + CONSUMER, **files: str) -> Path:
    return project(
        pyproject,
        {"docs/requirements/functional.md": FUNCTIONAL, SNAPSHOT: _snapshot()} | files,
    )


def _serve(monkeypatch: pytest.MonkeyPatch, body: bytes | Exception) -> list[str]:
    urls: list[str] = []

    def download(url: str) -> bytes:
        urls.append(url)
        if isinstance(body, Exception):
            raise body
        return body

    monkeypatch.setattr(trace, "_download", download)
    return urls


def test_needs_only_import_from_snapshot(project: Writer) -> None:
    root = _consumer(project)
    assert run(load(root), check=False, require_verified=False) == []
    text = (root / MATRIX).read_text("utf-8")
    assert "## Stakeholder needs coverage" in text
    assert "| STK-001 | Users can brew. (`upstream` v1.0.0) | FR-SYS-001 |" in text
    assert "STK-002" not in text
    assert "Upstream" not in text
    assert run(load(root), check=True, require_verified=False) == []


def test_mixed_import_from_snapshot(project: Writer) -> None:
    root = _consumer(project, BASE + MIXED)
    assert run(load(root), check=False, require_verified=False) == []
    text = (root / MATRIX).read_text("utf-8")
    assert "| Upstream (`upstream` v1.0.0) | 1 | 1 | 0 | 0 | 0 |" in text
    assert "| STK-002 | Users can stop. (`upstream` v1.0.0) | FR-UP-001 |" in text
    assert "manifest `src/upstream/requirements.json` of `acme/upstream` v1.0.0," in text
    assert f"pinned in `{SNAPSHOT}`." in text


def test_local_and_imported_needs(project: Writer) -> None:
    pyproject = BASE + CONSUMER.replace(
        "[tool.belaypin.trace]\n", '[tool.belaypin.trace]\nstakeholders = "stakeholder.md"\n'
    )
    upstream = _manifest(needs=[{"id": "STK-003", "need": "Users can pour."}])
    functional = FUNCTIONAL.replace("| STK-001 |", "| STK-001, STK-002, STK-003 |")
    root = _consumer(
        project,
        pyproject,
        **{
            "docs/requirements/stakeholder.md": STAKEHOLDER,
            "docs/requirements/functional.md": functional,
            SNAPSHOT: _snapshot(upstream),
        },
    )
    assert run(load(root), check=False, require_verified=False) == []
    text = (root / MATRIX).read_text("utf-8")
    assert "| STK-003 | Users can pour. (`upstream` v1.0.0) | FR-SYS-001 |" in text
    assert text.index("| STK-002 |") < text.index("| STK-003 |")


def test_unknown_need_is_rejected(project: Writer) -> None:
    root = _consumer(
        project, **{"docs/requirements/functional.md": FUNCTIONAL.replace("STK-001", "STK-009")}
    )
    [problem] = run(load(root), check=False, require_verified=False)
    assert problem == "functional.md: FR-SYS-001 cites unknown STK-009"


@pytest.mark.parametrize(
    ("pyproject", "files", "message"),
    [
        (
            BASE
            + CONSUMER.replace(
                "[tool.belaypin.trace]\n",
                '[tool.belaypin.trace]\nstakeholders = "stakeholder.md"\n',
            ),
            {"docs/requirements/stakeholder.md": STAKEHOLDER},
            "STK-001 defined locally and by upstream",
        ),
        (
            BASE + CONSUMER + OTHER,
            {
                "docs/requirements/other.json": _snapshot(
                    _manifest("other"),
                    repository="acme/other",
                    ref="v2.0.0",
                    path="requirements.json",
                )
            },
            "STK-001 defined by upstream and by other",
        ),
    ],
)
def test_duplicate_needs_are_rejected(
    project: Writer, pyproject: str, files: dict[str, str], message: str
) -> None:
    root = _consumer(project, pyproject, **files)
    assert run(load(root), check=False, require_verified=False) == [message]


@pytest.mark.parametrize(
    ("snapshot", "message"),
    [
        (None, f"cannot read the upstream snapshot {SNAPSHOT}"),
        ("{", "upstream snapshot is not valid JSON"),
        (json.dumps({"manifest": {}}), "must contain only source and manifest"),
        (_snapshot(ref="v0.9.0"), "does not match acme/upstream@v1.0.0"),
        (_snapshot(sha256="0" * 64), "snapshot was modified"),
        (_snapshot(_manifest(needs=[])), "upstream manifest has no stakeholder needs"),
        (_snapshot(_manifest(needs=[1])), "need must be an object"),
        (_snapshot(_manifest(needs=[{"id": "X-1"}])), "invalid need ID 'X-1'"),
        (
            _snapshot(_manifest(needs=[{"id": "STK-001", "need": "A."}] * 2)),
            "duplicate need STK-001",
        ),
        (_snapshot(_manifest(needs=[{"id": "STK-001"}])), "STK-001 has no need text"),
    ],
)
def test_invalid_snapshot_is_rejected(project: Writer, snapshot: str | None, message: str) -> None:
    root = _consumer(project)
    if snapshot is None:
        (root / SNAPSHOT).unlink()
    else:
        (root / SNAPSHOT).write_text(snapshot, "utf-8")
    [problem] = run(load(root), check=False, require_verified=False)
    assert message in problem


def test_export_includes_needs(project: Writer) -> None:
    export = (
        '[tool.belaypin.trace.export]\nfile = "out/requirements.json"\npackage = "demo"\n'
        'owner = "Library"\nneeds = true\n'
    )
    pyproject = BASE + TRACE.replace(
        "[tool.belaypin.trace]\n", '[tool.belaypin.trace]\nstakeholders = "stakeholder.md"\n'
    )
    root = project(pyproject + export, {"docs/requirements/stakeholder.md": STAKEHOLDER})
    assert run(load(root), check=False, require_verified=False) == []
    exported = json.loads((root / "out/requirements.json").read_text("utf-8"))
    assert list(exported) == ["schema", "package", "needs", "requirements"]
    assert exported["needs"] == [
        {"id": "STK-001", "need": "Users can greet."},
        {"id": "STK-002", "need": "Users can wave."},
    ]


def test_pull_writes_a_verified_snapshot(project: Writer, monkeypatch: pytest.MonkeyPatch) -> None:
    root = _consumer(project)
    (root / SNAPSHOT).unlink()
    urls = _serve(monkeypatch, json.dumps(_manifest()).encode())
    assert pull(load(root), []) == [f"upstream v1.0.0 -> {SNAPSHOT}"]
    assert urls == [URL]
    assert (root / SNAPSHOT).read_text("utf-8").endswith("}\n")
    assert run(load(root), check=True, require_verified=False) != []
    assert run(load(root), check=False, require_verified=False) == []


@pytest.mark.parametrize(
    ("setup", "body", "message"),
    [
        ((BASE, []), b"", r"\[tool.belaypin.trace\] is not configured"),
        ((BASE + TRACE, []), b"", "no import has a snapshot"),
        ((BASE + CONSUMER, ["nope"]), b"", "nope: no snapshot import"),
        ((BASE + CONSUMER, ["upstream"]), OSError("offline"), f"cannot download {URL}: offline"),
        ((BASE + CONSUMER, []), b"{", f"cannot download {URL}"),
        ((BASE + CONSUMER, []), b"{}", "upstream manifest schema must be 1"),
    ],
)
def test_pull_errors(
    project: Writer,
    monkeypatch: pytest.MonkeyPatch,
    setup: tuple[str, list[str]],
    body: bytes | Exception,
    message: str,
) -> None:
    pyproject, packages = setup
    root = _consumer(project, pyproject)
    _serve(monkeypatch, body)
    with pytest.raises(TraceabilityError, match=message):
        pull(load(root), packages)


def test_pull_command(
    project: Writer, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = str(_consumer(project))
    _serve(monkeypatch, json.dumps(_manifest()).encode())
    assert main(["--root", root, "pull", "upstream"]) == 0
    assert capsys.readouterr().out == f"upstream v1.0.0 -> {SNAPSHOT}\nNothing committed.\n"
    _serve(monkeypatch, OSError("offline"))
    assert main(["--root", root, "pull"]) == 1
    assert "belaypin pull: cannot download" in capsys.readouterr().err


def test_download_reads_the_url(monkeypatch: pytest.MonkeyPatch) -> None:
    class Response:
        def __enter__(self) -> Response:
            return self

        def __exit__(self, *_: object) -> None:
            return None

        def read(self) -> bytes:
            return b"body"

    calls: list[tuple[str, float]] = []

    def urlopen(url: str, timeout: float) -> Response:
        calls.append((url, timeout))
        return Response()

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    assert trace._download(URL) == b"body"
    assert calls == [(URL, 30)]
