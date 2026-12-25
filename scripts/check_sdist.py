# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Fail unless every tar header of the given source distributions is pax, as PyPI requires."""

from __future__ import annotations

import gzip
from pathlib import Path
import sys
import tarfile

BLOCK = 512
POSIX = tarfile.POSIX_MAGIC


def problems(path: Path) -> list[str]:
    """Return the members of ``path`` whose tar header is not POSIX."""
    data = gzip.decompress(path.read_bytes())
    found = []
    with tarfile.open(path) as archive:
        for member in archive.getmembers():
            magic = data[member.offset + 257 : member.offset + 265]
            if magic != POSIX:
                found.append(f"{path}: {member.name}: {magic!r} is not a pax header")
    if not data[:BLOCK].strip(b"\0"):
        found.append(f"{path}: empty archive")
    return found


def main(paths: list[str]) -> int:
    """Check every path and return the exit status."""
    found = [problem for path in paths for problem in problems(Path(path))]
    for problem in found:
        sys.stderr.write(f"{problem}\n")
    return 1 if found or not paths else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
