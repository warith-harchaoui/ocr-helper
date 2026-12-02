"""
OCR Helper — FastAPI HTTP surface.

Exposes :func:`ocr_helper.read_document` and :func:`ocr_helper.plan` as HTTP
endpoints so `ocr-helper` can be dropped behind any reverse proxy and consumed
by other services. Kept intentionally minimal:

- ``POST /read`` takes the document as a multipart upload with the same
  options as the library, and returns its result as JSON (Markdown, engine
  used, engines tried, pages).
- ``GET /plan`` says which engines this machine would use, without reading
  anything.
- OCR is blocking and can take minutes, so ``/read`` runs it off the event
  loop.

Install the extra to get the runtime dependencies::

    pip install 'ocr-helper[api]'

Then run the app with any ASGI server::

    uvicorn ocr_helper.api:app --host 127.0.0.1 --port 8000

A single-page GUI (the "Reading Desk") is served at ``GET /gui`` (and
``GET /`` redirects there): drop a document, see which engine reads it, read
the Markdown beside its rendering, download it.

Usage Example
-------------
>>> # Start the server:
>>> #   uvicorn ocr_helper.api:app --reload
>>> # Read a scan (JSON):
>>> #   curl -F 'file=@scan.pdf' -F 'lang=fr' http://localhost:8000/read
>>> # What would this machine use?
>>> #   curl http://localhost:8000/plan
>>> # Full OpenAPI docs at http://localhost:8000/docs

Author
------
Warith Harchaoui, Ph.D. — https://linkedin.com/in/warith-harchaoui/
"""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as _pkg_version
from typing import Any

try:
    from fastapi import FastAPI, File, Form, Request, UploadFile
    from fastapi.concurrency import run_in_threadpool
    from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The FastAPI HTTP surface requires the [api] extra. "
        "Install with: pip install 'ocr-helper[api]'"
    ) from exc

from . import plan, read_document

# ---------------------------------------------------------------------------
# App factory + shared plumbing
# ---------------------------------------------------------------------------


def _resolve_version() -> str:
    """Return the installed ``ocr-helper`` version, or a dev fallback.

    Reading the version from installed package metadata keeps the FastAPI
    ``version`` field in lock-step with ``pyproject.toml``.

    Returns
    -------
    str
        The distribution version (e.g. ``"0.1.0"``), or ``"0+unknown"`` when
        the package is not installed (a source checkout without an editable
        install).
    """
    try:
        return _pkg_version("ocr-helper")
    except PackageNotFoundError:  # pragma: no cover — source-only checkout
        return "0+unknown"


app = FastAPI(
    title="OCR Helper API",
    description=(
        "HTTP surface for ocr-helper: read a PDF or a picture into Markdown with the best "
        "OCR this machine has, and show which engines a scan would go through."
    ),
    version=_resolve_version(),
    docs_url="/docs",
    redoc_url="/redoc",
)


@app.exception_handler(ValueError)
async def _value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
    """Map a library ``ValueError`` (not a PDF / PNG / JPEG, bad ``local``) to 400.

    An unsupported upload is an ordinary client mistake, indistinguishable
    from a server bug if left to fall through to FastAPI's default 500.
    """
    return JSONResponse(status_code=400, content={"detail": str(exc)})


# ---------------------------------------------------------------------------
# Meta
# ---------------------------------------------------------------------------


@app.get("/health", tags=["meta"], operation_id="health")
def health() -> dict:
    """Simple liveness probe — no dependency check, just proves the app is up."""
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    """Redirect the bare root to the GUI so opening the server just works."""
    return RedirectResponse(url="/gui")


@app.get("/gui", response_class=HTMLResponse, tags=["meta"])
def gui(lang: str = "") -> HTMLResponse:
    """Serve the self-contained single-page 'Reading Desk' GUI.

    The page (defined in :mod:`ocr_helper.gui`) is a build-step-free HTML +
    Tailwind-CDN + vanilla-JS client that calls the very same ``/plan`` and
    ``/read`` endpoints defined below. It adds no server-side logic.

    Parameters
    ----------
    lang : str, optional
        Wanted page language, e.g. ``fr`` or ``en``. An unknown or absent
        value falls back to the default rather than failing.

    Returns
    -------
    HTMLResponse
        The complete HTML document (status 200, ``text/html``).
    """
    # Import here so the template and its catalogue are only read when the
    # route is actually hit, and importing the API module stays cheap.
    from .gui import render_gui

    return HTMLResponse(content=render_gui(lang))


# ---------------------------------------------------------------------------
# Reads
# ---------------------------------------------------------------------------


@app.get("/plan", tags=["reads"], operation_id="plan")
def plan_route(local: str = "auto", cloud: bool = False) -> dict[str, Any]:
    """The accelerator found and the engines a scan would go through, in order."""
    return plan(local=local, cloud=cloud)


@app.post("/read", tags=["reads"], operation_id="read_document")
async def read_route(
    file: UploadFile = File(...),
    lang: str = Form("en", description="Two-letter language, for the classic OCR."),
    max_pages: int | None = Form(None, description="Read only the first N pages."),
    local: str = Form("auto", description="auto, off, nemotron-parse or paddleocr-vl."),
    cloud: bool = Form(False, description="Allow Mistral OCR: the document leaves the server."),
    local_max_pages: int | None = Form(None, description="Skip the local reader above N pages."),
) -> dict[str, Any]:
    """Read an uploaded PDF, PNG or JPEG into Markdown, with the engine used and the engines tried."""
    # Documents are small next to audio or video: read in memory, never on disk.
    data = await file.read()
    # OCR is blocking and can take minutes: off the event loop.
    return await run_in_threadpool(
        read_document,
        data,
        lang=lang,
        max_pages=max_pages,
        local=local,
        cloud=cloud,
        local_max_pages=local_max_pages,
        name=file.filename or "document",
    )
