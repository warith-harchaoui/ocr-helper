# ocr-helper developer commands.
#
# Every gate this project has, one word each, so a contributor runs on their
# machine exactly what CI and the pre-push hook will run. `make` alone is the
# fast gate (lint + unit tests and doctests + skill triggers); `make gate` is
# the full sweep the pre-push hook runs, integration tests included.
#
# The commands are the gates' own, not paraphrases: when CI or the hook
# changes, change the target beside it. `make help` lists the targets.
#
# PYTHON picks the interpreter (`make test PYTHON=python3.12`). RUFF_VERSION is
# the one pinned in .github/workflows/ci.yml: an unpinned ruff once changed
# its formatting default and broke the format check by surprise.

PYTHON       ?= python
RUFF_VERSION := 0.15.21
PORT         ?= 8000
FLOOR_PYTHON ?= python3.10

.DEFAULT_GOAL := all
.PHONY: help install hooks fmt lint test integration triggers i18n floor gate \
        build serve mcp clean all

help: ## List the targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | \
	  awk 'BEGIN {FS = ":.*## "} {printf "  make %-12s %s\n", $$1, $$2}'

install: ## Editable install with the dev extra, the pinned ruff, and the hook
	$(PYTHON) -m pip install -e ".[dev]" "ruff==$(RUFF_VERSION)"
	@$(MAKE) --no-print-directory hooks

hooks: ## Point git at .githooks (pre-push gate), once per clone
	git config core.hooksPath .githooks

fmt: ## Autofix lints, then format
	ruff check --fix .
	ruff format .

lint: ## CI job "ruff": lint and format check, no changes
	ruff check .
	ruff format --check .

test: ## CI job "pytest": unit tests and doctests, no model, no network
	$(PYTHON) -m pytest -q

integration: ## Integration tests only: real engines, weights download on first use
	$(PYTHON) -m pytest -q -m integration

triggers: ## Every trigger bucket of the skill is covered
	$(PYTHON) scripts/check_triggers.py

i18n: ## Recompile the gettext catalogues after editing a .po
	$(PYTHON) -c "import os_helper as osh; osh.compile_catalogs('ocr_helper/locales')"

floor: ## CI job "floor": the package installs and imports on Python 3.10
	@command -v $(FLOOR_PYTHON) >/dev/null || { \
	  echo "$(FLOOR_PYTHON) not found: uv python install 3.10, then FLOOR_PYTHON=\$$(uv python find 3.10)"; exit 1; }
	rm -rf .floor && $(FLOOR_PYTHON) -m venv .floor
	.floor/bin/pip install -q .
	.floor/bin/python -c "import ocr_helper; print('floor ok:', ocr_helper.__name__)"
	rm -rf .floor

gate: lint ## The pre-push sweep: lint, then every test, integration included
	$(PYTHON) -m pytest -q -m "" --timeout=600

build: ## Build the sdist and wheel, and check the wheel carries the catalogues
	rm -rf dist build
	$(PYTHON) -m build
	$(PYTHON) -c "import glob, zipfile; \
	  names = zipfile.ZipFile(glob.glob('dist/*.whl')[0]).namelist(); \
	  mo = [n for n in names if n.endswith('.mo')]; \
	  assert mo, 'no .mo in the wheel'; print('wheel ok:', *mo)"

serve: ## The HTTP API and the Reading Desk at /gui (PORT=8000 by default)
	$(PYTHON) -m uvicorn ocr_helper.api:app --host 127.0.0.1 --port $(PORT) --reload

mcp: ## The MCP server (HTTP API + /mcp) on 127.0.0.1:8017
	$(PYTHON) -m ocr_helper.mcp

clean: ## Remove build outputs and caches
	rm -rf build dist .floor *.egg-info .pytest_cache .ruff_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +

all: lint test triggers ## Default: the fast gate (the catalogue is checked by test_gui_i18n)
