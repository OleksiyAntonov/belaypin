<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Non-functional requirements

| Item | Value |
| --- | --- |
| Document | Non-functional requirements |
| Product | `belaypin` package and CLI |
| Version | 0.1.0 |
| Author | Oleksiy Antonov |
| ID prefixes | `NFR-*` |
| Related | [Requirements overview](index.md), [Design](../design.md) |

| ID | Requirement | Rationale | Prio | Verif. | Status | Source |
| --- | --- | --- | --- | --- | --- | --- |
| NFR-PORT-001 | belaypin shall run on CPython 3.14 or newer on Linux, macOS and Windows without a runtime dependency outside the standard library. | Usable in any repository and CI runner. | High | T, I | Verified | STK-001 |
| NFR-COMP-001 | Given an equivalent configuration, `belaypin trace` shall produce a matrix byte-identical to the per-repository `scripts/traceability.py` it replaces. | Migration must not change committed output. | High | T | Verified | STK-004 |
| NFR-DET-001 | Generated files shall depend only on the input files and the configuration (UTF-8, LF line endings); a repeated run shall not change them. | Drift checks must be reliable. | High | T | Verified | STK-002 |
| NFR-SAFE-001 | belaypin shall not run git and shall access the network only in `pull`, which downloads the configured manifests over HTTPS, in `vendor pull`, which reads the configured GitHub release and downloads its asset over HTTPS, and in `audit`, which sends read-only GitHub CLI GET requests. It shall write only the traceability matrix and the configured requirements manifest, on `pull` the configured snapshots, on `version bump` the changelog, the version sources and their lock files, on `version pin` the files with the configured dependency pins, and on `vendor pull` the configured vendored file, its lock file and its version files. | A process tool must not change a repository unexpectedly. | Critical | T, I | Verified | STK-002 |
| NFR-QUAL-001 | The code shall pass ruff, strict mypy and REUSE, and its tests shall cover at least 95 % of branches and statements. | The process tool is held to the standard it enforces. | High | T | Verified | STK-002 |
| NFR-SELF-001 | belaypin shall manage its own requirements, traceability matrix and version with its own CLI, checked in CI and in the release workflow, and shall run its CI, CodeQL and release through its own reusable workflows. | The process is recursive: the framework proves itself first. | High | T, I | Verified | STK-001 |
| NFR-DOC-001 | Examples in the documentation and the test data shall use fictitious identities, such as the person Max Mustermann, the GitHub account `max-mustermann` and repositories such as `max-mustermann/example-card`, and shall not name a real person, account or third-party repository. References that identify belaypin itself (copyright holder, maintainer contact, its own repository, workflow references and template defaults) are facts, not examples. | Public documentation must not expose personal data or present a real project as part of belaypin. | High | I | Verified | STK-001 |

## Traceability

| Requirement | Design element | Verification |
| --- | --- | --- |
| NFR-PORT-001 | `pyproject.toml` (`requires-python`, empty `dependencies`) | Inspection; CI test job |
| NFR-COMP-001 | `Matrix.render`, `note` option | `tests/test_trace.py` (golden matrix) |
| NFR-DET-001 | Sorted rendering, UTF-8 writes, `.gitattributes` | `tests/test_trace.py`; `make check` |
| NFR-SAFE-001 | `belaypin.trace.run`, `belaypin.trace.pull`, `belaypin.audit.gh_api`, `belaypin.version.Project.bump`, `belaypin.version.Project.pin`, `belaypin.vendor.pull` | `tests/test_version.py`, `tests/test_snapshots.py`, `tests/test_audit.py`, `tests/test_vendor.py`; inspection |
| NFR-QUAL-001 | Tool settings in `pyproject.toml`, `Makefile` | `make check`; CI |
| NFR-SELF-001 | `[tool.belaypin]` in `pyproject.toml`, `Makefile`, workflows | `make check`, `tests/test_workflows.py`; inspection |
| NFR-DOC-001 | `docs/`, `tests/fixtures/` | Inspection in review |
