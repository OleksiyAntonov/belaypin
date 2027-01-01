# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Command-line interface of belaypin (FR-CLI-001..002, FR-AUD-001, FR-VND-002..003)."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from pathlib import Path
import sys

from belaypin import __version__, audit, makefile, trace, vendor, version
from belaypin.config import Config, ConfigError, find_root, load


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="belaypin",
        description="Requirements traceability and release versioning for a repository.",
    )
    parser.add_argument("--version", action="version", version=f"belaypin {__version__}")
    parser.add_argument(
        "--root",
        type=Path,
        help="project directory (default: nearest pyproject.toml with [tool.belaypin])",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    trace_parser = sub.add_parser("trace", help="generate or check the traceability matrix")
    mode = trace_parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="fail if the matrix is stale")
    mode.add_argument(
        "--require-verified",
        action="store_true",
        help="check the matrix and fail unless every requirement is Verified",
    )
    trace_parser.add_argument(
        "--manifest",
        action="append",
        default=[],
        metavar="PACKAGE=PATH",
        help="read an imported package's manifest from PATH instead of the installed package",
    )

    pull_parser = sub.add_parser(
        "pull", help="download the manifest snapshots of imported projects"
    )
    pull_parser.add_argument(
        "packages", nargs="*", metavar="PACKAGE", help="imported packages (default: all)"
    )

    sub.add_parser(
        "audit",
        help="check the Makefile targets and the GitHub repository settings (read-only, needs gh)",
    )

    vendor_parser = sub.add_parser(
        "vendor", help="pin files from GitHub release assets or check them against their locks"
    )
    vendor_actions = vendor_parser.add_subparsers(dest="action", required=True)
    vendor_pull = vendor_actions.add_parser(
        "pull", help="download, verify and pin release VERSION of the vendored asset NAME"
    )
    vendor_pull.add_argument("name", metavar="NAME")
    vendor_pull.add_argument("version", metavar="VERSION", help="MAJOR.MINOR.PATCH, optional v")
    vendor_actions.add_parser("check", help="fail unless every vendored file matches its lock")

    version_parser = sub.add_parser("version", help="show, check or bump the project version")
    actions = version_parser.add_subparsers(dest="action", required=True)
    actions.add_parser("show", help="print the version")
    actions.add_parser("check", help="fail on an inconsistent version, changelog or pin")
    actions.add_parser("pin", help="set every dependency pin to the installed version")
    bump_parser = actions.add_parser("bump", help="increment the version and date the changelog")
    bump_parser.add_argument("part", choices=version.PARTS)
    tag_parser = actions.add_parser(
        "release-tag", help="fail unless TAG is the latest release tag (tags read from stdin)"
    )
    tag_parser.add_argument("tag")
    return parser


def _fail(command: str, problems: list[str]) -> int:
    for problem in problems:
        sys.stderr.write(f"belaypin {command}: {problem}\n")
    return 1


def _version(args: argparse.Namespace, project: version.Project) -> int:
    name = project.settings.name
    if args.action == "show":
        sys.stdout.write("\n".join(project.show()) + "\n")
    elif args.action == "pin":
        for line in project.pin():
            sys.stdout.write(f"{line}\n")
        sys.stdout.write("Nothing committed.\n")
    elif args.action == "check":
        if problems := project.check():
            return _fail("version", problems)
        sys.stdout.write("Version consistent.\n")
    elif args.action == "release-tag":
        tags = sys.stdin.read().split()
        if problems := version.check_release_tag(args.tag, tags, project.read()):
            return _fail("version", problems)
        sys.stdout.write(f"{args.tag} is the latest release tag.\n")
    else:
        new = project.bump(args.part)
        sys.stdout.write(f"{name} {new}; nothing committed or tagged.\n")
    return 0


def _trace(args: argparse.Namespace, config: Config) -> int:
    problems = trace.run(
        config,
        check=args.check,
        require_verified=args.require_verified,
        manifests=_manifests(args.manifest),
    )
    return _fail("trace", problems) if problems else 0


def _pull(config: Config, packages: list[str]) -> int:
    for line in trace.pull(config, packages):
        sys.stdout.write(f"{line}\n")
    sys.stdout.write("Nothing committed.\n")
    return 0


def _vendor(args: argparse.Namespace, config: Config) -> int:
    if args.action == "pull":
        sys.stdout.write(f"{vendor.pull(config, args.name, args.version)}\nNothing committed.\n")
        return 0
    if not config.vendor:
        raise vendor.VendorError("no [[tool.belaypin.vendor]] configured")
    if problems := vendor.check(config):
        return _fail("vendor", problems)
    sys.stdout.write("Vendored files match their locks.\n")
    return 0


def _audit(config: Config) -> int:
    if config.audit is None:
        raise ConfigError("tool.belaypin.audit is required for audit")
    sys.stdout.write(f"manual: {audit.MANUAL}\n")
    problems = makefile.check(config.root, config.audit.extra_make_targets)
    if problems := problems + audit.run(config.audit):
        return _fail("audit", problems)
    sys.stdout.write(f"{config.audit.repository} follows the repository conventions.\n")
    return 0


def _manifests(values: list[str]) -> dict[str, Path]:
    manifests: dict[str, Path] = {}
    for value in values:
        package, separator, path = value.partition("=")
        if not separator or not package or not path:
            raise ConfigError(f"--manifest {value!r} must be PACKAGE=PATH")
        manifests[package] = Path(path)
    return manifests


def main(argv: list[str] | None = None) -> int:
    """Run belaypin with ``argv`` and return the exit status."""
    args = _parser().parse_args(argv)
    try:
        root = args.root.resolve() if args.root else find_root(Path.cwd())
        config = load(root)
        commands: dict[str, Callable[[], int]] = {
            "trace": lambda: _trace(args, config),
            "pull": lambda: _pull(config, args.packages),
            "audit": lambda: _audit(config),
            "vendor": lambda: _vendor(args, config),
            "version": lambda: _version(args, version.Project(config)),
        }
        return commands[args.command]()
    except ConfigError as err:
        return _fail("config", [str(err)])
    except version.VersionError as err:
        return _fail("version", [str(err)])
    except trace.TraceabilityError as err:
        return _fail("pull", [str(err)])
    except vendor.VendorError as err:
        return _fail("vendor", [str(err)])


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
