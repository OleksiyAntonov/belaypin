# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Command-line interface of belaypin (FR-CLI-001..002)."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from belaypin import __version__, trace, version
from belaypin.config import ConfigError, find_root, load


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
        if args.command == "trace":
            manifests = _manifests(args.manifest)
            problems = trace.run(
                config,
                check=args.check,
                require_verified=args.require_verified,
                manifests=manifests,
            )
            return _fail("trace", problems) if problems else 0
        if args.command == "pull":
            for line in trace.pull(config, args.packages):
                sys.stdout.write(f"{line}\n")
            sys.stdout.write("Nothing committed.\n")
            return 0
        return _version(args, version.Project(config))
    except ConfigError as err:
        return _fail("config", [str(err)])
    except version.VersionError as err:
        return _fail("version", [str(err)])
    except trace.TraceabilityError as err:
        return _fail("pull", [str(err)])


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
