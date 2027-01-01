<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Functional requirements

| Item | Value |
| --- | --- |
| Document | Functional requirements |
| Product | `belaypin` package and CLI |
| Version | 0.1.2 |
| Author | Oleksiy Antonov |
| ID prefixes | `FR-CFG`, `FR-TRC`, `FR-VER`, `FR-CLI`, `FR-AUD`, `FR-VND`, `FR-WFL`, `FR-TPL` |
| Related | [Requirements overview](index.md), [Design](../design.md) |

## Configuration

| ID | Requirement | Rationale | Prio | Verif. | Status | Source |
| --- | --- | --- | --- | --- | --- | --- |
| FR-CFG-001 | belaypin shall read its configuration from the `[tool.belaypin]` table of the nearest `pyproject.toml` at or above the working directory that contains this table, or of the directory given with `--root`. | One configuration file per repository; commands work from any subdirectory. | High | T | Verified | STK-001 |
| FR-CFG-002 | If the configuration is unreadable, has an unknown key, misses a required key or has an invalid value, belaypin shall fail with a message naming the offending key. | Typos must not silently change the process. | High | T | Verified | STK-002 |
| FR-CFG-003 | belaypin shall accept a distribution name (letters, digits, `.`, `_` and `-`, starting and ending with a letter or digit) as `export.package`, as the package of a snapshot import and as a pinned package, and shall require a Python import name for an import read from an installed package. | Repositories that are not Python packages export and import manifests under their repository name. | Medium | T | Verified | STK-001, STK-004 |

## Requirements and traceability

| ID | Requirement | Rationale | Prio | Verif. | Status | Source |
| --- | --- | --- | --- | --- | --- | --- |
| FR-TRC-001 | belaypin shall read every Markdown table whose first header cell is `ID` and which has a `Status` column in the configured requirement documents as requirements. It shall reject an ID that does not match its document's prefixes, a duplicate ID, a row with a wrong cell count and an `Owner` column. | Requirement tables stay plain Markdown; ownership follows from the repository. | High | T | Verified | STK-001, STK-004 |
| FR-TRC-002 | belaypin shall link requirements to design elements and verifications through `Requirement`, `Design element`, `Verification` tables that accept ID lists and ranges (`A-001..003`). It shall reject a trace row outside the requirement's own document, an unknown ID, an invalid range and an untraced requirement. | Every requirement must be implemented and verified somewhere. | High | T | Verified | STK-002 |
| FR-TRC-003 | belaypin shall cite the stakeholder needs found in a requirement's `Source` column, using the configured stakeholder prefix (default `STK`). | Needs are refined by requirements, not validated. | Medium | T | Verified | STK-001 |
| FR-TRC-004 | `belaypin trace` shall write the traceability matrix: SPDX header, document table, note, a status summary per document, the stakeholder needs with the requirements refining them and every requirement with its source, status, design elements and verifications, ordered by document, prefix and ID or by the configured `order`. | One generated, reviewable matrix per repository. | High | T | Verified | STK-001 |
| FR-TRC-005 | `belaypin trace --check` shall fail without writing when the committed matrix differs from the generated one or the data is inconsistent. | CI detects drift. | High | T | Verified | STK-002 |
| FR-TRC-006 | `belaypin trace --require-verified` shall additionally fail for every requirement, including imported ones, whose status is not exactly `Verified`, and when there are no requirements. | Releases contain only verified requirements. | High | T | Verified | STK-003 |
| FR-TRC-007 | When `stakeholders` names a document, belaypin shall read its tables starting with `ID`, `Need` as stakeholder needs and list every need with its statement in the matrix. It shall reject an invalid or duplicate need ID, a wrong cell count, an `Owner` column, a requirement citing an unknown need and a need that no requirement refines. | Every need is refined; no requirement refers to an undefined need. | High | T | Verified | STK-002, STK-004 |
| FR-TRC-008 | belaypin shall fail when a requirement document or the stakeholder document mentions an ID with a configured requirement, import or stakeholder prefix that is not defined. | Prose must not refer to requirements that do not exist. | High | T | Verified | STK-002 |
| FR-TRC-009 | When `order` lists ID prefixes, the matrix shall order the requirements by the first matching prefix and then by ID; belaypin shall reject a requirement that matches no listed prefix. | Existing matrices keep their order. | Medium | T | Verified | STK-004 |
| FR-TRC-010 | When `[tool.belaypin.trace.export]` is configured, `belaypin trace` shall also write a JSON requirements manifest of schema 1 with the package name and, per requirement, its ID, document, text, status, sources and the configured owner; `--check` shall fail when the manifest is stale. | A library ships its requirements to the projects that use it. | High | T | Verified | STK-001, STK-004 |
| FR-TRC-011 | For every `[[tool.belaypin.trace.imports]]` package, belaypin shall read and validate the manifest shipped in the installed package, or a file given with `--manifest PACKAGE=PATH`. It shall reject an ID defined both locally and by the package, accept references to its IDs, count it in the summary and stakeholder coverage, and list its requirements in a section titled with the installed version. | A system cites the requirements of the libraries it uses without copying them. | High | T | Verified | STK-001, STK-004 |
| FR-TRC-012 | When `export.needs` is true, the manifest shall also list every need of the stakeholder document with its ID and statement, in document order; `export.needs` shall require `stakeholders`. | A project shares the needs its users stated with the projects built on it. | Medium | T | Verified | STK-001, STK-004 |
| FR-TRC-013 | When an import sets `needs = true`, belaypin shall read the needs of its manifest, reject an invalid, duplicate or textless need and a need defined both locally and by another source, accept citations of the imported needs, and list each cited imported need with its source in the stakeholder coverage. An import without `prefixes` shall import needs only and shall not appear in the summary or as a requirements section. | A product cites the needs of the project it serves without copying them. | Medium | T | Verified | STK-001, STK-002, STK-004 |
| FR-TRC-014 | When an import configures `snapshot` (`file`, `repository`, `ref`, `path`), belaypin shall read the manifest from the committed snapshot file instead of an installed package and fail when the snapshot is missing, invalid, recorded for another source or modified; `belaypin pull [PACKAGE ...]` shall download the manifest of the configured `ref` from GitHub, validate it and write the snapshot with its SHA-256. | Projects in other ecosystems import a manifest at a reviewed, pinned version. | Medium | T | Verified | STK-001, STK-002 |

## Versioning

| ID | Requirement | Rationale | Prio | Verif. | Status | Source |
| --- | --- | --- | --- | --- | --- | --- |
| FR-VER-001 | belaypin shall read the `MAJOR.MINOR.PATCH` version from configured sources of the types `pyproject`, `package-json`, `json` (dotted key) and `regex` (one group). The first source is authoritative; every other source shall equal it. | Repositories keep their version in different files. | High | T | Verified | STK-001, STK-004 |
| FR-VER-002 | `belaypin version check` shall fail when the version is not `MAJOR.MINOR.PATCH`, when a source or its lock file (`uv.lock` editable entry, `package-lock.json`) differs, when a configured dependency pin differs from the installed package version, or when the changelog does not start with `## [Unreleased]` followed by dated, strictly descending sections whose newest equals the version. | Version drift is detected in CI. | High | T | Verified | STK-002 |
| FR-VER-003 | `belaypin version bump major`, `minor` or `patch` shall refuse an inconsistent project or an empty *Unreleased* section. Otherwise it shall move *Unreleased* into a section dated today and update every source and lock entry in place. It shall not commit or tag. | Releases are prepared reproducibly and reviewed before commit. | High | T | Verified | STK-003 |
| FR-VER-004 | `belaypin version release-tag TAG` shall read the existing tags from standard input and fail unless `TAG` is `v<version>`, exists and is the highest `vMAJOR.MINOR.PATCH` tag. | Only the latest release can be published. | High | T | Verified | STK-003 |
| FR-VER-005 | `belaypin version show` shall print the configured name and the version, followed by each dependency pin with the installed version. | Scripts and workflows read the version. | Medium | T | Verified | STK-001 |
| FR-VER-006 | `belaypin version pin` shall set every dependency pin configured in `[[tool.belaypin.version.pins]]` (package, file and a pattern with one group) to the version of the installed package. It shall fail when no pin is configured or the package is not installed, and shall not commit. | A system pins exactly the library version it was verified with. | Medium | T | Verified | STK-002, STK-004 |

## Command line

| ID | Requirement | Rationale | Prio | Verif. | Status | Source |
| --- | --- | --- | --- | --- | --- | --- |
| FR-CLI-001 | belaypin shall provide the `belaypin` console script and `python -m belaypin` with the subcommands `trace`, `pull`, `version`, `audit` and `vendor`, and the `--version` option. | Same interface locally, in Make and in CI. | High | T | Verified | STK-001 |
| FR-CLI-002 | belaypin shall exit with 0 on success and 1 on any reported problem, writing each problem as one `belaypin <command>: <problem>` line to standard error. | Gates and humans read the same output. | High | T | Verified | STK-002 |

## Repository audit

| ID | Requirement | Rationale | Prio | Verif. | Status | Source |
| --- | --- | --- | --- | --- | --- | --- |
| FR-AUD-001 | `belaypin audit` shall read the settings of the repository, maintainer and release environment configured in `[tool.belaypin.audit]` only through read-only GitHub CLI GET requests, report every deviation from FR-AUD-002..003, including failed requests, and name the settings that must be checked by hand. | Repository settings drift silently and are not part of the files. | Medium | T | Verified | STK-001 |
| FR-AUD-002 | The audit shall require a disabled wiki, automatic deletion of merged head branches, an active `protect_main` ruleset on the default branch with the deletion, non-fast-forward, pull request and non-empty required status checks rules, an active `protect_dev` ruleset on `dev` with the deletion rule, an active tag ruleset on `v*` with the deletion, non-fast-forward and update rules, no bypass actors in these rulesets and no automatic Copilot code review rule. | Protected branches and tags keep history and releases reviewable. | Medium | T | Verified | STK-001, STK-003 |
| FR-AUD-003 | The audit shall require that the release environment requires review by the configured maintainer, does not let administrators bypass it and deploys only from tags matching `v*`, and that every Dependabot update targets `dev`. | Releases need maintainer approval; updates enter through `dev`. | Medium | T | Verified | STK-001, STK-003 |
| FR-AUD-004 | Before the GitHub checks, the audit shall require that the repository `Makefile` defines every public target of the template Makefile in the template order, documents every public target with a `##` help text and declares it `.PHONY`, admits other public targets only when listed in `extra-make-targets`, and lets `check` run the template gates in the template order plus only listed extra targets. | Every repository is driven by the same commands, so a renamed or missing target fails before release work starts. | Medium | T | Verified | STK-001 |

## Vendored release assets

| ID | Requirement | Rationale | Prio | Verif. | Status | Source |
| --- | --- | --- | --- | --- | --- | --- |
| FR-VND-001 | Each `[[tool.belaypin.vendor]]` table shall name a vendored file by a unique `name` and give the GitHub `repository` (OWNER/NAME), the release `asset` file name, the relative destination `file`, the relative JSON `lock` file and optional `[[versions]]` tables, each a relative `file` and a `pattern` with exactly one group that records the vendored version. Names, files and lock files shall be unique and distinct. | A repository that ships another project's release build pins it declaratively instead of with its own script. | Medium | T | Verified | STK-001, STK-005 |
| FR-VND-002 | `belaypin vendor pull NAME VERSION` shall read release `vVERSION` of the repository through the GitHub REST API over HTTPS and require exactly one asset with the configured name, a published `sha256:` digest and the download URL `https://github.com/OWNER/NAME/releases/download/vVERSION/ASSET`. It shall download the asset, require its SHA-256 to equal the digest and only then write the file, the lock file `{version, url, sha256}` and every version pattern. It shall write nothing on any error and shall not commit. | Only the exact reviewed release build enters the repository, and its version is recorded wherever the project needs it. | Medium | T | Verified | STK-002, STK-005 |
| FR-VND-003 | `belaypin vendor check` and `belaypin version check` shall report, offline, every vendored file that is missing or whose SHA-256 differs from its lock, a lock that is not exactly `version`, `url` and `sha256` strings, a lock version that is not `MAJOR.MINOR.PATCH` or a URL that differs from the configured asset of that version, and every version pattern that does not match exactly once or records another version. | An edited or stale vendored file fails CI before release. | Medium | T | Verified | STK-002 |

## Reusable workflows

| ID | Requirement | Rationale | Prio | Verif. | Status | Source |
| --- | --- | --- | --- | --- | --- | --- |
| FR-WFL-001 | belaypin shall provide a reusable CI workflow that runs the Makefile contract targets `ci-deps`, `lint`, `markdownlint`, `spell`, `typecheck`, `reuse`, `traceability-check`, `version-check`, `test` (on a configurable list of runners), `build` and `docs`, and can fail when listed build outputs are not committed or not up to date. | Every repository runs the same gates; each repository's Makefile decides what a gate checks. | High | T, I | Verified | STK-001, STK-002 |
| FR-WFL-002 | belaypin shall provide a reusable release-build workflow that fails unless it runs for the latest release tag of the project version on `main` and every requirement is verified, then runs `make check` and hands the `dist` and documentation artifacts to the publishing jobs. | One release gate for every repository. | High | T, I | Verified | STK-003 |
| FR-WFL-003 | belaypin shall provide a reusable publish workflow that, after approval in a configurable GitHub environment or after the caller's own approved publishing job, creates the GitHub release with the built files and deploys the documentation site. | Every publishing step waits for maintainer approval; PyPI Trusted Publishing must stay in the caller. | High | T, I | Verified | STK-003, STK-005 |
| FR-WFL-004 | belaypin shall provide a reusable CodeQL workflow for a configurable list of languages that need no build. | Same code scanning everywhere. | Medium | T, I | Verified | STK-001 |
| FR-WFL-005 | belaypin shall provide an optional Home Assistant profile workflow that runs, on request, the HACS validation for a given category (by default) and hassfest. | Domain checks stay out of the core (CON-003). | Low | T, I | Verified | STK-001 |

## Project template

| ID | Requirement | Rationale | Prio | Verif. | Status | Source |
| --- | --- | --- | --- | --- | --- | --- |
| FR-TPL-001 | belaypin shall provide a Copier template that renders, for the kinds Python library, Home Assistant integration and Lovelace card and the licenses MIT and Apache-2.0, the agent instructions, contribution and security policies, code of conduct, pull request template, Dependabot configuration, spelling and REUSE configuration, a Makefile implementing the contract and the callers of the reusable workflows, each file with SPDX headers of the chosen license. | New and existing repositories start from the same process files. | High | T | Verified | STK-001 |
| FR-TPL-002 | The template shall create the starter files (contribution and security policies, Copilot and path-specific instructions, spelling and REUSE configuration, Makefile) only when they are missing, and shall keep all other files updatable with `copier update`. | Projects own their specific rules; shared files keep following the template. | High | T | Verified | STK-001, STK-004 |
| FR-TPL-004 | For the Home Assistant kinds, the template shall ask whether the project is distributed through HACS (default yes). When it is not, the template shall render no HACS validation: an integration keeps a `validate.yml` caller running only hassfest, and a card gets no `validate.yml`. | HACS requires a card that depends only on one integration of the same author to ship inside that integration; `copier update` must not restore its HACS check. | Medium | T | Verified | STK-001, STK-004 |
| FR-TPL-003 | The workflow callers rendered by the template shall pin the reusable workflows of the belaypin release that contains the template, and `belaypin version bump` shall keep that pin equal to the package version. | Updates arrive as reviewed releases, never from a moving branch. | High | T | Verified | STK-005 |

## Traceability

| Requirement | Design element | Verification |
| --- | --- | --- |
| FR-CFG-001..003 | `belaypin.config` | `tests/test_config.py`, `tests/test_cli.py` |
| FR-TRC-001 | `belaypin.markdown.parse_tables`, `Matrix.collect` | `tests/test_trace.py` |
| FR-TRC-002..003 | `Matrix.expand_ids`, `Matrix.collect` | `tests/test_trace.py` |
| FR-TRC-004 | `Matrix.render` | `tests/test_trace.py` (golden matrix) |
| FR-TRC-005..006 | `belaypin.trace.run` | `tests/test_trace.py`, `tests/test_cli.py`, `tests/test_imports.py` |
| FR-TRC-007..009 | `Matrix.needs`, `Matrix.collect`, `Matrix.render` | `tests/test_imports.py`, `tests/test_config.py` |
| FR-TRC-010 | `Matrix.render_manifest`, `belaypin.trace.run` | `tests/test_imports.py` |
| FR-TRC-011 | `belaypin.trace.load_import`, `belaypin.trace.parse_manifest`, `Matrix.render` | `tests/test_imports.py`, `tests/test_config.py` |
| FR-TRC-012 | `Matrix.render_manifest` | `tests/test_snapshots.py`, `tests/test_config.py` |
| FR-TRC-013 | `belaypin.trace.parse_manifest`, `Matrix.collect`, `Matrix.render` | `tests/test_snapshots.py`, `tests/test_config.py` |
| FR-TRC-014 | `belaypin.trace.load_import`, `belaypin.trace.pull`, `belaypin.cli` | `tests/test_snapshots.py`, `tests/test_config.py` |
| FR-VER-001..003 | `belaypin.version.Project` | `tests/test_version.py`, `tests/test_imports.py` |
| FR-VER-004 | `belaypin.version.check_release_tag` | `tests/test_version.py`, `tests/test_cli.py` |
| FR-VER-005 | `belaypin.cli`, `Project.show` | `tests/test_cli.py`, `tests/test_imports.py` |
| FR-VER-006 | `Project.pin` | `tests/test_imports.py` |
| FR-CLI-001..002 | `belaypin.cli`, `belaypin.__main__` | `tests/test_cli.py`, `tests/test_snapshots.py` |
| FR-AUD-001 | `belaypin.audit.run`, `belaypin.audit.gh_api`, `AuditConfig`, `belaypin.cli` | `tests/test_audit.py` |
| FR-AUD-002..003 | `belaypin.audit` | `tests/test_audit.py` |
| FR-AUD-004 | `belaypin.makefile`, `AuditConfig`, `belaypin.cli` | `tests/test_makefile.py`, `tests/test_audit.py`, `tests/test_template.py` |
| FR-VND-001 | `Vendor`, `belaypin.config` | `tests/test_vendor.py` |
| FR-VND-002 | `belaypin.vendor.pull`, `belaypin.cli` | `tests/test_vendor.py` |
| FR-VND-003 | `belaypin.vendor.check`, `Project.check`, `belaypin.cli` | `tests/test_vendor.py` |
| FR-WFL-001..005 | `.github/workflows/reusable-*.yml`, `Makefile` | `tests/test_workflows.py`, `tests/test_template.py`; CI and release runs |
| FR-TPL-001..002 | `copier.yml`, `template/` | `tests/test_template.py` |
| FR-TPL-004 | `copier.yml` (`hacs`), `template/.github/workflows/` validate caller, `reusable-ha-validate.yml` (`hacs` input) | `tests/test_template.py` |
| FR-TPL-003 | `copier.yml` (`belaypin_version`), `[tool.belaypin.version]` regex source | `tests/test_template.py`, `make version-check` |
