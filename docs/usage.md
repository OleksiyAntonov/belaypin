<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Usage

## Commands

| Command | Purpose |
| --- | --- |
| `belaypin trace` | Write the traceability matrix. |
| `belaypin trace --check` | Fail if the matrix is stale or the requirement data is inconsistent; writes nothing. |
| `belaypin trace --require-verified` | As `--check`, and fail for every requirement that is not `Verified` (release gate). |
| `belaypin version show` | Print the name and version. |
| `belaypin version check` | Fail on an invalid version, a differing source or lock file, or a stale changelog. |
| `belaypin version bump major\|minor\|patch` | Move *Unreleased* into a dated section and update every version source. |
| `git tag --list \| belaypin version release-tag vX.Y.Z` | Fail unless the tag matches the version and is the latest release tag. |
| `belaypin --version` | Print the belaypin version. |

`--root DIR` (before the command) selects the project directory; otherwise
belaypin uses the nearest directory at or above the working directory whose
`pyproject.toml` has a `[tool.belaypin]` table. `python -m belaypin` works the
same way. Every command exits with 0 on success and 1 on a problem, printing
one `belaypin <command>: <problem>` line per problem to standard error.

belaypin never commits, tags, pushes or accesses the network.

## Configuration

Example from this repository's `pyproject.toml`:

```toml
[tool.belaypin]
product = "`belaypin` package and CLI"
author = "Oleksiy Antonov"
copyright = "2026 Oleksiy Antonov"
license = "MIT"

[tool.belaypin.trace]
related = "[Requirements overview](index.md), [Design](../design.md)"

[[tool.belaypin.trace.documents]]
file = "functional.md"
title = "Functional"
prefixes = ["FR-CFG", "FR-TRC", "FR-VER", "FR-CLI"]

[[tool.belaypin.trace.documents]]
file = "non-functional.md"
title = "Non-functional"
prefixes = ["NFR-*"]

[tool.belaypin.version]
changelog = "CHANGELOG.md"

[[tool.belaypin.version.sources]]
type = "pyproject"
```

Unknown keys are errors.

### `[tool.belaypin]`

| Key | Required | Meaning |
| --- | --- | --- |
| `product` | yes | Product name shown in the matrix header (Markdown allowed). |
| `author` | yes | Author shown in the matrix header. |
| `copyright` | yes | `SPDX-FileCopyrightText` of generated files. |
| `license` | yes | `SPDX-License-Identifier` of generated files. |
| `trace` | no | Enables `belaypin trace`. |
| `version` | no | Enables `belaypin version`. |

### `[tool.belaypin.trace]`

| Key | Default | Meaning |
| --- | --- | --- |
| `dir` | `docs/requirements` | Directory of the requirement documents and the matrix. |
| `matrix` | `traceability.md` | Generated matrix file in `dir`. |
| `related` | `[Requirements overview](index.md)` | *Related* cell of the matrix header. |
| `note` | standard text | Text of the note admonition in the matrix. |
| `stakeholder-prefix` | `STK` | Prefix of stakeholder needs cited in `Source` columns. |
| `documents` | required | Requirement documents in presentation order. |

Each `documents` entry has `file`, `title` and `prefixes`. A prefix such as
`FR-CFG` matches `FR-CFG-001`; `*` matches one segment, so `NFR-*` matches
`NFR-PERF-001`. Each prefix belongs to one document.

### Requirement documents

A table whose first header cell is `ID` and which has a `Status` column
defines requirements; an optional `Source` column cites stakeholder needs. A
`Requirement | Design element | Verification` table traces requirements of
the same document; the first cell accepts lists (`A-001, A-003`) and ranges
(`A-001..003`). Every requirement must be traced. The
[requirements of belaypin](requirements/functional.md) are a complete
example.

### `[tool.belaypin.version]`

| Key | Default | Meaning |
| --- | --- | --- |
| `name` | `project.name`, else `product` | Name printed by `version show`. |
| `changelog` | `CHANGELOG.md` | Keep a Changelog file that starts with `## [Unreleased]`. |
| `sources` | required | Version files; the first is authoritative. |

| Source `type` | Keys | Reads |
| --- | --- | --- |
| `pyproject` | `file` (default `pyproject.toml`) | `[project].version`; also checks the editable or virtual `uv.lock` entry. |
| `package-json` | `file` (default `package.json`) | `version`; also checks `package-lock.json`. |
| `json` | `file`, `key` (dotted, default `version`) | The value at `key`, for example `manifest.json`. |
| `regex` | `file`, `pattern` (one group) | The single match of `pattern`. |

## Make integration

Make recipes need tab indentation:

<!-- markdownlint-disable MD010 -->

```make
traceability:
	uv run belaypin trace
traceability-check:
	uv run belaypin trace --check
version-check:
	uv run belaypin version check
```

<!-- markdownlint-enable MD010 -->
