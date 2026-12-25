<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Requirements

| Item | Value |
| --- | --- |
| Document | Requirements overview |
| Product | `belaypin` package and CLI |
| Version | 0.1.2 |
| Author | Oleksiy Antonov |
| Related | [Design](../design.md), [Traceability matrix](traceability.md) |

belaypin is the shared development-process toolkit of the maintainer's
repositories. It is domain-neutral: Home Assistant extensions are its first
users, but nothing in the core depends on them. belaypin follows its own
process; these documents and the generated
[traceability matrix](traceability.md) are checked with the `belaypin` CLI
itself.

## Stakeholder needs

| ID | Need |
| --- | --- |
| STK-001 | Use one consistent development process (requirements, traceability, versioning, releases) in every repository, independent of its language or domain. |
| STK-002 | Detect inconsistent process data, such as a stale matrix, an untraced requirement or version drift, in CI before anything is released. |
| STK-003 | Publish a release only after maintainer approval and with every requirement verified. |
| STK-004 | Migrate existing repositories without rewriting their requirement documents or changing their generated output. |
| STK-005 | Install and update belaypin in every repository like any other development dependency, pinned to a reviewed release whose files cannot change after publication. |

## Attributes

| Attribute | Values |
| --- | --- |
| Prio | Critical, High, Medium, Low |
| Verif. | T (test), I (inspection), A (analysis), D (demonstration) |
| Status | Draft, Implemented (missing checks in brackets), Verified, Open, Rejected, Obsolete |

Priorities express importance, independently of the normative **shall**
wording: Critical is reserved for safety prohibitions (NFR-SAFE-001), High
replaces Must, Medium replaces Should and Low replaces Could.

Every requirement must be **Verified** before a public release
(`belaypin trace --require-verified`). Requirement IDs are stable; follow
[Writing requirements](writing.md).

```{toctree}
:maxdepth: 1

functional
non-functional
constraints
traceability
writing
```
