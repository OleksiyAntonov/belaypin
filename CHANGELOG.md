<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Changelog

All notable changes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-25

### Added

- `belaypin trace`: requirement tables, traceability tables and the generated
  traceability matrix with `--check` and `--require-verified`.
- Stakeholder needs document (`stakeholders`) with need coverage, checks of
  undefined ID references and a configurable requirement `order`.
- Requirements manifests: `export` writes one for a library, `imports` cites
  the manifest of an installed package (`--manifest` overrides it).
- Stakeholder needs in manifests: `export.needs` exports them, an import with
  `needs = true` cites them, also without importing requirements.
- Manifest snapshots: `imports.snapshot` reads a committed, digest-checked
  copy of a manifest at a pinned GitHub ref, and `belaypin pull` refreshes it.
- `belaypin version`: `show`, `check`, `bump`, `release-tag` and `pin` for
  dependency pins checked against installed packages.
