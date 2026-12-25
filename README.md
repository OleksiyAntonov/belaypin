<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# belaypin

[![CI](https://github.com/OleksiyAntonov/belaypin/actions/workflows/ci.yml/badge.svg)](https://github.com/OleksiyAntonov/belaypin/actions/workflows/ci.yml)

Development-process toolkit for any repository: requirement documents, a
generated traceability matrix, version and changelog checks and release
gates, configured in one `[tool.belaypin]` table and run the same way
locally, in Make and in CI, plus reusable GitHub workflows and a Copier
project template. Pure Python 3.14+, no runtime dependencies.
belaypin is managed by its own process.

```bash
uv run belaypin trace --check      # traceability matrix up to date?
uv run belaypin version check      # version, lock file and changelog consistent?
```

## Documentation

- [Installation](https://oleksiyantonov.github.io/belaypin/installation.html)
- [Usage and configuration](https://oleksiyantonov.github.io/belaypin/usage.html)
- [Reusable workflows](https://oleksiyantonov.github.io/belaypin/workflows.html)
  and [project template](https://oleksiyantonov.github.io/belaypin/template.html)
- [Documentation home](https://oleksiyantonov.github.io/belaypin/)
- [Release procedure](https://oleksiyantonov.github.io/belaypin/versioning.html)
  and [changelog](https://github.com/OleksiyAntonov/belaypin/blob/main/CHANGELOG.md)

## Support and license

- [Issues](https://github.com/OleksiyAntonov/belaypin/issues)
- [Contributing](https://github.com/OleksiyAntonov/belaypin/blob/main/CONTRIBUTING.md)
- [Security](https://github.com/OleksiyAntonov/belaypin/blob/main/SECURITY.md)
- [MIT License](https://github.com/OleksiyAntonov/belaypin/blob/main/LICENSE)
