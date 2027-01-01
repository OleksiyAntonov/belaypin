# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Vendored release assets (FR-VND-001..003)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any
import urllib.request

import pytest

from belaypin import vendor
from belaypin.cli import main
from belaypin.config import ConfigError, load
from tests.conftest import BASE, TRACE, VERSION, Writer

REPO = "acme/widget-card"
API = f"https://api.github.com/repos/{REPO}/releases/tags/v2.0.0"
URL = f"https://github.com/{REPO}/releases/download/v2.0.0/card.js"
CONTENT = b"console.log('card 2.0.0');\n"
DIGEST = hashlib.sha256(CONTENT).hexdigest()
CONST = 'CARD_VERSION = "1.0.0"\n'

VENDOR = """
[[tool.belaypin.vendor]]
name = "card"
repository = "acme/widget-card"
asset = "card.js"
file = "www/card.js"
lock = "card.lock.json"

[[tool.belaypin.vendor.versions]]
file = "const.py"
pattern = 'CARD_VERSION = "([^"]*)"'
"""


def _release(**asset: Any) -> bytes:
    item = {"name": "card.js", "digest": f"sha256:{DIGEST}", "browser_download_url": URL}
    return json.dumps({"assets": [{"name": "other.js"}, item | asset]}).encode()


def _serve(monkeypatch: pytest.MonkeyPatch, responses: dict[str, bytes | Exception]) -> list[str]:
    calls: list[str] = []

    def download(url: str, accept: str) -> bytes:
        calls.append(url)
        assert accept.startswith("application/")
        response = responses[url]
        if isinstance(response, Exception):
            raise response
        return response

    monkeypatch.setattr(vendor, "_download", download)
    return calls


def _project(project: Writer, extra: str = VENDOR) -> Path:
    return project(BASE + TRACE + VERSION + extra, {"const.py": CONST})


def _pinned(root: Path, version: str = "2.0.0", content: bytes = CONTENT) -> None:
    (root / "www").mkdir(exist_ok=True)
    (root / "www/card.js").write_bytes(content)
    url = f"https://github.com/{REPO}/releases/download/v{version}/card.js"
    lock = {"version": version, "url": url, "sha256": hashlib.sha256(content).hexdigest()}
    (root / "card.lock.json").write_text(json.dumps(lock), "utf-8")
    (root / "const.py").write_text(f'CARD_VERSION = "{version}"\n', "utf-8")


def test_config_reads_vendors(project: Writer) -> None:
    config = load(_project(project))
    (card,) = config.vendor
    assert (card.name, card.file, card.lock) == ("card", "www/card.js", "card.lock.json")
    assert card.versions[0].file == "const.py"
    assert card.url("2.0.0") == URL
    assert load(project()).vendor == ()


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (('name = "card"', 'name = "Card"'), "invalid name"),
        (('repository = "acme/widget-card"', 'repository = "acme"'), "OWNER/NAME"),
        (('asset = "card.js"', 'asset = "../card.js"'), "invalid file name"),
        (('lock = "card.lock.json"', 'lock = "www/card.js"'), "must differ from file"),
        (('file = "www/card.js"', 'file = "../card.js"'), "relative path"),
        (('([^"]*)', '[^"]*'), "exactly one group"),
        (('lock = "card.lock.json"', 'lock = "l.json"\nextra = 1'), "extra"),
    ],
)
def test_config_rejects_invalid_vendor(
    project: Writer, change: tuple[str, str], message: str
) -> None:
    root = _project(project, VENDOR.replace(*change))
    with pytest.raises(ConfigError, match=message):
        load(root)


@pytest.mark.parametrize(
    ("second", "message"),
    [
        ('name = "card"\nfile = "b.js"\nlock = "b.json"', "a name is used twice"),
        ('name = "two"\nfile = "www/card.js"\nlock = "b.json"', "a file is used twice"),
        ('name = "two"\nfile = "b.js"\nlock = "card.lock.json"', "a lock is used twice"),
        ('name = "two"\nfile = "card.lock.json"\nlock = "b.json"', "also used as a lock"),
    ],
)
def test_config_rejects_duplicate_vendors(project: Writer, second: str, message: str) -> None:
    extra = f'\n[[tool.belaypin.vendor]]\nrepository = "a/b"\nasset = "b.js"\n{second}\n'
    with pytest.raises(ConfigError, match=message):
        load(_project(project, VENDOR + extra))


def test_pull_pins_the_release(
    project: Writer, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _project(project)
    calls = _serve(monkeypatch, {API: _release(), URL: CONTENT})
    assert main(["--root", str(root), "vendor", "pull", "card", "v2.0.0"]) == 0
    assert calls == [API, URL]
    assert (root / "www/card.js").read_bytes() == CONTENT
    lock = json.loads((root / "card.lock.json").read_text("utf-8"))
    assert lock == {"version": "2.0.0", "url": URL, "sha256": DIGEST}
    assert (root / "const.py").read_text("utf-8") == 'CARD_VERSION = "2.0.0"\n'
    assert f"card 2.0.0 -> www/card.js (sha256 {DIGEST})" in capsys.readouterr().out
    assert vendor.check(load(root)) == []
    assert main(["--root", str(root), "vendor", "check"]) == 0
    assert main(["--root", str(root), "version", "check"]) == 0


@pytest.mark.parametrize(
    ("responses", "message"),
    [
        ({API: OSError("offline")}, "cannot read release v2.0.0 of acme/widget-card: offline"),
        ({API: b"not json"}, "cannot read release"),
        ({API: b"[]"}, "has no card.js"),
        ({API: _release(digest="md5:abc")}, "has no SHA-256 digest"),
        ({API: _release(digest=None)}, "has no SHA-256 digest"),
        ({API: _release(browser_download_url="https://evil/card.js")}, "unexpected URL"),
        ({API: _release(), URL: OSError("gone")}, "cannot download"),
        ({API: _release(), URL: b"tampered"}, "differs from the published"),
    ],
)
def test_pull_writes_nothing_on_error(
    project: Writer,
    monkeypatch: pytest.MonkeyPatch,
    responses: dict[str, bytes | Exception],
    message: str,
) -> None:
    root = _project(project)
    _serve(monkeypatch, responses)
    with pytest.raises(vendor.VendorError, match=message):
        vendor.pull(load(root), "card", "2.0.0")
    assert not (root / "www").exists()
    assert not (root / "card.lock.json").exists()
    assert (root / "const.py").read_text("utf-8") == CONST


def test_pull_checks_version_patterns_before_writing(
    project: Writer, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _project(project)
    (root / "const.py").write_text("nothing here\n", "utf-8")
    _serve(monkeypatch, {API: _release(), URL: CONTENT})
    with pytest.raises(vendor.VendorError, match=r"const\.py: expected exactly one match, found 0"):
        vendor.pull(load(root), "card", "2.0.0")
    assert not (root / "www").exists()
    (root / "const.py").unlink()
    with pytest.raises(vendor.VendorError, match=r"const\.py: cannot read"):
        vendor.pull(load(root), "card", "2.0.0")


def test_pull_updates_several_patterns_in_one_file(
    project: Writer, monkeypatch: pytest.MonkeyPatch
) -> None:
    second = (
        '\n[[tool.belaypin.vendor.versions]]\nfile = "const.py"\npattern = \'URL_V = "([^"]*)"\'\n'
    )
    root = _project(project, VENDOR + second)
    (root / "const.py").write_text(CONST + 'URL_V = "1.0.0"\n', "utf-8")
    _serve(monkeypatch, {API: _release(), URL: CONTENT})
    vendor.pull(load(root), "card", "2.0.0")
    assert (root / "const.py").read_text("utf-8") == 'CARD_VERSION = "2.0.0"\nURL_V = "2.0.0"\n'


@pytest.mark.parametrize(
    ("name", "version", "message"),
    [
        ("card", "2.0", "'2.0' is not MAJOR.MINOR.PATCH"),
        ("other", "2.0.0", "other: not configured; choose card"),
    ],
)
def test_pull_rejects_arguments(
    project: Writer, capsys: pytest.CaptureFixture[str], name: str, version: str, message: str
) -> None:
    root = _project(project)
    assert main(["--root", str(root), "vendor", "pull", name, version]) == 1
    assert f"belaypin vendor: {message}" in capsys.readouterr().err


def test_commands_need_a_vendor(project: Writer, capsys: pytest.CaptureFixture[str]) -> None:
    root = str(project())
    assert main(["--root", root, "vendor", "pull", "card", "2.0.0"]) == 1
    assert main(["--root", root, "vendor", "check"]) == 1
    assert capsys.readouterr().err.count("no [[tool.belaypin.vendor]] configured") == 2


def test_check_reports_drift(project: Writer, capsys: pytest.CaptureFixture[str]) -> None:
    root = _project(project)
    _pinned(root)
    (root / "www/card.js").write_bytes(b"edited")
    (root / "const.py").write_text('CARD_VERSION = "1.9.0"\n', "utf-8")
    assert main(["--root", str(root), "vendor", "check"]) == 1
    err = capsys.readouterr().err
    assert "www/card.js: SHA-256" in err
    assert "run `belaypin vendor pull card 2.0.0`" in err
    assert "const.py: records card 1.9.0, locked 2.0.0" in err
    assert main(["--root", str(root), "version", "check"]) == 1
    assert "www/card.js: SHA-256" in capsys.readouterr().err


def test_check_reports_a_bad_lock(project: Writer) -> None:
    root = _project(project)
    _pinned(root, "2.0")
    lock = json.loads((root / "card.lock.json").read_text("utf-8"))
    (root / "card.lock.json").write_text(json.dumps(lock | {"url": URL}), "utf-8")
    (root / "www/card.js").unlink()
    (root / "const.py").write_text("", "utf-8")
    assert vendor.check(load(root)) == [
        "card.lock.json: version '2.0' is not MAJOR.MINOR.PATCH",
        f"card.lock.json: url is not https://github.com/{REPO}/releases/download/v2.0/card.js",
        "www/card.js: cannot read (No such file or directory)",
        "const.py: expected exactly one match, found 0",
    ]


@pytest.mark.parametrize(
    ("lock", "message"),
    [
        (None, "card.lock.json: cannot read"),
        ("{", "card.lock.json: not valid JSON"),
        ('{"version": "2.0.0"}', "must contain exactly version, url and sha256"),
        ('{"version": 2, "url": "", "sha256": ""}', "values must be strings"),
    ],
)
def test_check_reports_an_unreadable_lock(project: Writer, lock: str | None, message: str) -> None:
    root = _project(project)
    if lock is not None:
        (root / "card.lock.json").write_text(lock, "utf-8")
    (problem,) = vendor.check(load(root))
    assert message in problem


def test_download_sends_headers(monkeypatch: pytest.MonkeyPatch) -> None:
    class Response:
        def __enter__(self) -> Response:
            return self

        def __exit__(self, *_: object) -> None:
            return None

        def read(self) -> bytes:
            return b"body"

    requests: list[tuple[urllib.request.Request, float]] = []

    def urlopen(request: urllib.request.Request, timeout: float) -> Response:
        requests.append((request, timeout))
        return Response()

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    assert vendor._download(URL, "application/octet-stream") == b"body"
    ((request, timeout),) = requests
    assert (request.full_url, timeout) == (URL, 30)
    assert request.get_header("Accept") == "application/octet-stream"
    assert request.get_header("User-agent", "").startswith("belaypin/")
    with pytest.raises(vendor.VendorError, match="refusing non-HTTPS URL"):
        vendor._download("http://example.com/card.js", "application/octet-stream")
