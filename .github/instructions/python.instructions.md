---
applyTo: "**/*.py"
---
<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Python rules

- The package lives in `src/belaypin/`; tests in `tests/`; Sphinx helpers in
  `docs/`.
- Use only the Python standard library at runtime.
- Start every file with the two SPDX comment lines, then a module docstring.
- Use `from __future__ import annotations` and full type hints (mypy strict).
- Keep lines within 100 characters; let `ruff format` decide formatting.
- Catch specific exceptions.
- Never edit `tests/fixtures/`; they hold synthetic projects whose expected
  output was produced by the former generator (golden references).
