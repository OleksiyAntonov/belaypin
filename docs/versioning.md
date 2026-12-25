<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Versioning

This page defines how belaypin itself is versioned and released. It uses
its own `belaypin version` commands (self-application).

## Version location

The single version source is `version` in the `[project]` table of
`pyproject.toml`; the editable `belaypin` entry in `uv.lock` repeats it and
must match. The package reads it from its installed metadata and the
documentation from `pyproject.toml`. The changelog is `CHANGELOG.md`.

Versions use [Semantic Versioning](https://semver.org/) in the form
`MAJOR.MINOR.PATCH` without pre-release or development suffixes, starting at
`0.1.0`.

## Which part to bump

| Part | Meaning |
| --- | --- |
| MAJOR | Incompatible change of the CLI, the configuration or generated output |
| MINOR | New backwards-compatible command, option or source type |
| PATCH | Bug fix without interface change |

While the version is below `1.0.0`, breaking changes bump MINOR instead of
MAJOR.

## Changelog flow

The initial implementation leaves *Unreleased* empty. After that baseline,
add user-visible changes to the *Unreleased* section of `CHANGELOG.md`. A
bump turns those entries into a section `## [X.Y.Z] - YYYY-MM-DD` (local
date) and leaves an empty *Unreleased* section above it.

## Make targets

| Target | Effect |
| --- | --- |
| `make version-show` | Print the version |
| `make version-check` | Fail on an invalid version, a mismatching `uv.lock` or a changelog whose newest released section differs from the current version |
| `make version-major`, `-minor`, `-patch` | Bump the version and release the changelog |
| `make version-bump PART=major\|minor\|patch` | Parameterised form of the targets above |

`make version-check` is part of `make check` and CI. A bump refuses to run
when the repository is inconsistent or the *Unreleased* section is empty. It
only edits files: run `make traceability` and `make check`, review the diff,
then commit and tag yourself; the targets never commit, tag or push.

## Releases

### Tag the release

1. Confirm that every requirement in the
   [traceability matrix](requirements/traceability.md) is `Verified`. Add
   changelog entries, bump the version, then run:

   ```bash
   make traceability
   make check
   uv run belaypin trace --require-verified
   ```

   Merge the release candidate into `main` by pull request and wait for its
   required checks.
2. Update the local `main` and check that it equals `origin/main`:

   ```bash
   git switch main
   git pull --ff-only
   git status        # "up to date with 'origin/main'", nothing to commit
   make version-show # belaypin X.Y.Z
   ```

3. Create an annotated tag on that commit and push only the tag:

   ```bash
   git tag -a vX.Y.Z -m "belaypin X.Y.Z"
   git push origin vX.Y.Z
   ```

Never move or reuse a published tag; release a new version instead.

### Publish

Start *Actions → Release → Run workflow* with **Use workflow from** set to
*Tags → vX.Y.Z*. Before building, it stops unless

- the run uses a tag, not a branch;
- the tagged commit is contained in `main`;
- the tag equals `v` plus the `pyproject.toml` version;
- the tag is the highest `vX.Y.Z` tag of the repository.

It then refuses stale traceability output or any requirement not marked
`Verified` and runs `make check`. Publishing waits for maintainer approval
in the `release` environment (*Review deployments → Approve and deploy*).
After approval it publishes the checked sdist and wheel to
[PyPI](https://pypi.org/project/belaypin/) through Trusted Publishing,
attaches the same files to a GitHub release and deploys the documentation
(title `vX.Y.Z`) to [GitHub Pages](https://oleksiyantonov.github.io/belaypin/).
Repositories that use belaypin update their pinned version (see
[Installation](installation.md)); Dependabot proposes it.

A PyPI version can never be uploaded again, even after deletion. If PyPI
rejects the upload, nothing is published; fix the cause and re-run the failed
jobs. If PyPI succeeded but the GitHub release or Pages failed, fix the
configuration and **re-run failed jobs** on the same Actions run; never
release the same version again.

### Repository settings

1. **Tag protection.** An active tag ruleset for `v*` restricts updates and
   deletions and blocks force-pushes; creations stay allowed.
2. **PyPI Trusted Publishing.** On PyPI, a publisher for project
   `belaypin` names owner `OleksiyAntonov`, repository `belaypin`, workflow
   `release.yml` and environment `release` (item 4). No API token is stored.
3. **GitHub Pages.** *Settings → Pages → Source* is **GitHub Actions**. In
   *Settings → Environments → github-pages*, allow only the **Tag** rule
   `v*`.
4. **Release approval.** *Settings → Environments → release* has the
   maintainer as **Required reviewer**, allows only the **Tag** rule `v*` and
   has **Allow administrators to bypass configured protection rules** off.

For the protected-branch, persistent `dev` branch and pull-request workflow,
see the [development workflow](development.md).
