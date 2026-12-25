# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
.DEFAULT_GOAL := help
UV ?= uv
PY ?= 3.14
# Same rule engine (markdownlint 0.42.2) as the VS Code markdownlint extension.
MARKDOWNLINT ?= npx --yes markdownlint-cli2@0.24.2
CSPELL ?= npx --yes cspell@10.7.0

.PHONY: help setup ci-deps lint markdownlint spell format typecheck reuse test build traceability traceability-check audit docs docs-serve check clean \
	version-show version-check version-bump version-major version-minor version-patch

help: ## Show available targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "%-20s %s\n", $$1, $$2}'

setup: ## Install the locked Python development dependencies
	$(UV) sync --python $(PY)

ci-deps: ## CI: install the locked dependencies without changing uv.lock
	$(UV) sync --locked --python $(PY)

lint: ## Run ruff lint and format checks
	$(UV) run ruff check .
	$(UV) run ruff format --check .

markdownlint: ## Lint all Markdown files (needs Node.js)
	$(MARKDOWNLINT)

spell: ## Check spelling in every tracked text file (needs Node.js)
	$(CSPELL) --no-progress --dot --gitignore "**"

format: ## Apply ruff fixes and formatting
	$(UV) run ruff check --fix .
	$(UV) run ruff format .

typecheck: ## Run strict mypy
	$(UV) run mypy

reuse: ## Check SPDX license headers (REUSE)
	$(UV) run reuse lint

test: ## Run the tests with coverage
	$(UV) run pytest --cov --cov-report=term --cov-report=xml

build: ## Build the sdist and wheel into dist/ and run the wheel in an isolated environment
	rm -rf dist
	$(UV) build
	$(UV) run --no-project python scripts/check_sdist.py dist/belaypin-*.tar.gz
	$(UV) run --isolated --no-project --with dist/belaypin-*.whl belaypin --version

traceability: ## Regenerate docs/requirements/traceability.md with belaypin itself
	$(UV) run belaypin trace

traceability-check: ## Fail if the traceability matrix is stale or inconsistent
	$(UV) run belaypin trace --check

audit: ## Check the GitHub repository settings (read-only, needs gh)
	$(UV) run belaypin audit

version-show: ## Show the package version
	$(UV) run belaypin version show

version-check: ## Fail on an invalid version, a stale uv.lock or a stale changelog
	$(UV) run belaypin version check

version-bump: ## Bump the version: PART=major|minor|patch
	@test -n "$(PART)" || { echo "usage: make version-bump PART=major|minor|patch"; exit 2; }
	$(UV) run belaypin version bump $(PART)

version-major: ## Bump the MAJOR version (breaking change)
	@$(MAKE) --no-print-directory version-bump PART=major

version-minor: ## Bump the MINOR version (new feature)
	@$(MAKE) --no-print-directory version-bump PART=minor

version-patch: ## Bump the PATCH version (bug fix)
	@$(MAKE) --no-print-directory version-bump PART=patch

docs: ## Build the documentation site (warnings are errors)
	$(UV) run sphinx-build -W --keep-going -b html docs docs/_build/html

docs-serve: ## Serve the documentation with live reload on http://127.0.0.1:8000
	$(UV) run sphinx-autobuild docs docs/_build/html

check: lint markdownlint spell typecheck reuse test traceability-check version-check build docs ## Run every local quality gate

clean: ## Remove build and cache artifacts
	rm -rf build dist .mypy_cache .ruff_cache .pytest_cache .coverage coverage.xml htmlcov docs/_build
