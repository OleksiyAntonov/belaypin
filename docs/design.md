<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Design

| Item | Value |
| --- | --- |
| Document | Design |
| Product | `belaypin` package and CLI |
| Version | 0.1.0 |
| Author | Oleksiy Antonov |
| Related | [Requirements overview](requirements/index.md), [Traceability matrix](requirements/traceability.md) |

## Principles

- **Domain-neutral core** ([CON-003](requirements/constraints.md)). The core
  knows requirement tables, traceability and version files only. Domain
  checks, for example for Home Assistant, will be optional profiles.
- **Standard library only** ([NFR-PORT-001](requirements/non-functional.md)).
  Configuration is read with `tomllib`; Markdown tables are parsed by a small
  dedicated parser.
- **Edit nothing unexpected** ([NFR-SAFE-001](requirements/non-functional.md)).
  Only `trace` and `version bump` write files; nothing runs git or the network.
- **Self-application** ([NFR-SELF-001](requirements/non-functional.md)). The
  repository is configured with its own `[tool.belaypin]` table.

## Modules

```mermaid
flowchart LR
    cli[belaypin.cli] --> config[belaypin.config]
    cli --> trace[belaypin.trace]
    cli --> version[belaypin.version]
    trace --> markdown[belaypin.markdown]
    trace --> config
    version --> config
```

| Module | Responsibility |
| --- | --- |
| `belaypin.cli` | Argument parsing, root discovery, diagnostics and exit codes. |
| `belaypin.config` | Strict loading of `[tool.belaypin]` into frozen dataclasses. |
| `belaypin.markdown` | Splitting Markdown table rows and collecting tables. |
| `belaypin.trace` | `Matrix`: collecting requirements and traces, rendering and checking the matrix. |
| `belaypin.version` | Version parsing, changelog release, sources, lock-file mirrors, bump and release-tag check. |

## Traceability

`Matrix.collect` reads each configured document, validates requirement IDs
against the document's prefixes and expands trace rows. `Matrix.render`
produces the complete matrix text; `trace.run` compares it with the file
(`--check`) or writes it and adds the release gate (`--require-verified`).
The output format equals the former per-repository generator
([NFR-COMP-001](requirements/non-functional.md)); a golden test compares it
byte by byte with the matrix that the former generator produced for a
synthetic project.

## Versioning

`Project.read` reads every source; the first is authoritative.
`Project.check` adds the lock-file mirrors and the changelog checks.
`Project.bump` computes the new version, releases the changelog and rewrites
each source with a targeted replacement that preserves the file format.
`check_release_tag` takes the tag list as input instead of running git.
