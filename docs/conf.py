# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Sphinx configuration for the belaypin documentation site."""

from __future__ import annotations

from pathlib import Path
import sys
import tomllib

__version__ = tomllib.loads((Path(__file__).parent.parent / "pyproject.toml").read_text("utf-8"))[
    "project"
]["version"]

sys.path.insert(0, str(Path(__file__).parent / "_ext"))

project = "belaypin"
author = "Oleksiy Antonov"
copyright = "2026, Oleksiy Antonov"  # noqa: A001
release = __version__
version = __version__

extensions = [
    "myst_parser",
    "sphinxcontrib.mermaid",
    "reqlinks",
]


source_suffix = {".md": "markdown"}
root_doc = "index"
exclude_patterns = ["_build"]

myst_heading_anchors = 3
myst_fence_as_directive = ["mermaid"]

html_theme = "furo"
html_title = f"{project} v{release}"
html_show_sourcelink = False
html_copy_source = False
html_static_path = ["_static"]
html_css_files = ["custom.css"]
