<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Contributing

Participation in this project is governed by the
[Code of Conduct](CODE_OF_CONDUCT.md).

## Setup

Requires [uv](https://docs.astral.sh/uv/) and Python 3.14 or newer; the
Markdown and spelling checks also need [Node.js](https://nodejs.org/).

```bash
make setup       # uv sync
make check       # lint, markdownlint, spelling, types, reuse, tests, traceability, versions, build, docs
make docs-serve  # documentation preview at http://127.0.0.1:8000
```

Run `make help` for all targets.

## Rules

- **License:** contributions are accepted under MIT (inbound = outbound).
  Every new file needs the SPDX header (see existing files); JSON files are
  covered by `REUSE.toml`. `make reuse` must pass.
- **Clean room:** never copy code from projects without a license or with an
  incompatible license (for example GPL).
- **Scope:** the core stays domain-neutral and uses only the Python standard
  library; it never runs git or accesses the network.
- **Traceability:** reference requirement IDs from
  [docs/requirements/](docs/requirements/index.md) in docstrings and tests.
  Run `make traceability` after changing a requirement; never edit the
  generated [traceability matrix](docs/requirements/traceability.md).
- **Changelog:** keep *Unreleased* in `CHANGELOG.md` empty until the first
  release is published; afterwards add an entry there for each change.
- **Versions:** bump only with the `make version-*` targets; see
  [docs/versioning.md](docs/versioning.md).

## Commit messages

Use short imperative subjects, for example `Add audit command`.
