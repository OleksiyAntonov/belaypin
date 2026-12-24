# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Minimal GitHub-flavoured Markdown table parsing (FR-TRC-001)."""

from __future__ import annotations

import re

Table = tuple[list[str], list[list[str]]]

_SEPARATOR_RE = re.compile(r"^\|(?:\s*:?-{3,}:?\s*\|)+$")


def split_row(line: str) -> list[str]:
    """Split one table row into stripped cells."""
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def parse_tables(text: str) -> list[Table]:
    """Return every Markdown table in ``text`` as ``(header, rows)``."""
    tables: list[Table] = []
    lines = text.splitlines()
    index = 0
    while index < len(lines) - 1:
        if lines[index].startswith("|") and _SEPARATOR_RE.match(lines[index + 1]):
            header = split_row(lines[index])
            rows: list[list[str]] = []
            index += 2
            while index < len(lines) and lines[index].startswith("|"):
                rows.append(split_row(lines[index]))
                index += 1
            tables.append((header, rows))
        else:
            index += 1
    return tables
