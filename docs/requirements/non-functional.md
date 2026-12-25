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
| NFR-SAFE-001 | belaypin shall not run git and shall access the network only in `pull`, which downloads the configured manifests over HTTPS, and in `audit`, which sends read-only GitHub CLI GET requests. It shall write only the traceability matrix and the configured requirements manifest, on `pull` the configured snapshots, on `version bump` the changelog, the version sources and their lock files, and on `version pin` the files with the configured dependency pins. | A process tool must not change a repository unexpectedly. | Critical | T, I | Verified | STK-002 |
| NFR-QUAL-001 | The code shall pass ruff, strict mypy and REUSE, and its tests shall cover at least 95 % of branches and statements. | The process tool is held to the standard it enforces. | High | T | Verified | STK-002 |
| NFR-SELF-001 | belaypin shall manage its own requirements, traceability matrix and version with its own CLI, checked in CI and in the release workflow, and shall run its CI, CodeQL and release through its own reusable workflows. | The process is recursive: the framework proves itself first. | High | T, I | Verified | STK-001 |

## Traceability

| Requirement | Design element | Verification |
| --- | --- | --- |
| NFR-PORT-001 | `pyproject.toml` (`requires-python`, empty `dependencies`) | Inspection; CI test job |
| NFR-COMP-001 | `Matrix.render`, `note` option | `tests/test_trace.py` (golden matrix) |
| NFR-DET-001 | Sorted rendering, UTF-8 writes, `.gitattributes` | `tests/test_trace.py`; `make check` |
| NFR-SAFE-001 | `belaypin.trace.run`, `belaypin.trace.pull`, `belaypin.audit.gh_api`, `belaypin.version.Project.bump`, `belaypin.version.Project.pin` | `tests/test_version.py`, `tests/test_snapshots.py`, `tests/test_audit.py`; inspection |
| NFR-QUAL-001 | Tool settings in `pyproject.toml`, `Makefile` | `make check`; CI |
| NFR-SELF-001 | `[tool.belaypin]` in `pyproject.toml`, `Makefile`, workflows | `make check`, `tests/test_workflows.py`; inspection |
