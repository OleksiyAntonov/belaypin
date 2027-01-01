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
  checks, for example for Home Assistant, are optional profiles such as
  `reusable-ha-validate.yml`.
- **Standard library only** ([NFR-PORT-001](requirements/non-functional.md)).
  Configuration is read with `tomllib`; Markdown tables are parsed by a small
  dedicated parser.
- **Edit nothing unexpected** ([NFR-SAFE-001](requirements/non-functional.md)).
  Only `trace`, `pull`, `version bump`, `version pin` and `vendor pull` write
  files; nothing runs git and only `pull` and `vendor pull` use the network.
  `vendor pull` writes a release asset only after verifying the SHA-256 digest
  GitHub publishes for it.
- **Self-application** ([NFR-SELF-001](requirements/non-functional.md)). The
  repository is configured with its own `[tool.belaypin]` table.

## Modules

```mermaid
flowchart LR
    cli[belaypin.cli] --> config[belaypin.config]
    cli --> trace[belaypin.trace]
    cli --> version[belaypin.version]
    cli --> audit[belaypin.audit]
    trace --> markdown[belaypin.markdown]
    trace --> config
    version --> config
    cli --> makefile[belaypin.makefile]
    config --> makefile
    audit --> config
    cli --> vendor[belaypin.vendor]
    version --> vendor
    vendor --> config
```

| Module | Responsibility |
| --- | --- |
| `belaypin.cli` | Argument parsing, root discovery, diagnostics and exit codes. |
| `belaypin.config` | Strict loading of `[tool.belaypin]` into frozen dataclasses. |
| `belaypin.markdown` | Splitting Markdown table rows and collecting tables. |
| `belaypin.trace` | `Matrix`: collecting requirements and traces, rendering and checking the matrix. |
| `belaypin.audit` | Read-only GitHub settings checks through `gh api` GET requests. |
| `belaypin.makefile` | Offline check of the `Makefile` targets, their order and the `check` gates against the template. |
| `belaypin.vendor` | Pinning GitHub release assets with digest verification and offline lock checks. |
| `belaypin.version` | Version parsing, changelog release, sources, lock-file mirrors, bump and release-tag check. |

## Traceability

`Matrix.collect` reads each configured document, validates requirement IDs
against the document's prefixes and expands trace rows. `Matrix.render`
produces the complete matrix text; `trace.run` compares it with the file
(`--check`) or writes it and adds the release gate (`--require-verified`).
With a stakeholder document, `Matrix.needs` reads the needs; every need must
be refined and every cited need must exist. Each document is also scanned for
mentions of undefined IDs. An optional `order` replaces the document order by
an order of ID prefixes.

Libraries and systems share requirements through a JSON manifest (schema 1).
A library configures `export`; `Matrix.render_manifest` writes the manifest,
typically into the package so that it is installed with it. A system
configures `imports`; `load_import` reads the manifest of the installed
package with `importlib.resources` and its version with `importlib.metadata`,
and `parse_manifest` validates it. Imported requirements are cited, not
copied: they count in the summary and stakeholder coverage, may be referenced
by local requirements and are listed in a section of their own.
With `export.needs` the manifest also carries the stakeholder needs; an import
with `needs = true` merges them with the local needs, so that local
requirements may cite them. A project outside the library's ecosystem imports
a committed snapshot instead of an installed package: `pull` downloads the
manifest of a pinned GitHub ref, validates it with `parse_manifest` and stores
it with its SHA-256; `load_import` verifies source and digest before use, so
`trace` stays offline and reproducible.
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
Dependency pins tie a system to the library version it was verified with:
`Project.check` compares each pin with the installed distribution, and
`Project.pin` rewrites the pin's single pattern group with that version.

## Vendored release assets

`vendor.pull` ([FR-VND-002](requirements/functional.md)) resolves the release
through the GitHub REST API, requires the asset's published `sha256:` digest
and its standard download URL, downloads the asset and compares digests. It
prepares every version-pattern replacement before writing, so a missing
pattern leaves the repository untouched. `vendor.check`
([FR-VND-003](requirements/functional.md)) needs no network; `Project.check`
includes it, so the existing `version-check` gate covers vendored files
without a new Makefile contract target.

## Workflows and template

The reusable workflows in `.github/workflows/reusable-*.yml`
([FR-WFL-001](requirements/functional.md)) run only Makefile contract
targets, so one workflow serves Python packages, integrations and cards; each
Makefile adapts the targets. The release build checks the tag with
`belaypin version release-tag` and `belaypin trace --require-verified`.
Publishing waits for an approval environment, or for the caller's PyPI job,
because PyPI Trusted Publishing does not accept reusable workflows. Skipped
upstream jobs would skip the publishing jobs, so these run on
`!failure() && !cancelled()`.

The Copier template ([FR-TPL-001](requirements/functional.md)) in
`copier.yml` and `template/` uses `[[ ]]` and `[% %]` delimiters, so GitHub
Actions expressions stay literal. A regex version source keeps
`belaypin_version` equal to the package version, so a release always pins
the workflows it ships. belaypin applies its own workflows through local
`./.github/workflows/` references (NFR-SELF-001).
