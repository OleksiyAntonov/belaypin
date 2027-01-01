<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Usage

## Commands

| Command | Purpose |
| --- | --- |
| `belaypin trace` | Write the traceability matrix and the configured requirements manifest. |
| `belaypin trace --check` | Fail if the matrix or manifest is stale or the requirement data is inconsistent; writes nothing. |
| `belaypin trace --manifest PACKAGE=PATH` | Use the manifest file `PATH` instead of the one installed with `PACKAGE` (repeatable). |
| `belaypin pull [PACKAGE ...]` | Download the manifests of the snapshot imports (default: all) and rewrite their snapshot files. |
| `belaypin trace --require-verified` | As `--check`, and fail for every own or imported requirement that is not `Verified` (release gate). |
| `belaypin version show` | Print the name and version, then each dependency pin with the installed version. |
| `belaypin version check` | Fail on an invalid version, a differing source or lock file, a pin that differs from the installed package, or a stale changelog. |
| `belaypin version pin` | Set every dependency pin to the installed package version. |
| `belaypin version bump major\|minor\|patch` | Move *Unreleased* into a dated section and update every version source. |
| `git tag --list \| belaypin version release-tag vX.Y.Z` | Fail unless the tag matches the version and is the latest release tag. |
| `belaypin vendor pull NAME VERSION` | Download release `vVERSION` of the vendored asset `NAME`, verify its published SHA-256 digest and write the file, its lock and its version patterns. |
| `belaypin vendor check` | Fail unless every vendored file matches its lock and version patterns; offline, also part of `version check`. |
| `belaypin audit` | Check the GitHub repository settings against the conventions (read-only, needs `gh`). |
| `belaypin --version` | Print the belaypin version. |

`--root DIR` (before the command) selects the project directory; otherwise
belaypin uses the nearest directory at or above the working directory whose
`pyproject.toml` has a `[tool.belaypin]` table. `python -m belaypin` works the
same way. Every command exits with 0 on success and 1 on a problem, printing
one `belaypin <command>: <problem>` line per problem to standard error.

belaypin never commits, tags or pushes. Only `pull` and `vendor pull` (HTTPS
downloads) and `audit` (read-only `gh api` GET requests) access the network.

## Configuration

Example `pyproject.toml` of a fictitious project:

```toml
[tool.belaypin]
product = "`widgetlib` package"
author = "Max Mustermann"
copyright = "2026 Max Mustermann"
license = "MIT"

[tool.belaypin.trace]
related = "[Requirements overview](index.md), [Design](../design.md)"
stakeholders = "index.md"

[[tool.belaypin.trace.documents]]
file = "functional.md"
title = "Functional"
prefixes = ["FR-CFG", "FR-TRC", "FR-VER", "FR-CLI"]

[[tool.belaypin.trace.documents]]
file = "non-functional.md"
title = "Non-functional"
prefixes = ["NFR-*"]

[tool.belaypin.version]
changelog = "CHANGELOG.md"

[[tool.belaypin.version.sources]]
type = "pyproject"
```

Unknown keys are errors.

### `[tool.belaypin]`

| Key | Required | Meaning |
| --- | --- | --- |
| `product` | yes | Product name shown in the matrix header (Markdown allowed). |
| `author` | yes | Author shown in the matrix header. |
| `copyright` | yes | `SPDX-FileCopyrightText` of generated files. |
| `license` | yes | `SPDX-License-Identifier` of generated files. |
| `trace` | no | Enables `belaypin trace`. |
| `version` | no | Enables `belaypin version`. |
| `audit` | no | Enables `belaypin audit`. |
| `vendor` | no | Array of vendored release assets for `belaypin vendor`. |

### `[tool.belaypin.trace]`

| Key | Default | Meaning |
| --- | --- | --- |
| `dir` | `docs/requirements` | Directory of the requirement documents and the matrix. |
| `matrix` | `traceability.md` | Generated matrix file in `dir`. |
| `related` | `[Requirements overview](index.md)` | *Related* cell of the matrix header. |
| `note` | standard text | Text of the note admonition in the matrix. |
| `stakeholder-prefix` | `STK` | Prefix of stakeholder needs cited in `Source` columns. |
| `stakeholders` | none | Document in `dir` defining the stakeholder needs; enables need checks and coverage. |
| `order` | document order | ID prefixes (without `*`) giving the order of requirements in the matrix. |
| `documents` | required | Requirement documents in presentation order. |
| `export` | none | Requirements manifest to write for consuming projects. |
| `imports` | none | Projects whose requirements manifests are cited (installed package or snapshot). |

Each `documents` entry has `file`, `title` and `prefixes`. A prefix such as
`FR-CFG` matches `FR-CFG-001`; `*` matches one segment, so `NFR-*` matches
`NFR-PERF-001`. Each prefix belongs to one document.

With `order = ["FR-SYS", "NFR"]`, requirements starting with `FR-SYS-` come
first and every `NFR-` requirement follows, each group sorted by ID, whatever
document defines them.

### Stakeholder needs

The `stakeholders` document defines needs in tables whose first header cells
are `ID` and `Need`; further columns are allowed, `Owner` is not. Every
cited need must exist and every need must be refined by an own or imported
requirement; the matrix lists each need with its statement. Without
`stakeholders` and without imported needs, cited needs are listed but not
checked. Every requirement document and the stakeholder document may mention
only defined IDs.

### Sharing requirements between repositories

A library writes a requirements manifest; a system that installs the library
cites it:

```toml
# Library
[tool.belaypin.trace.export]
file = "src/widgetlib/requirements.json"
package = "widgetlib"
owner = "Library"

# System
[[tool.belaypin.trace.imports]]
package = "widgetlib"
title = "Library"
prefixes = ["FR-WID", "NFR-*"]
owner = "Library"
```

| Key | Default | Meaning |
| --- | --- | --- |
| `export.file` | required | Manifest path relative to the repository root; ship it in the package. |
| `export.package` | required | Package or distribution name recorded in the manifest, for example `ha-widget`. |
| `export.owner` | required | Owner recorded for every requirement. |
| `export.needs` | `false` | Also export the stakeholder needs; requires `stakeholders`. |
| `imports.package` | required | Must equal the manifest's `package`; a Python import name unless `snapshot` is set. |
| `imports.title` | required | Title of the section and summary row, for example `Library`. |
| `imports.prefixes` | none | ID prefixes of the imported requirements; without them only needs are imported. |
| `imports.owner` | with `prefixes` | Owner every imported requirement must have. |
| `imports.needs` | `false` | Import the stakeholder needs of the manifest. |
| `imports.manifest` | `requirements.json` | Manifest file inside the installed package. |
| `imports.snapshot` | none | Read the manifest from a committed snapshot instead of an installed package. |

The manifest is JSON with `schema` 1, `package`, optionally `needs` (each with
`id` and `need`) and `requirements`, each with `id`, `document`,
`requirement`, `status`, `sources` and `owner`. An ID may be defined either
locally or by one import, never twice. Imported needs may be cited like local
ones; the coverage lists every local need and each cited imported need with
its source. An import with `needs = true` and no `prefixes` imports needs only.

A project that does not install the other project, for example an npm card of
a Python integration, imports a snapshot of its published manifest:

```toml
[[tool.belaypin.trace.imports]]
package = "widgetlib"
title = "Library"
needs = true
snapshot = { file = "docs/requirements/widgetlib.json", repository = "acme/widgetlib", ref = "v1.4.0", path = "src/widgetlib/requirements.json" }
```

`belaypin pull` downloads
`https://raw.githubusercontent.com/<repository>/<ref>/<path>`, validates it and
writes `file` with the source and the SHA-256 of the manifest. Commit the
snapshot; `trace` reads it offline and fails when it is missing, modified or
recorded for another `repository`, `ref` or `path`. To move to a new release,
change `ref` and run `belaypin pull` again. `file` and `path` are relative
paths without `.` or `..`; `snapshot` and `manifest` exclude each other.

### Requirement documents

A table whose first header cell is `ID` and which has a `Status` column
defines requirements; an optional `Source` column cites stakeholder needs. A
`Requirement | Design element | Verification` table traces requirements of
the same document; the first cell accepts lists (`A-001, A-003`) and ranges
(`A-001..003`). Every requirement must be traced. The
[requirements of belaypin](requirements/functional.md) are a complete
example.

### `[tool.belaypin.version]`

| Key | Default | Meaning |
| --- | --- | --- |
| `name` | `project.name`, else `product` | Name printed by `version show`. |
| `changelog` | `CHANGELOG.md` | Keep a Changelog file that starts with `## [Unreleased]`. |
| `sources` | required | Version files; the first is authoritative. |
| `pins` | none | Dependency pins checked against installed packages. |

| Source `type` | Keys | Reads |
| --- | --- | --- |
| `pyproject` | `file` (default `pyproject.toml`) | `[project].version`; also checks the editable or virtual `uv.lock` entry. |
| `package-json` | `file` (default `package.json`) | `version`; also checks `package-lock.json`. |
| `json` | `file`, `key` (dotted, default `version`) | The value at `key`, for example `manifest.json`. |
| `regex` | `file`, `pattern` (one group) | The single match of `pattern`. |

Each `pins` entry has `package`, `file` and `pattern` with exactly one group
around the pinned version:

```toml
[[tool.belaypin.version.pins]]
package = "widgetlib"
file = "manifest.json"
pattern = '"widgetlib==([^"]*)"'
```

### `[[tool.belaypin.vendor]]`

A repository that ships a file built by another repository, for example a
Home Assistant integration that serves the build of its Lovelace card, pins
that file to a GitHub release instead of copying it by hand:

```toml
[[tool.belaypin.vendor]]
name = "example-card"
repository = "max-mustermann/example-card"
asset = "example-card.js"
file = "custom_components/example/www/example-card.js"
lock = "card.lock.json"

[[tool.belaypin.vendor.versions]]
file = "custom_components/example/const.py"
pattern = 'CARD_VERSION: Final = "([^"]*)"'
```

| Key | Default | Meaning |
| --- | --- | --- |
| `name` | required | Unique lowercase name (`a-z`, digits, `-`) used on the command line. |
| `repository` | required | GitHub repository `OWNER/NAME` that publishes the release. |
| `asset` | required | File name of the release asset. |
| `file` | required | Relative path the asset is written to. |
| `lock` | required | Relative path of the JSON lock file. |
| `versions` | none | Tables of a relative `file` and a `pattern` with exactly one group; the group records the vendored version. |

`belaypin vendor pull NAME VERSION` (`VERSION` is `MAJOR.MINOR.PATCH`, an
optional `v` is ignored) reads release `vVERSION` through the GitHub REST API.
The release must contain the asset with a `sha256:` digest, which GitHub
publishes for every uploaded asset, and the standard download URL. The
download must match the digest. Only then does belaypin write the file, the
lock file and every version pattern; on any error it writes nothing. The lock
file records what was pinned:

```json
{
  "version": "1.2.0",
  "url": "https://github.com/max-mustermann/example-card/releases/download/v1.2.0/example-card.js",
  "sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
}
```

`belaypin vendor check` and `belaypin version check` verify offline that
each vendored file still has the locked SHA-256, that the lock URL belongs to
the configured asset of the locked version and that every version pattern
matches once and records the locked version. CI therefore fails on a
hand-edited or partially updated vendored file. To update, run `vendor pull`
with the new version and review the diff; nothing is committed. Expose it
through a repository-specific Make target listed in `extra-make-targets`, for
example `sync-card`.

### `[tool.belaypin.audit]`

```toml
[tool.belaypin.audit]
repository = "OWNER/NAME"
reviewer = "OWNER"
release-environment = "release"
extra-make-targets = ["dev-bundle"]
```

| Key | Default | Meaning |
| --- | --- | --- |
| `repository` | required | GitHub repository `OWNER/NAME`; belaypin does not read it from git. |
| `reviewer` | required | GitHub login that must approve releases. |
| `release-environment` | `release` | Environment that gates publishing. |
| `extra-make-targets` | none | Repository-specific public Make targets; they may not reuse a template target name. |

`belaypin audit` first checks the `Makefile` offline, then reads the settings
through the authenticated GitHub CLI (`gh auth login`), and reports each
deviation:

| Area | Expected |
| --- | --- |
| `Makefile` | Every template target, in the template order; each public target (with a `##` help text or `.PHONY`) has both; no other public targets than `extra-make-targets`, which may sit anywhere; `check` runs the template gates in the template order, plus only extra targets. File rules are recipes, not targets. |
| Repository | Wiki disabled; merged head branches deleted automatically (readable with admin access). |
| `protect_main` | Active on the default branch; deletion, non-fast-forward, pull request and required status checks (at least one) rules. |
| `protect_dev` | Active on `refs/heads/dev`; deletion rule. |
| Tag ruleset | Active on `refs/tags/v*`; deletion, non-fast-forward and update rules. |
| All rulesets | No bypass actors in the three rulesets above; no automatic Copilot code review rule. |
| Release environment | Requires review by `reviewer`; no administrator bypass; deploys only from the tag rule `v*`. |
| Dependabot | Every update in `.github/dependabot.yml` targets `dev`. |

Automatic Copilot code review in the account settings is not readable through
the API; `audit` prints it as a manual check. The audit is local only and not
part of `make check` or CI, because the default CI token cannot read rulesets
and environments.

## Make integration

Make recipes need tab indentation:

<!-- markdownlint-disable MD010 -->

```make
traceability:
	uv run belaypin trace
traceability-check:
	uv run belaypin trace --check
version-check:
	uv run belaypin version check
audit:
	uv run belaypin audit
```

<!-- markdownlint-enable MD010 -->
