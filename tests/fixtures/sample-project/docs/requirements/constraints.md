<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Constraints

| Item | Value |
| --- | --- |
| Document | Constraints |
| Product | `weather-station` sample service |
| Version | 0.1.0 |
| Author | Oleksiy Antonov |
| ID prefixes | `CON-STN` |
| Related | [Requirements overview](index.md), [Design](../design.md) |

## Constraints

| ID | Requirement | Rationale | Prio | Verif. | Status | Source |
| --- | --- | --- | --- | --- | --- | --- |
| CON-STN-001 | The service shall run on a single-board computer without internet access. | The station is installed off-grid. | Must | I | Verified | STK-001, STK-003 |
| CON-STN-002 | The service shall be distributed under the MIT license. | Matches the other projects. | Must | I | Verified | |

## Traceability

| Requirement | Design element | Verification |
| --- | --- | --- |
| CON-STN-001, CON-STN-002 | Deployment guide | inspection |
