<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Non-functional requirements

| Item | Value |
| --- | --- |
| Document | Non-functional requirements |
| Product | `weather-station` sample service |
| Version | 0.1.0 |
| Author | Oleksiy Antonov |
| ID prefixes | `NFR-PERF`, `NFR-SEC` |
| Related | [Requirements overview](index.md), [Design](../design.md) |

## Performance

| ID | Requirement | Rationale | Prio | Verif. | Status | Source |
| --- | --- | --- | --- | --- | --- | --- |
| NFR-PERF-001 | The `/latest` endpoint shall answer within 200 ms on the target board. | Dashboards refresh frequently. | Should | T | Verified | STK-002 |

## Security

| ID | Requirement | Rationale | Prio | Verif. | Status | Source |
| --- | --- | --- | --- | --- | --- | --- |
| NFR-SEC-001 | The HTTP interface shall be read-only. | Nothing outside the station may change its data. | Must | T, I | Verified | STK-003 |
| NFR-SEC-002 | The service shall run as an unprivileged user. | Limits the impact of a compromise. | Must | I | Implemented | STK-003 |

## Traceability

| Requirement | Design element | Verification |
| --- | --- | --- |
| NFR-PERF-001 | `/latest` cache | `tests/test_api.py`; measurement on the board |
| NFR-SEC-001 | Route table without write methods | `tests/test_api.py` |
| NFR-SEC-001 | Route table without write methods | code inspection |
| NFR-SEC-002 | Service unit file | inspection |
