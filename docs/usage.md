<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Usage

## Commands

| Command | Purpose |
| --- | --- |
| `belaypin trace` | Write the traceability matrix and the configured requirements manifest. |
| `belaypin trace --check` | Fail if the matrix or manifest is stale or the requirement data is inconsistent; writes nothing. |
| `belaypin trace --manifest PACKAGE=PATH` | Use the manifest file `PATH` instead of the one installed with `PACKAGE` (repeatable). |
| `belaypin trace --require-verified` | As `--check`, and fail for every own or imported requirement that is not `Verified` (release gate). |
| `belaypin version show` | Print the name and version, then each dependency pin with the installed version. |
| `belaypin version check` | Fail on an invalid version, a differing source or lock file, a pin that differs from the installed package, or a stale changelog. |
| `belaypin version pin` | Set every dependency pin to the installed package version. |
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
stakeholders = "index.md"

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
| `stakeholders` | none | Document in `dir` defining the stakeholder needs; enables need checks and coverage. |
| `order` | document order | ID prefixes (without `*`) giving the order of requirements in the matrix. |
| `documents` | required | Requirement documents in presentation order. |
| `export` | none | Requirements manifest to write for consuming projects. |
| `imports` | none | Installed packages whose requirements manifests are cited. |

Each `documents` entry has `file`, `title` and `prefixes`. A prefix such as
`FR-CFG` matches `FR-CFG-001`; `*` matches one segment, so `NFR-*` matches
`NFR-PERF-001`. Each prefix belongs to one document.

With `order = ["FR-SYS", "NFR"]`, requirements starting with `FR-SYS-` come
first and every `NFR-` requirement follows, each group sorted by ID, whatever
document defines them.

### Stakeholder needs

The `stakeholders` document defines needs in tables whose first header cells
are `ID` and `Need`; further columns are allowed, `Owner` is not. Every
cited need must exist and every need must be refined by an own or imported
requirement; the matrix lists each need with its statement. Without
`stakeholders`, cited needs are listed but not checked. Every requirement
document and the stakeholder document may mention only defined IDs.

### Sharing requirements between repositories

A library writes a requirements manifest; a system that installs the library
cites it:

```toml
# Library
[tool.belaypin.trace.export]
file = "src/widgetlib/requirements.json"
package = "widgetlib"
owner = "Library"

# System
[[tool.belaypin.trace.imports]]
package = "widgetlib"
title = "Library"
prefixes = ["FR-WID", "NFR-*"]
owner = "Library"
```

| Key | Default | Meaning |
| --- | --- | --- |
| `export.file` | required | Manifest path relative to the repository root; ship it in the package. |
| `export.package` | required | Package name recorded in the manifest. |
| `export.owner` | required | Owner recorded for every requirement. |
| `imports.package` | required | Installed import package that contains the manifest. |
| `imports.title` | required | Title of the section and summary row, for example `Library`. |
| `imports.prefixes` | required | ID prefixes the manifest may use. |
| `imports.owner` | required | Owner every imported requirement must have. |
| `imports.manifest` | `requirements.json` | Manifest file inside the package. |

The manifest is JSON with `schema` 1, `package` and `requirements`, each with
`id`, `document`, `requirement`, `status`, `sources` and `owner`. An ID may
be defined either locally or by an import, never both.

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
| `pins` | none | Dependency pins checked against installed packages. |

| Source `type` | Keys | Reads |
| --- | --- | --- |
| `pyproject` | `file` (default `pyproject.toml`) | `[project].version`; also checks the editable or virtual `uv.lock` entry. |
| `package-json` | `file` (default `package.json`) | `version`; also checks `package-lock.json`. |
| `json` | `file`, `key` (dotted, default `version`) | The value at `key`, for example `manifest.json`. |
| `regex` | `file`, `pattern` (one group) | The single match of `pattern`. |

Each `pins` entry has `package`, `file` and `pattern` with exactly one group
around the pinned version:

```toml
[[tool.belaypin.version.pins]]
package = "widgetlib"
file = "manifest.json"
pattern = '"widgetlib==([^"]*)"'
```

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
