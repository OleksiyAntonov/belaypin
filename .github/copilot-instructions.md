<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Copilot instructions for belaypin

belaypin is a domain-neutral development-process toolkit: requirement
documents, a generated traceability matrix, version and changelog checks and
release gates for any repository. It is recursive: this repository is
managed by its own process.

## Repository layout

| Path | Content |
| --- | --- |
| `src/belaypin/` | Package: `cli`, `config`, `markdown`, `trace`, `version`. |
| `tests/` | pytest tests; `tests/fixtures/` holds synthetic golden projects with reference output. |
| `docs/requirements/` | Stakeholder needs and requirements, one document per type (overview in `index.md`). |
| `docs/design.md` | Architecture and detailed design. |
| `docs/conf.py`, `docs/index.md` | Sphinx documentation site (MyST Markdown). |
| `.github/workflows/` | Reusable workflows (`reusable-*.yml`) and their own callers: CI, CodeQL and release. |
| `copier.yml`, `template/` | Copier project template. |

## Commands

Use `uv` with Python 3.14+; Node.js for markdownlint and cspell. `make check`
must pass before you finish:

- `make setup` — `uv sync`; `make ci-deps` installs exactly from `uv.lock`
- `make lint` / `make format` — ruff
- `make markdownlint` and `make spell` — Markdown style and cspell, both
  with 0 issues
- `make typecheck` — strict mypy
- `make reuse` — SPDX/REUSE compliance
- `make test` — pytest with at least 95 % coverage
- `make build` — sdist and wheel
- `make traceability` / `make traceability-check` — `belaypin trace` on
  this repository
- `make docs` — Sphinx site with warnings as errors
- `make version-show` / `make version-check`,
  `make version-major|minor|patch` (or `make version-bump PART=…`)

## Mandatory rules

1. **Domain-neutral core (CON-003).** No logic for a specific domain or
   ecosystem (for example Home Assistant) in the core; such checks belong in
   optional profiles.
2. **Standard library only (NFR-PORT-001).** No runtime dependencies.
   Development dependencies are pinned in `pyproject.toml` and locked in
   `uv.lock`.
3. **Safety (NFR-SAFE-001).** belaypin never runs git, never accesses the
   network and writes only the traceability matrix and, on `version bump`,
   the changelog, version sources and their lock files.
4. **Compatibility (NFR-COMP-001).** The matrix output must stay
   byte-identical to the former per-repository generator; the golden test on
   `tests/fixtures/sample-project/` enforces it. Never edit the fixtures to
   make a test pass.
5. **Self-application (NFR-SELF-001).** The `[tool.belaypin]` table in
   `pyproject.toml` configures this repository. CI runs
   `belaypin trace --check` and `belaypin version check`; the release runs
   `belaypin version release-tag` and `belaypin trace --require-verified`.
6. **Requirements traceability.** Reference requirement IDs (`FR-CFG-*`,
   `FR-TRC-*`, `FR-VER-*`, `FR-CLI-*`, `NFR-*`, `CON-*`) in docstrings and
   tests. When behaviour changes, update the matching document in
   `docs/requirements/` (including its Traceability section),
   `docs/design.md` and `docs/usage.md` in the same change. Sources cite the
   stakeholder needs (`STK-*`) in `docs/requirements/index.md`.
   `docs/requirements/traceability.md` is generated: run
   `make traceability` and commit the result. New and changed requirements
   follow `docs/requirements/writing.md`. Tables omit Owner.
7. **Licensing.** The project is MIT. Every own file carries the SPDX header
   naming Oleksiy Antonov and `MIT` (Markdown: HTML comment; JSON, `uv.lock`
   and `py.typed`: via `REUSE.toml`). Never copy code from unlicensed or GPL
   projects.
8. **Privacy.** Never commit IP addresses, host names, access tokens or
   private repository data; fixtures contain only public repository content.
9. **Git.** Never commit, tag or push autonomously. Branch flow is
   `main` ← `dev` ← feature branches. Protect the persistent `dev` branch
   with an active deletion ruleset targeting `refs/heads/dev`, without
   bypass actors. Dependabot version-update PRs MUST target `dev` for every
   ecosystem in `.github/dependabot.yml`.
10. **Lint rules.** When adding or changing a lint/CI rule, update this file
    in the same change with the resulting permanent requirement. `cspell.json`
    uses English only; keep project words sorted and unique. cspell and
    markdownlint ignore `tests/fixtures/`.
11. **Changelog.** Until the first release is published, keep *Unreleased*
    in `CHANGELOG.md` empty and add no entries. Afterwards, add
    user-visible changes under *Unreleased*.
12. **Documentation site.** Write documentation in MyST Markdown, wrapped at
    80 columns. `make docs` must build without warnings. Keep `README.md`
    compact with links to the site. New pages must be added to a toctree in
    `docs/index.md`. PRs and `main` builds never deploy the site.
13. **Versioning.** The version lives in `[project]` of `pyproject.toml`
    (mirrored in `uv.lock`), `MAJOR.MINOR.PATCH` without suffixes. Never
    edit versions or release sections by hand: use `make version-*`.
    Dispatch `release.yml` manually from the latest `v<version>` tag on
    `main`; after maintainer approval in the `release` environment it
    publishes the sdist and wheel to PyPI (Trusted Publishing, no token),
    attaches them to a GitHub release, then deploys Pages.
