<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Project template

The repository is a [Copier](https://copier.readthedocs.io/) template for
projects managed by belaypin. It renders the shared process files for the
kinds `python-library`, `ha-integration` and `lovelace-card` under MIT or
Apache-2.0.

```bash
uvx copier copy gh:OleksiyAntonov/belaypin my-project
```

Copier asks for the project name, repository, description, kind, the PyPI
distribution (libraries), the import package or integration domain, the card
bundle name (cards), whether the project is distributed through HACS
(Home Assistant kinds), the release environment, license, author, GitHub owner
and the first copyright year. The answers are stored in
`.copier-answers.yml`.

## Files

Managed files follow the template and are updated with `copier update`, which
merges template changes with local edits:

- `AGENTS.md`, `CODE_OF_CONDUCT.md`, `.github/CODEOWNERS`
- `.github/pull_request_template.md`, `.github/dependabot.yml`
- `.github/workflows/ci.yml`, `codeql.yml`, `release.yml` and, for Home
  Assistant kinds, `validate.yml` (a card distributed without HACS, answer
  `hacs: false`, has none)

Starter files are created only when missing; afterwards the project owns them:

- `CONTRIBUTING.md`, `SECURITY.md` (complete the scope notes)
- `.github/copilot-instructions.md` and `.github/instructions/*`
- `cspell.json`, `REUSE.toml`
- `Makefile`, implementing the [Makefile contract](workflows.md)

The template adds no license text; run `uv run reuse download --all` after
the first copy. Requirement documents, `pyproject.toml` and the
`[tool.belaypin]` table are written per project, see [Usage](usage.md).
For `make audit`, add the audit table with the answers `github_owner` and
`release_environment`:

```toml
[tool.belaypin.audit]
repository = "OWNER/NAME"
reviewer = "OWNER"
release-environment = "release"
```

## Existing repositories

```bash
uvx copier copy --overwrite gh:OleksiyAntonov/belaypin .
git diff
```

Existing starter files are kept. Review the diff of the managed files and
restore project-specific lines, such as Dependabot ignores; later
`copier update` runs keep such edits.

## Versions

The callers pin the reusable workflows of the belaypin release that contains
the template (`belaypin_version` in `copier.yml`); `belaypin version bump`
keeps it equal to the package version. `copier update` moves the pin to the
newest release.
