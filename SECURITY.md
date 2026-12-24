<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Security policy

## Supported versions

Only the latest release receives fixes, including security fixes, for as
long as the project is maintained. There is no fixed end date.

## Reporting a vulnerability

Private vulnerability reporting is enabled for this repository. To report a
vulnerability, use GitHub's
[Report a vulnerability](https://github.com/OleksiyAntonov/belaypin/security/advisories/new)
flow; do not open a public issue. Include the affected version, a description
and steps to reproduce. Do not include network addresses or access tokens.

This is a volunteer project with a single maintainer; no response or fix
times are promised. Reports are handled as time allows and fixes are
published in a new release with a CHANGELOG entry.

## Scope notes

belaypin runs locally and in CI with the rights of the calling user. It reads
the repository files named in its configuration, writes only the
traceability matrix and, on `version bump`, the changelog and version files,
never runs git and never accesses the network.
