"""
Smoke tests for the FastAPI HTTP surface.

Exercises every route on fake engines (``/health``, ``/plan``, ``/read``,
``/gui`` and the root redirect), plus OpenAPI schema introspection to catch
endpoint-name drift — the MCP tool names are the operation ids. No model is
loaded.

Usage Example
-------------
>>> #   pytest tests/test_api.py

Author
------
Warith Harchaoui, Ph.D. — https://linkedin.com/in/warith-harchaoui/
"""

from __future__ import annotations

import pytest

# FastAPI is in the ``[api]`` optional extra — skip cleanly otherwise.
fastapi = pytest.importorskip("fastapi")
httpx = pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from ocr_helper.main import blank_pdf  # noqa: E402


@pytest.fixture(scope="module")
def client():
    """Yield a TestClient bound to the ocr-helper FastAPI app."""
    from ocr_helper.api import app

    with TestClient(app) as c:
        yield c


def test_health_returns_ok(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


def test_openapi_lists_expected_endpoints(client):
    schema = client.get("/openapi.json").json()
    ops = {
        op["operationId"]
        for path in schema["paths"].values()
        for op in path.values()
        if "operationId" in op
    }
    assert {"health", "plan", "read_document"} <= ops


def test_plan_answers_and_refuses_a_bad_engine(client):
    assert client.get("/plan", params={"local": "off"}).json()["chain"] == ["kreuzberg-paddle"]
    assert client.get("/plan", params={"local": "tesseract"}).status_code == 400


def test_read_reads_an_upload(client, fake_chain):
    r = client.post(
        "/read",
        files={"file": ("scan.pdf", blank_pdf(1), "application/pdf")},
        data={"local": "off"},
    )
    assert r.status_code == 200
    res = r.json()
    assert res["method"] == "kreuzberg-paddle" and res["name"] == "scan.pdf"


def test_read_refuses_a_non_document_with_400(client):
    r = client.post("/read", files={"file": ("notes.txt", b"hello", "text/plain")})
    assert r.status_code == 400 and "not a PDF" in r.json()["detail"]


def test_gui_returns_200_html(client):
    r = client.get("/gui")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    assert 'fetch("/read"' in r.text and 'fetch("/plan")' in r.text


def test_root_redirects_to_gui(client):
    r = client.get("/", follow_redirects=False)
    assert r.status_code in (302, 307) and r.headers["location"] == "/gui"
