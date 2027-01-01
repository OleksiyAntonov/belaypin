<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Changelog

All notable changes are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.6.0] - 2027-01-01

### Added

- `belaypin vendor pull NAME VERSION` pins a file from a GitHub release asset
  configured in `[[tool.belaypin.vendor]]`: it verifies the SHA-256 digest
  GitHub publishes for the asset, then writes the file, a JSON lock file and
  the configured version patterns together. `belaypin vendor check` and
  `belaypin version check` detect a vendored file that no longer matches its
  lock (FR-VND-001..003).

### Changed

- Documentation examples and test data use fictitious identities such as
  Max Mustermann instead of real people, accounts or repositories
  (NFR-DOC-001).

## [0.5.0] - 2027-01-01

### Added

- Template question `hacs` (Home Assistant kinds, default yes). Answer no for
  a card shipped inside its integration or an integration not listed in HACS:
  the card gets no `validate.yml`, the integration's caller runs only
  hassfest. Existing projects: `copier update --data hacs=false`.
- `reusable-ha-validate.yml` input `hacs` (default `true`); `category` is
  required only when the HACS validation runs.

## [0.4.0] - 2026-12-27

### Added

- `belaypin audit` checks the `Makefile` offline: every template target in the
  template order, help texts and `.PHONY` declarations, and the `check` gates;
  repository-specific targets are listed in the new `extra-make-targets` key.

## [0.3.0] - 2026-12-25

### Added

- `belaypin audit` checks the GitHub repository settings, rulesets, release
  environment and Dependabot target branch against the conventions with
  read-only `gh api` requests; the template's Makefile gets an `audit` target.

### Fixed

- The source distribution is built with hatchling in the pax tar format that
  PyPI requires; the former uv_build pin (before 0.13) wrote GNU tar headers.
  `make build` rejects any other tar format.

## [0.2.1] - 2026-12-25

### Changed

- Requirement priorities use Critical, High, Medium and Low instead of Must,
  Should and Could, also in the template instructions.

### Fixed

- Every functional requirement ID prefix, such as `FR-WFL`, gets the
  non-wrapping ID style in the documentation.

## [0.2.0] - 2026-12-25

### Added

- Reusable GitHub workflows for CI, release build, publishing, CodeQL and the
  optional Home Assistant validation, driven by a Makefile contract.
- A Copier template for Python libraries, Home Assistant integrations and
  Lovelace cards with the shared process files and workflow callers.

### Changed

- belaypin runs its own CI, CodeQL and release through the reusable
  workflows; the documentation build is part of CI.

### Fixed

- `make spell` no longer checks files inside `.git`, such as the last commit
  message.

## [0.1.2] - 2026-12-25

### Changed

- `export.package`, snapshot imports and version pins accept distribution
  names with `-` and `.`, for example `ha-widget`; an import read from an
  installed package still requires its Python import name.

## [0.1.1] - 2026-12-25

### Added

- Releases are published to PyPI through Trusted Publishing after maintainer
  approval; install with `uv add --dev "belaypin==0.1.1"`.

### Changed

- `make build` runs the built wheel in an isolated environment before any
  release is published.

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
