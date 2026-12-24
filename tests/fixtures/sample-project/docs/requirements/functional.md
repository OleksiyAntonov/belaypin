<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Functional requirements

| Item | Value |
| --- | --- |
| Document | Functional requirements |
| Product | `weather-station` sample service |
| Version | 0.1.0 |
| Author | Oleksiy Antonov |
| ID prefixes | `FR-STN` |
| Related | [Requirements overview](index.md), [Design](../design.md) |

## Measurement

| ID | Requirement | Rationale | Prio | Verif. | Status | Source |
| --- | --- | --- | --- | --- | --- | --- |
| FR-STN-001 | The service shall read temperature, humidity and pressure from the sensor every 60 seconds. | Regular samples are the basis of every report. | Must | T | Verified | STK-001 |
| FR-STN-002 | The service shall discard a sample outside the sensor's specified range and log the rejected value. | Out-of-range values indicate a faulty reading. | Must | T | Verified | STK-001 |
| FR-STN-003 | The service shall average the samples of each full hour into one hourly record. | Hourly records keep the history compact. | Should | T | Implemented | STK-001, STK-002 |

## Reporting

| ID | Requirement | Rationale | Prio | Verif. | Status | Source |
| --- | --- | --- | --- | --- | --- | --- |
| FR-STN-004 | The service shall publish the latest hourly record as JSON over HTTP. | Dashboards poll one stable endpoint. | Must | T, D | Verified | STK-002 |
| FR-STN-005 | The service shall export the hourly records of a selected day as CSV. | Users analyse days in a spreadsheet. | Could | T | Open | STK-002 |
| FR-STN-006 | The service shall send a frost warning when the hourly temperature falls below 0 °C. | Plants and pipes need protection. | Should | D | Deferred | |

## Traceability

| Requirement | Design element | Verification |
| --- | --- | --- |
| FR-STN-001..002 | `Sampler.read` | `tests/test_sampler.py` |
| FR-STN-002 | Range table in `limits.py` | code inspection |
| FR-STN-003 | `Aggregator.hourly` | `tests/test_aggregator.py` |
| FR-STN-004 | `/latest` route | `tests/test_api.py`; demonstration with a dashboard |
| FR-STN-005 | `/export` route | `tests/test_api.py` |
| FR-STN-006 | Not designed yet | — |
