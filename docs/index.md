<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# belaypin

belaypin keeps the development process of a repository consistent:
requirement documents, a generated traceability matrix, version and changelog
checks and release gates. It is configured in one `[tool.belaypin]` table and
runs the same way locally, in Make and in CI, for any repository and
language.

belaypin follows its own process: its
[requirements](requirements/index.md) and
[traceability matrix](requirements/traceability.md) are checked with the
`belaypin` CLI in every CI run and before every release.

```{toctree}
:caption: Getting started
:maxdepth: 2

installation
usage
workflows
template
```

```{toctree}
:caption: Development
:maxdepth: 2

requirements/index
design
development
versioning
```
