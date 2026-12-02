"""
Shared pytest configuration for the ocr-helper suite.

Two things live here, and only these two:

- ``fake_chain``: every OCR engine answers ``# scanned``, so the CLI, HTTP and
  MCP surfaces are exercised end to end without loading a model. It used to be
  copied into each surface's test file; one definition keeps them agreeing on
  what "the chain ran" looks like.
- A guard for a core install. ``--doctest-modules`` imports every module under
  ``ocr_helper/``, and the HTTP and MCP surfaces refuse to import without their
  extra, so ``pip install ocr-helper pytest && pytest`` stopped on two
  collection errors. Those two modules are now left out of collection when
  their dependencies are missing, and the run says so.

The guard goes through ``pytest_configure`` rather than ``collect_ignore``:
``collect_ignore`` only applies below the conftest that sets it, and
``ocr_helper/`` is a sibling of ``tests/``, not a child.

Usage Example
-------------
>>> #   pip install -e . pytest && pytest     # core install: api.py, mcp.py skipped
>>> #   pip install -e ".[dev]" && pytest     # every surface collected

Author
------
Warith Harchaoui, Ph.D. — https://linkedin.com/in/warith-harchaoui/
"""

from __future__ import annotations

import importlib.util

import pytest

from ocr_helper import main as library

# Each optional surface, and the packages its import needs.
_OPTIONAL = {
    "ocr_helper/api.py": ("fastapi",),
    "ocr_helper/mcp.py": ("fastapi", "fastapi_mcp"),
}

_ENGINES = ("nemotron-parse", "paddleocr-vl", "mistral-ocr", "kreuzberg-paddle")


def _missing(deps: tuple[str, ...]) -> list[str]:
    """Return the packages in ``deps`` that cannot be imported."""
    return [d for d in deps if importlib.util.find_spec(d) is None]


def pytest_configure(config: pytest.Config) -> None:
    """Leave out the optional surfaces whose extra is not installed."""
    skipped = []
    for rel, deps in _OPTIONAL.items():
        missing = _missing(deps)
        if missing:
            config.option.ignore = [*(config.option.ignore or []), str(config.rootpath / rel)]
            skipped.append(f"{rel} (needs {', '.join(missing)})")
    config._ocr_helper_skipped = skipped


def pytest_report_header(config: pytest.Config) -> list[str]:
    """Say which surfaces were left out, so a green run is not mistaken for a full one."""
    skipped = getattr(config, "_ocr_helper_skipped", [])
    return [f"ocr-helper: not collected without its extra: {s}" for s in skipped]


@pytest.fixture
def fake_chain(monkeypatch):
    """Every OCR engine answers ``# scanned``; no model is loaded."""
    monkeypatch.setattr(
        library,
        "_default_engines",
        lambda key: {n: (lambda d, lang: "# scanned") for n in _ENGINES},
    )
