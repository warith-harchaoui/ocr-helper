"""
Pure-Python unit tests for ocr-helper.

These tests exercise the routing (which engine reads a scan on which
machine), the document plumbing, the two HTTP engines against their
documented protocols (on mock transports) and the whole chain on fake
engines — without loading a model or touching the network, so they run in
every default CI job. Tests that run a real engine live in
:mod:`tests.test_local` and :mod:`tests.test_ocr_helper` under the
``integration`` marker.

Usage Example
-------------
>>> # Run only the unit tests (default):
>>> #   pytest tests/test_unit.py

Author
------
Warith Harchaoui, Ph.D. — https://linkedin.com/in/warith-harchaoui/
"""

from __future__ import annotations

import io
import json

import httpx
import pytest
from PIL import Image

from ocr_helper import main
from ocr_helper.main import (
    NEMOTRON_DEFAULT_MODEL,
    NEMOTRON_PROMPT,
    blank_pdf,
    default_local_max_pages,
    load_document,
    machine_engine,
    plan,
    read_document,
    read_mistral_ocr,
    read_nemotron_parse,
)

# ---------------------------------------------------------------------------
# Routing: the local reader follows the hardware
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("vendor", "engine"),
    [
        ("nvidia", "nemotron-parse"),
        ("apple", "paddleocr-vl"),
        ("amd", None),
        ("intel", None),
        ("cpu", None),
    ],
)
def test_the_accelerator_picks_the_local_reader(vendor, engine):
    assert machine_engine(vendor) == engine


def test_the_probe_is_os_helper(monkeypatch):
    import os_helper

    monkeypatch.setattr(os_helper, "gpu_vendor", lambda: "nvidia")
    assert plan()["local"] == "nemotron-parse"


def test_cloud_is_off_unless_asked():
    assert "mistral-ocr" not in plan(vendor="apple")["chain"]
    assert plan(vendor="apple", cloud=True)["chain"] == [
        "paddleocr-vl",
        "mistral-ocr",
        "kreuzberg-paddle",
    ]


def test_forcing_and_cutting_the_local_reader():
    assert plan(local="paddleocr-vl", vendor="nvidia")["local"] == "paddleocr-vl"
    assert plan(local="off", vendor="nvidia")["chain"] == ["kreuzberg-paddle"]
    with pytest.raises(ValueError):
        plan(local="tesseract")


def test_paddleocr_vl_takes_more_pages_with_an_mlx_server(monkeypatch):
    monkeypatch.delenv("PADDLEOCR_VL_SERVER_URL", raising=False)
    assert default_local_max_pages("paddleocr-vl") == 6
    monkeypatch.setenv("PADDLEOCR_VL_SERVER_URL", "http://localhost:8111/")
    assert default_local_max_pages("paddleocr-vl") == 20


# ---------------------------------------------------------------------------
# HTTP engines: their documented protocol, and stepping aside
# ---------------------------------------------------------------------------


def test_nemotron_parse_sends_each_page_as_a_picture():
    seen = []

    def server(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        seen.append((request.url.path, body))
        raw = (
            "<x_0.1><y_0.0>Header<x_0.9><y_0.1><class_Page-header>"
            f"<x_0.1><y_0.2>Page {len(seen)}<x_0.9><y_0.3><class_Text>"
        )
        return httpx.Response(200, json={"choices": [{"message": {"content": raw}}]})

    text = read_nemotron_parse(
        load_document(blank_pdf(2)),
        url="http://gpu.test/v1",
        transport=httpx.MockTransport(server),
    )
    assert text == "Page 1\n\nPage 2"
    path, body = seen[0]
    assert path == "/v1/chat/completions" and body["model"] == NEMOTRON_DEFAULT_MODEL
    prompt, image = body["messages"][0]["content"]
    assert prompt["text"] == NEMOTRON_PROMPT
    assert image["image_url"]["url"].startswith("data:image/png;base64,")
    assert body["skip_special_tokens"] is False


def test_nemotron_parse_without_a_server_steps_aside():
    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    doc = load_document(blank_pdf(1))
    assert read_nemotron_parse(doc, transport=httpx.MockTransport(down)) is None


def test_mistral_ocr_needs_a_key(monkeypatch):
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    assert read_mistral_ocr(load_document(blank_pdf(1))) is None


def test_mistral_ocr_sends_the_pdf_inline():
    seen = []

    def server(request: httpx.Request) -> httpx.Response:
        seen.append((request.headers["authorization"], json.loads(request.content)))
        return httpx.Response(200, json={"pages": [{"markdown": "a"}, {"markdown": "b"}]})

    text = read_mistral_ocr(
        load_document(blank_pdf(2)), api_key="k", transport=httpx.MockTransport(server)
    )
    assert text == "a\n\nb"
    auth, body = seen[0]
    assert auth == "Bearer k" and body["document"]["type"] == "document_url"
    assert body["document"]["document_url"].startswith("data:application/pdf;base64,")


def test_mistral_ocr_goes_where_the_caller_says(monkeypatch):
    """A caller bound to a region (Mistral's EU endpoint) moves the request by environment."""
    hosts = []

    def server(request: httpx.Request) -> httpx.Response:
        hosts.append(str(request.url))
        return httpx.Response(200, json={"pages": [{"markdown": "a"}]})

    doc = load_document(blank_pdf(1))
    monkeypatch.delenv("MISTRAL_OCR_URL", raising=False)
    monkeypatch.setenv("MISTRAL_API_URL", "https://api.eu.mistral.ai")
    read_mistral_ocr(doc, api_key="k", transport=httpx.MockTransport(server))
    monkeypatch.setenv("MISTRAL_OCR_URL", "https://ocr.example.test/v1/ocr")
    read_mistral_ocr(doc, api_key="k", transport=httpx.MockTransport(server))
    monkeypatch.delenv("MISTRAL_OCR_URL")
    monkeypatch.delenv("MISTRAL_API_URL")
    read_mistral_ocr(doc, api_key="k", transport=httpx.MockTransport(server))
    assert hosts == [
        "https://api.eu.mistral.ai/v1/ocr",
        "https://ocr.example.test/v1/ocr",
        "https://api.mistral.ai/v1/ocr",
    ]


# ---------------------------------------------------------------------------
# The chain, on fake engines
# ---------------------------------------------------------------------------


def _engines(**answers):
    calls = []

    def make(name):
        def fn(doc, lang):
            calls.append(name)
            answer = answers.get(name)
            if isinstance(answer, Exception):
                raise answer
            return answer

        return fn

    names = ("nemotron-parse", "paddleocr-vl", "mistral-ocr", "kreuzberg-paddle")
    return {n: make(n) for n in names}, calls


def test_a_pdf_with_its_text_is_read_by_the_text_layer_only(monkeypatch):
    monkeypatch.setattr(
        main, "text_layer", lambda doc: ("word " * 100 * doc["pages"], doc["pages"])
    )
    engines, calls = _engines()
    res = read_document(blank_pdf(2), vendor="apple", engines=engines)
    assert res["method"] == "text-layer" and calls == []


def test_a_scan_goes_to_the_local_reader_first():
    engines, calls = _engines(**{"paddleocr-vl": "# lu", "kreuzberg-paddle": "classic"})
    res = read_document(blank_pdf(1), vendor="apple", engines=engines)
    assert res["method"] == "paddleocr-vl" and calls == ["paddleocr-vl"]
    assert res["markdown"] == "# lu\n"


def test_a_failing_local_reader_gives_way_to_the_cloud_then_classic():
    engines, calls = _engines(
        **{
            "nemotron-parse": RuntimeError("no GPU memory"),
            "mistral-ocr": "",
            "kreuzberg-paddle": "classic",
        }
    )
    res = read_document(blank_pdf(1), vendor="nvidia", cloud=True, engines=engines)
    assert calls == ["nemotron-parse", "mistral-ocr", "kreuzberg-paddle"]
    assert res["method"] == "kreuzberg-paddle"
    assert [t["ok"] for t in res["tried"]] == [False, False, False, True]


def test_the_cloud_is_never_called_without_consent():
    engines, calls = _engines(**{"kreuzberg-paddle": "classic"})
    read_document(blank_pdf(1), vendor="cpu", engines=engines)
    assert "mistral-ocr" not in calls


def test_too_many_pages_skip_the_local_reader():
    engines, calls = _engines(**{"paddleocr-vl": "local", "kreuzberg-paddle": "classic"})
    res = read_document(blank_pdf(4), vendor="apple", local_max_pages=3, engines=engines)
    assert calls == ["kreuzberg-paddle"] and res["method"] == "kreuzberg-paddle"


def test_max_pages_truncates_and_says_so():
    engines, _ = _engines(**{"kreuzberg-paddle": "x"})
    res = read_document(blank_pdf(5), max_pages=2, vendor="cpu", engines=engines)
    assert (res["pages"], res["read"], res["truncated"]) == (5, 2, True)


def test_a_picture_skips_the_text_layer():
    buf = io.BytesIO()
    Image.new("RGB", (40, 20), "white").save(buf, "PNG")
    engines, _ = _engines(**{"paddleocr-vl": "photo"})
    res = read_document(buf.getvalue(), vendor="apple", engines=engines, name="photo.png")
    assert res["method"] == "paddleocr-vl" and res["tried"][0]["engine"] == "paddleocr-vl"


def test_an_unsupported_file_is_refused():
    with pytest.raises(ValueError, match="not a PDF, PNG or JPEG"):
        read_document(b"hello world")


def test_nothing_read_leaves_method_empty():
    engines, _ = _engines()
    res = read_document(blank_pdf(1), vendor="cpu", engines=engines)
    assert res["method"] is None and res["markdown"] == "\n"
