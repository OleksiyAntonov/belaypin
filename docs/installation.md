<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Installation

belaypin needs Python 3.14 or newer and has no runtime dependencies. It is
published on [PyPI](https://pypi.org/project/belaypin/) from version 0.1.1.

## Development dependency (recommended)

Add belaypin to the development tools of the repository that uses it, pinned
to an exact release:

```bash
uv add --dev "belaypin==0.1.1"
uv run belaypin --version
```

`uv.lock` records the hashes of the published files. Dependabot (`uv`
ecosystem) proposes new belaypin releases as pull requests.

Non-Python repositories still need a `pyproject.toml` for the configuration
([CON-002](requirements/constraints.md)); a minimal file without a
`[project]` table is enough when belaypin runs as a tool:

```bash
uvx belaypin@0.1.1 version check
```

## From a release tag

Version 0.1.0 exists only as a GitHub release. To test an unreleased commit or
to use 0.1.0, install from a tag instead of PyPI:

```bash
uv add --dev "belaypin @ git+https://github.com/OleksiyAntonov/belaypin@v0.1.0"
```

## Next steps

Add a `[tool.belaypin]` table as described in [Usage](usage.md) and replace
per-repository scripts with `belaypin trace` and `belaypin version` in the
Makefile and workflows.
