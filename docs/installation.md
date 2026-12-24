<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Installation

belaypin needs Python 3.14 or newer and has no runtime dependencies. It is
not yet published on PyPI; install it from a GitHub release tag.

## Development dependency (recommended)

Add belaypin to the development tools of the repository that uses it, pinned
to a release tag:

```bash
uv add --dev "belaypin @ git+https://github.com/OleksiyAntonov/belaypin@v0.1.0"
uv run belaypin --version
```

Non-Python repositories still need a `pyproject.toml` for the configuration
([CON-002](requirements/constraints.md)); a minimal file without a
`[project]` table is enough when belaypin runs as a tool:

```bash
uvx --from "git+https://github.com/OleksiyAntonov/belaypin@v0.1.0" belaypin version check
```

## Next steps

Add a `[tool.belaypin]` table as described in [Usage](usage.md) and replace
per-repository scripts with `belaypin trace` and `belaypin version` in the
Makefile and workflows.
