<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Functional requirements

| Item | Value |
| --- | --- |
| Document | Functional requirements |
| Product | `belaypin` package and CLI |
| Version | 0.1.0 |
| Author | Oleksiy Antonov |
| ID prefixes | `FR-CFG`, `FR-TRC`, `FR-VER`, `FR-CLI` |
| Related | [Requirements overview](index.md), [Design](../design.md) |

## Configuration

| ID | Requirement | Rationale | Prio | Verif. | Status | Source |
| --- | --- | --- | --- | --- | --- | --- |
| FR-CFG-001 | belaypin shall read its configuration from the `[tool.belaypin]` table of the nearest `pyproject.toml` at or above the working directory that contains this table, or of the directory given with `--root`. | One configuration file per repository; commands work from any subdirectory. | Must | T | Verified | STK-001 |
| FR-CFG-002 | If the configuration is unreadable, has an unknown key, misses a required key or has an invalid value, belaypin shall fail with a message naming the offending key. | Typos must not silently change the process. | Must | T | Verified | STK-002 |

## Requirements and traceability

| ID | Requirement | Rationale | Prio | Verif. | Status | Source |
| --- | --- | --- | --- | --- | --- | --- |
| FR-TRC-001 | belaypin shall read every Markdown table whose first header cell is `ID` and which has a `Status` column in the configured requirement documents as requirements. It shall reject an ID that does not match its document's prefixes, a duplicate ID, a row with a wrong cell count and an `Owner` column. | Requirement tables stay plain Markdown; ownership follows from the repository. | Must | T | Verified | STK-001, STK-004 |
| FR-TRC-002 | belaypin shall link requirements to design elements and verifications through `Requirement`, `Design element`, `Verification` tables that accept ID lists and ranges (`A-001..003`). It shall reject a trace row outside the requirement's own document, an unknown ID, an invalid range and an untraced requirement. | Every requirement must be implemented and verified somewhere. | Must | T | Verified | STK-002 |
| FR-TRC-003 | belaypin shall cite the stakeholder needs found in a requirement's `Source` column, using the configured stakeholder prefix (default `STK`). | Needs are refined by requirements, not validated. | Should | T | Verified | STK-001 |
| FR-TRC-004 | `belaypin trace` shall write the traceability matrix: SPDX header, document table, note, a status summary per document, the cited stakeholder needs and every requirement with its source, status, design elements and verifications, ordered by document, prefix and ID. | One generated, reviewable matrix per repository. | Must | T | Verified | STK-001 |
| FR-TRC-005 | `belaypin trace --check` shall fail without writing when the committed matrix differs from the generated one or the data is inconsistent. | CI detects drift. | Must | T | Verified | STK-002 |
| FR-TRC-006 | `belaypin trace --require-verified` shall additionally fail for every requirement whose status is not exactly `Verified`, and when there are no requirements. | Releases contain only verified requirements. | Must | T | Verified | STK-003 |

## Versioning

| ID | Requirement | Rationale | Prio | Verif. | Status | Source |
| --- | --- | --- | --- | --- | --- | --- |
| FR-VER-001 | belaypin shall read the `MAJOR.MINOR.PATCH` version from configured sources of the types `pyproject`, `package-json`, `json` (dotted key) and `regex` (one group). The first source is authoritative; every other source shall equal it. | Repositories keep their version in different files. | Must | T | Verified | STK-001, STK-004 |
| FR-VER-002 | `belaypin version check` shall fail when the version is not `MAJOR.MINOR.PATCH`, when a source or its lock file (`uv.lock` editable entry, `package-lock.json`) differs, or when the changelog does not start with `## [Unreleased]` followed by dated, strictly descending sections whose newest equals the version. | Version drift is detected in CI. | Must | T | Verified | STK-002 |
| FR-VER-003 | `belaypin version bump major`, `minor` or `patch` shall refuse an inconsistent project or an empty *Unreleased* section. Otherwise it shall move *Unreleased* into a section dated today and update every source and lock entry in place. It shall not commit or tag. | Releases are prepared reproducibly and reviewed before commit. | Must | T | Verified | STK-003 |
| FR-VER-004 | `belaypin version release-tag TAG` shall read the existing tags from standard input and fail unless `TAG` is `v<version>`, exists and is the highest `vMAJOR.MINOR.PATCH` tag. | Only the latest release can be published. | Must | T | Verified | STK-003 |
| FR-VER-005 | `belaypin version show` shall print the configured name and the version. | Scripts and workflows read the version. | Should | T | Verified | STK-001 |

## Command line

| ID | Requirement | Rationale | Prio | Verif. | Status | Source |
| --- | --- | --- | --- | --- | --- | --- |
| FR-CLI-001 | belaypin shall provide the `belaypin` console script and `python -m belaypin` with the subcommands `trace` and `version`, and the `--version` option. | Same interface locally, in Make and in CI. | Must | T | Verified | STK-001 |
| FR-CLI-002 | belaypin shall exit with 0 on success and 1 on any reported problem, writing each problem as one `belaypin <command>: <problem>` line to standard error. | Gates and humans read the same output. | Must | T | Verified | STK-002 |

## Traceability

| Requirement | Design element | Verification |
| --- | --- | --- |
| FR-CFG-001..002 | `belaypin.config` | `tests/test_config.py`, `tests/test_cli.py` |
| FR-TRC-001 | `belaypin.markdown.parse_tables`, `Matrix.collect` | `tests/test_trace.py` |
| FR-TRC-002..003 | `Matrix.expand_ids`, `Matrix.collect` | `tests/test_trace.py` |
| FR-TRC-004 | `Matrix.render` | `tests/test_trace.py` (golden matrix) |
| FR-TRC-005..006 | `belaypin.trace.run` | `tests/test_trace.py`, `tests/test_cli.py` |
| FR-VER-001..003 | `belaypin.version.Project` | `tests/test_version.py` |
| FR-VER-004 | `belaypin.version.check_release_tag` | `tests/test_version.py`, `tests/test_cli.py` |
| FR-VER-005 | `belaypin.cli` | `tests/test_cli.py` |
| FR-CLI-001..002 | `belaypin.cli`, `belaypin.__main__` | `tests/test_cli.py` |
