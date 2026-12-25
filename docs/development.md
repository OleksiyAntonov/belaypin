<!--
SPDX-FileCopyrightText: 2026 Oleksiy Antonov
SPDX-License-Identifier: MIT
-->

# Development workflow

Develop on the persistent `dev` branch and merge reviewed, checked changes
into the protected default branch, `main`, through a pull request. Merging a
pull request does not publish the package or documentation; publication is a
separate release process, started manually from a release tag, described in
[Versioning and releases](versioning.md).

## Branch workflow

Keep `main` as the default branch. The active `protect_main` ruleset requires
pull requests and passing checks, blocks force-pushes and deletion, and has no
bypass actors. Keep `dev` as a long-lived branch and protect it from deletion
with a separate active ruleset, `protect_dev`, targeting only
`refs/heads/dev`, with no bypass actors. Automatically delete temporary PR
head branches after merge; the deletion rule preserves `dev`. Keep the
GitHub wiki disabled; documentation lives in `docs/` and GitHub Pages.
Dependabot version-update PRs target `dev`; promote them to `main` through
the normal `dev` → `main` pull request after review and validation.

Start work from the latest `dev`:

```bash
git switch dev
git pull --ff-only origin dev
```

Commit and push changes to `origin/dev`, then open a pull request with base
`main` and compare `dev`.

## Pull-request requirements

The `main` ruleset requires these GitHub Actions checks:

- `lint`
- `test`
- `build`
- `Build documentation`

The `build` job runs after `lint` and `test`. The PR branch must be up to date
with `main` before it can merge. The ruleset requires zero approving reviews
and resolved review threads, and does not require Code Owner approval, so
solo development is supported. Code scanning results (CodeQL for Actions and
Python) and Code Quality are also enforced; the
configured thresholds are high-or-higher security alerts and errors,
respectively. Copilot code review is not automatic; request it manually on a
PR when needed.

Merge the PR with **Create a merge commit**, keeping the `dev` tip as an
ancestor of `main`. After the PR is merged, update the persistent branch:

```bash
git switch dev
git fetch origin
git merge --ff-only origin/main
git push
```

## Checks versus publication

The CI workflow runs lint, markdownlint, spelling, types, REUSE, the tests on
Linux, macOS and Windows and the package build for pull requests and pushes to
`main` and `dev`. It also runs `belaypin trace --check` and
`belaypin version check` on this repository: belaypin is checked by its own
process. The Docs workflow builds the documentation but does not deploy it.

Only the manually started **Release** workflow from a valid `vX.Y.Z` tag on
`main` publishes. It builds the sdist, wheel and documentation from the tagged
commit, publishes the packages to PyPI, attaches the same files to a GitHub
release, then deploys that build of the documentation to GitHub Pages. Follow the
[release procedure](versioning.md).

## Local checks

```bash
make setup       # uv sync
make check       # every gate of CI, including the self-applied belaypin checks
make docs-serve  # documentation preview at http://127.0.0.1:8000
```

`make spell` and `make markdownlint` need Node.js (they run through `npx`).
