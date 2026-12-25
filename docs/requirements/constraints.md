<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Constraints

| Item | Value |
| --- | --- |
| Document | Constraints |
| Product | `belaypin` package and CLI |
| Version | 0.1.2 |
| Author | Oleksiy Antonov |
| ID prefixes | `CON` |
| Related | [Requirements overview](index.md), [Design](../design.md) |

| ID | Constraint | Rationale | Prio | Verif. | Status | Source |
| --- | --- | --- | --- | --- | --- | --- |
| CON-001 | belaypin shall be licensed under MIT and be REUSE compliant. | Usable in public and private repositories. | High | T | Verified | STK-001 |
| CON-002 | The configuration shall live in `pyproject.toml` under `[tool.belaypin]`, also in repositories that are not Python projects. | One well-known place, read with `tomllib`. | High | T | Verified | STK-001 |
| CON-003 | The core shall contain no logic specific to a domain or ecosystem other than reading version files; domain checks (for example Home Assistant) shall be optional profiles. | belaypin serves any repository. | High | I | Verified | STK-001 |
| CON-004 | Releases shall be published only from a `vMAJOR.MINOR.PATCH` tag on `main` by the manually dispatched release workflow, after maintainer approval in the `release` environment. | Every release is reviewed. | High | I | Verified | STK-003 |
| CON-005 | After that approval, the release workflow shall publish the sdist and wheel it built and checked to PyPI through Trusted Publishing, without a stored token, and only then attach the same files to the GitHub release. Before publishing, the built wheel shall be installed into an isolated environment and run. | Repositories install a release with standard tools and get updates as dependency pull requests; PyPI files are immutable. | High | T, I | Verified | STK-003, STK-005 |

## Traceability

| Requirement | Design element | Verification |
| --- | --- | --- |
| CON-001 | `LICENSE`, SPDX headers, `REUSE.toml` | `make reuse` |
| CON-002 | `belaypin.config` | `tests/test_config.py` |
| CON-003 | Module layout in [Design](../design.md), `.github/workflows/reusable-ha-validate.yml` | Inspection |
| CON-004 | `.github/workflows/release.yml`, `reusable-release-build.yml` | Inspection |
| CON-005 | `.github/workflows/release.yml` (`pypi` job), `reusable-publish.yml`, `make build` | `make build` wheel run in CI and the release workflow, inspection |
