<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Reusable workflows

belaypin publishes GitHub Actions reusable workflows that run the same gates
in every repository. Each repository keeps thin callers in
`.github/workflows/` (rendered by the [template](template.md)) and pins a
belaypin release tag; Dependabot proposes updates of that tag.

```yaml
jobs:
  ci:
    uses: OleksiyAntonov/belaypin/.github/workflows/reusable-ci.yml@v0.2.0
```

## Makefile contract

The workflows never call tools directly; they run these Make targets, and the
repository's Makefile decides what each target checks:

| Target | Purpose |
| --- | --- |
| `ci-deps` | Install the locked dependencies without changing lock files. |
| `lint` | Linters and format checks. |
| `markdownlint` | Markdown style. |
| `spell` | Spelling. |
| `typecheck` | Strict type checks. |
| `reuse` | SPDX/REUSE compliance. |
| `test` | Tests, writing `coverage.xml` when coverage is uploaded. |
| `build` | Release files in `dist/`. |
| `traceability-check` | `belaypin trace --check`. |
| `version-check` | `belaypin version check`. |
| `docs` | Documentation site in `docs/_build/html`. |
| `check` | Every local gate, including `build` and `docs`. |

The template Makefile defines the complete target set and order, including the
local `setup`, `format`, `traceability`, `audit`, `version-*`, `docs-serve`
and `clean` targets. `belaypin audit` checks that every repository keeps these
names and this order; repository-specific targets are listed in
`extra-make-targets` ([usage](usage.md)).

Node.js is installed on every job (markdownlint and cspell run with `npx`);
when `package-lock.json` exists, its npm cache is used.

## Workflows

| Workflow | Jobs (check names) | Inputs |
| --- | --- | --- |
| `reusable-ci.yml` | `lint`, `test (<runner>)`, `build`, `Build documentation` | `python-version`, `node-version`, `test-os` (JSON list), `coverage`, `dist`, `tracked` |
| `reusable-release-build.yml` | `release build` | `python-version`, `node-version`, `dist`, `docs` |
| `reusable-publish.yml` | `approve`, `github-release`, `docs` | `approval-environment`, `files` |
| `reusable-codeql.yml` | `Analyze (<language>)` | `languages` (JSON list) |
| `reusable-ha-validate.yml` | `hassfest`, `hacs` | `category`, `hacs`, `hassfest` |

GitHub names the checks `<caller job> / <job>`, for example `ci / lint`.
Required status checks in rulesets must use these names.

`tracked` lists build outputs that must be committed: after `make build`,
the CI fails if they are untracked or changed. The release build fails unless
it runs for the latest release tag of the project version on `main` and every
requirement is verified, then runs `make check` and uploads the `dist` and
GitHub Pages artifacts.

## Release callers

The publish workflow gates the GitHub release and the documentation deployment
with the `approval-environment` (default `release`), which must require a
maintainer review and allow only `v*` tags.

PyPI Trusted Publishing does not accept reusable workflows, so packages keep
their `pypi` job in the caller. That job uses the approval environment and
publish runs without a second approval:

```yaml
jobs:
  build:
    uses: OleksiyAntonov/belaypin/.github/workflows/reusable-release-build.yml@v0.2.0
  pypi:
    needs: build
    runs-on: ubuntu-latest
    environment: release
    permissions:
      id-token: write
    steps:
      - uses: actions/download-artifact@v8.0.2
        with:
          name: dist
          path: dist/
      - uses: pypa/gh-action-pypi-publish@v1.14.3
  publish:
    needs: pypi
    uses: OleksiyAntonov/belaypin/.github/workflows/reusable-publish.yml@v0.2.0
    permissions:
      contents: write
      pages: write
      id-token: write
    with:
      approval-environment: ""
```

Callers grant the permissions the called jobs need: `contents: write`,
`pages: write` and `id-token: write` for publish; `security-events: write`,
`packages: read`, `actions: read` and `contents: read` for CodeQL.

## Home Assistant profile

`reusable-ha-validate.yml` is an optional profile: it runs the HACS validation
for `category` (`integration` or `plugin`) unless `hacs: false` and, with
`hassfest: true`, hassfest. The core workflows contain no domain-specific
steps.

The template renders the caller `validate.yml` for the kinds
`ha-integration` (`category: integration`, `hassfest: true`) and
`lovelace-card` (`category: plugin`). It runs on pushes to `main`, pull
requests, weekly and on demand. When the answer `hacs` is `false`, an
integration's caller sets `hacs: false` and runs only hassfest, and a card
gets no `validate.yml`; `copier update` then removes the HACS check. Also
remove `validate / hacs` from the required status checks of the rulesets.

The rest of the profile is configuration of the core commands:

| Need | Configuration |
| --- | --- |
| Integration version in `manifest.json` | A `json` version source; `version bump` updates it with the package version. |
| Card version in `package.json` | A `package-json` version source, also checking `package-lock.json`. |
| Library requirement in `manifest.json` | A version pin, checked by `version check` and set by `version pin`. |
| Library requirements in the matrix | A `trace` import of the installed library or of a pulled snapshot. |

```toml
[[tool.belaypin.version.sources]]
type = "json"
file = "custom_components/DOMAIN/manifest.json"

[[tool.belaypin.version.pins]]
package = "widgetlib"
file = "custom_components/DOMAIN/manifest.json"
pattern = '"widgetlib==([^"]*)"'
```

See [Usage](usage.md) for the keys.
