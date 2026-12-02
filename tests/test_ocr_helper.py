"""
End-to-end integration tests for ocr-helper: this machine's own chain.

Where :mod:`tests.test_local` pins the vendor to a plain CPU, these let
``os_helper.gpu_vendor()`` decide, as a user's call would, and check that the
local reader the hardware suits actually reads a scan. On an Apple Silicon
Mac that is PaddleOCR-VL (needs the ``[paddleocr-vl]`` extra; about 75 s per
page on the CPU, weights downloaded on first use); on an NVIDIA machine,
Nemotron Parse (needs its vLLM server at ``NEMOTRON_PARSE_URL``). Each test
skips, saying why, when its reader is not there.

Usage Example
-------------
>>> # Run the full end-to-end suite:
>>> #   pytest -m integration tests/test_ocr_helper.py

Author
------
Warith Harchaoui, Ph.D. — https://linkedin.com/in/warith-harchaoui/
"""

from __future__ import annotations

import os

import httpx
import os_helper as osh
import pytest

from ocr_helper import paddleocr_vl_available, plan, read_document

from .test_local import SENTENCE, page_picture

pytestmark = pytest.mark.integration

VENDOR = osh.gpu_vendor()


def test_the_plan_follows_this_machine():
    expected = {"nvidia": "nemotron-parse", "apple": "paddleocr-vl"}.get(VENDOR)
    assert plan()["local"] == expected


@pytest.mark.skipif(VENDOR != "apple", reason="PaddleOCR-VL is the Apple Silicon reader")
@pytest.mark.skipif(not paddleocr_vl_available(), reason="needs the [paddleocr-vl] extra")
@pytest.mark.timeout(900)
def test_paddleocr_vl_reads_a_scan_on_a_mac():
    res = read_document(page_picture([SENTENCE]), name="page.png")
    assert res["method"] == "paddleocr-vl", res["tried"]
    assert "lazy dog" in res["markdown"].lower()


def _nemotron_up() -> bool:
    url = os.environ.get("NEMOTRON_PARSE_URL", "http://127.0.0.1:8000/v1")
    try:
        return httpx.get(url.rstrip("/") + "/models", timeout=3).status_code == 200
    except httpx.HTTPError:
        return False


@pytest.mark.skipif(VENDOR != "nvidia", reason="Nemotron Parse is the NVIDIA reader")
def test_nemotron_parse_reads_a_scan_on_nvidia():
    if not _nemotron_up():
        pytest.skip("no Nemotron Parse server at NEMOTRON_PARSE_URL")
    res = read_document(page_picture([SENTENCE]), name="page.png")
    assert res["method"] == "nemotron-parse", res["tried"]
    assert "lazy dog" in res["markdown"].lower()
