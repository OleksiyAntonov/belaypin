<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Changelog

All notable changes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `belaypin trace`: requirement tables, traceability tables and the generated
  traceability matrix with `--check` and `--require-verified`.
- Stakeholder needs document (`stakeholders`) with need coverage, checks of
  undefined ID references and a configurable requirement `order`.
- Requirements manifests: `export` writes one for a library, `imports` cites
  the manifest of an installed package (`--manifest` overrides it).
- `belaypin version`: `show`, `check`, `bump`, `release-tag` and `pin` for
  dependency pins checked against installed packages.
