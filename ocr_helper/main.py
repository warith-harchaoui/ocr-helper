"""
OCR Helper — implementation module.

Read a PDF or a picture (PNG, JPEG) into Markdown, with the best engine this
machine has. The whole chain is one call, :func:`read_document`:

1. **Text layer** (Kreuzberg, no OCR). A PDF that carries its text is read
   exactly, locally, in about a second; nothing else runs.
2. **A scan** (fewer than ``scanned_chars_per_page`` characters per page, or a
   picture) goes down the plan of :func:`plan`: the local vision-language
   reader the hardware suits (Nemotron Parse on an NVIDIA GPU, PaddleOCR-VL on
   Apple Silicon), then Mistral OCR if ``cloud=True``, then Kreuzberg's
   classic PaddleOCR, which runs anywhere and closes the chain.

Each engine either returns text or steps aside (``None`` or empty), and the
result says which one read the document and which ones were tried.

Why these engines
-----------------
Document OCR is a surprisingly active field: new open models land every few
months and the leaderboards (OmniDocBench, olmOCR-Bench) reorder each time.
This module is where the suite keeps the best of what is open and runnable
locally; when a better reader ships, it replaces an engine here and every
caller gets it without changing a line. ``LANDSCAPE.md`` records the current
choice and the measurements behind it.

Sections
--------
- Documents: what a document is, its pages, pictures of them.
- Routing: which engine reads a scan on THIS machine.
- Kreuzberg: the text layer, and the classic-OCR last resort.
- Nemotron Parse: the NVIDIA reader, served by vLLM.
- PaddleOCR-VL: the Apple Silicon reader, in process or with MLX-VLM.
- Mistral OCR: the cloud reader, only on request.
- The chain: :func:`read_document`.

Dependencies
------------
- kreuzberg (brings pypdfium2, used to count, cut and render pages)
- httpx (Nemotron Parse's vLLM server and Mistral OCR are plain HTTP)
- Pillow
- os-helper (``gpu_vendor()`` decides the local reader)

Optional (``paddleocr-vl`` extra)
---------------------------------
- paddleocr[doc-parser], paddlepaddle — only required by
  :func:`read_paddleocr_vl`, imported lazily.

Usage Example
-------------
>>> res = read_document(blank_pdf(2), local="off", engines={"kreuzberg-paddle": lambda d, lang: "text"})
>>> res["method"], res["pages"], [t["engine"] for t in res["tried"]]
('kreuzberg-paddle', 2, ['text-layer', 'kreuzberg-paddle'])

Author
------
Warith Harchaoui, Ph.D. — https://linkedin.com/in/warith-harchaoui/
"""

from __future__ import annotations

import base64
import io
import logging
import os
import re
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Documents
#
# An engine never sees a file name. It sees a ``doc`` dict, built once by
# load_document, so the type sniffing, the page count and the page cap are
# decided in one place and every engine reads the same answer:
# ``{"data": bytes, "mime": str, "name": str, "pages": int}``. PDFs go through
# pypdfium2 (it ships with Kreuzberg, so it costs nothing extra); a picture is
# one page by definition.
# ---------------------------------------------------------------------------

#: Magic numbers of the formats this helper accepts. Sniffed from the bytes, not
#: the extension: an upload called ``scan.pdf`` that is really a JPEG is common.
_MAGIC = (
    (b"%PDF-", "application/pdf"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"\xff\xd8\xff", "image/jpeg"),
)
SUPPORTED_MIMES = tuple(m for _, m in _MAGIC)


def sniff_mime(data: bytes) -> str | None:
    """Return the MIME type of ``data`` from its first bytes, or ``None`` when unsupported.

    Parameters
    ----------
    data : bytes
        The document's bytes.

    Returns
    -------
    str or None
        ``"application/pdf"``, ``"image/png"``, ``"image/jpeg"``, or ``None``.

    Examples
    --------
    >>> sniff_mime(b"%PDF-1.7 ...")
    'application/pdf'
    >>> sniff_mime(b"hello") is None
    True
    """
    for magic, mime in _MAGIC:
        if data.startswith(magic):
            return mime
    return None


def pdf_page_count(data: bytes) -> int:
    """Count the pages of a PDF.

    Parameters
    ----------
    data : bytes
        A PDF.

    Returns
    -------
    int
        The page count.

    Raises
    ------
    ValueError
        When pypdfium2 cannot open the PDF (damaged, encrypted, not a PDF).

    Examples
    --------
    >>> pdf_page_count(blank_pdf(3))
    3
    """
    import pypdfium2 as pdfium

    try:
        return len(pdfium.PdfDocument(data))
    except pdfium.PdfiumError as exc:
        raise ValueError(f"unreadable PDF: {exc}") from exc


def load_document(source: str | Path | bytes, name: str | None = None) -> dict[str, Any]:
    """Read a file (or bytes) into the ``doc`` dict every engine takes.

    Parameters
    ----------
    source : str, Path or bytes
        A path to a PDF / PNG / JPEG, or its bytes.
    name : str, optional
        A display name for logs and results; defaults to the file name.

    Returns
    -------
    dict
        ``{"data", "mime", "name", "pages"}``.

    Raises
    ------
    ValueError
        When the format is not supported or the PDF cannot be opened.

    Examples
    --------
    >>> doc = load_document(blank_pdf(2), name="two.pdf")
    >>> doc["mime"], doc["pages"], doc["name"]
    ('application/pdf', 2, 'two.pdf')
    """
    if isinstance(source, bytes):
        data, default_name = source, "document"
    else:
        path = Path(source)
        data, default_name = path.read_bytes(), path.name
    mime = sniff_mime(data)
    if mime is None:
        raise ValueError(f"{name or default_name}: not a PDF, PNG or JPEG")
    pages = pdf_page_count(data) if mime == "application/pdf" else 1
    return {"data": data, "mime": mime, "name": name or default_name, "pages": pages}


def first_pages(doc: dict[str, Any], n: int) -> dict[str, Any]:
    """Return ``doc`` cut to its first ``n`` pages (the same dict when it is already short enough).

    Parameters
    ----------
    doc : dict
        A document from :func:`load_document`.
    n : int
        Maximum page count to keep.

    Returns
    -------
    dict
        A document with at most ``n`` pages.

    Examples
    --------
    >>> first_pages(load_document(blank_pdf(5)), 2)["pages"]
    2
    """
    if doc["pages"] <= n or doc["mime"] != "application/pdf":
        return doc
    import pypdfium2 as pdfium

    src = pdfium.PdfDocument(doc["data"])
    out = pdfium.PdfDocument.new()
    out.import_pages(src, list(range(n)))
    buf = io.BytesIO()
    out.save(buf)
    return {**doc, "data": buf.getvalue(), "pages": n}


def page_pngs(doc: dict[str, Any], max_w: int = 1664, max_h: int = 2048) -> list[bytes]:
    """Render every page to PNG, scaled to fit ``max_w`` × ``max_h``.

    The default box is the input size Nemotron Parse's model card recommends;
    an image source is resized into the same box rather than re-rendered.

    Parameters
    ----------
    doc : dict
        A document from :func:`load_document`.
    max_w, max_h : int
        The bounding box, in pixels.

    Returns
    -------
    list of bytes
        One PNG per page.

    Examples
    --------
    >>> pngs = page_pngs(load_document(blank_pdf(2)))
    >>> len(pngs), pngs[0][:4]
    (2, b'\\x89PNG')
    """
    from PIL import Image

    out = []
    if doc["mime"] == "application/pdf":
        import pypdfium2 as pdfium

        for page in pdfium.PdfDocument(doc["data"]):
            w, h = page.get_size()
            img = page.render(scale=min(max_w / w, max_h / h)).to_pil()
            out.append(_png(img))
    else:
        img = Image.open(io.BytesIO(doc["data"]))
        img.thumbnail((max_w, max_h))
        out.append(_png(img.convert("RGB")))
    return out


def _png(img: Any) -> bytes:
    """Encode a PIL image as PNG bytes.

    Parameters
    ----------
    img : PIL.Image.Image
        The picture.

    Returns
    -------
    bytes
        The PNG.

    Examples
    --------
    >>> from PIL import Image
    >>> _png(Image.new("RGB", (2, 2)))[:4]
    b'\\x89PNG'
    """
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def blank_pdf(pages: int = 1) -> bytes:
    """Build an empty A4 PDF of ``pages`` pages: a fixture for tests and examples.

    Parameters
    ----------
    pages : int
        How many blank pages.

    Returns
    -------
    bytes
        The PDF.

    Examples
    --------
    >>> blank_pdf(1)[:5]
    b'%PDF-'
    """
    import pypdfium2 as pdfium

    doc = pdfium.PdfDocument.new()
    for _ in range(pages):
        doc.new_page(595, 842)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Routing
#
# The local reader follows the accelerator, as ``os_helper.gpu_vendor()``
# reports it:
#
#   NVIDIA GPU     -> nemotron-parse  vLLM serves it on CUDA; the model card
#                                     lists Ampere to Blackwell
#   Apple Silicon  -> paddleocr-vl    documented on M1 to M4 (PaddlePaddle CPU,
#                                     or MLX-VLM for the VLM stage)
#   anything else  -> none            neither model has a CPU route worth the wait
#
# Behind the local reader, in order: Mistral OCR (only with cloud=True), then
# Kreuzberg with its classic PaddleOCR backend, which closes the chain. A PDF
# that carries its own text never reaches this chain at all.
# ---------------------------------------------------------------------------

LOCAL_ENGINES = ("nemotron-parse", "paddleocr-vl")
ENGINES = ("text-layer", *LOCAL_ENGINES, "mistral-ocr", "kreuzberg-paddle")
_BY_VENDOR = {"nvidia": "nemotron-parse", "apple": "paddleocr-vl"}


def machine_engine(vendor: str | None = None) -> str | None:
    """The local reader that suits this machine's accelerator.

    Parameters
    ----------
    vendor : str, optional
        An ``os_helper.gpu_vendor()`` answer (``"nvidia"``, ``"apple"``, ``"amd"``,
        ``"intel"``, ``"cpu"``); probed when omitted.

    Returns
    -------
    str or None
        ``"nemotron-parse"``, ``"paddleocr-vl"``, or ``None``.

    Examples
    --------
    >>> machine_engine("nvidia"), machine_engine("apple"), machine_engine("cpu")
    ('nemotron-parse', 'paddleocr-vl', None)
    """
    if vendor is None:
        import os_helper as osh

        vendor = osh.gpu_vendor()
    return _BY_VENDOR.get(vendor)


def default_local_max_pages(engine: str | None) -> int:
    """How many pages a local reader takes before the chain skips it, by engine.

    PaddleOCR-VL in process was measured at about 75 s per page on an Apple
    Silicon CPU (2026-12-01), so six pages is already eight minutes; with an
    MLX-VLM server (``PADDLEOCR_VL_SERVER_URL``) the VLM stage leaves the CPU.
    Nemotron Parse runs on a datacentre GPU and takes the whole document.

    Parameters
    ----------
    engine : str or None
        A local engine name.

    Returns
    -------
    int
        The page cap.

    Examples
    --------
    >>> default_local_max_pages("nemotron-parse")
    60
    """
    if engine == "paddleocr-vl":
        return 20 if os.environ.get("PADDLEOCR_VL_SERVER_URL") else 6
    return 60


def plan(local: str = "auto", cloud: bool = False, vendor: str | None = None) -> dict[str, Any]:
    """The reading plan for a scan on this machine.

    Parameters
    ----------
    local : str
        ``"auto"`` (follow the accelerator), ``"off"``, or an engine name to force.
    cloud : bool
        Whether Mistral OCR may be called (the document then leaves the machine).
    vendor : str, optional
        The accelerator vendor; probed when omitted.

    Returns
    -------
    dict
        ``{"vendor", "local", "chain", "local_max_pages"}``: ``chain`` lists the
        engines tried for a scan, in order.

    Raises
    ------
    ValueError
        When ``local`` is not ``auto``, ``off`` or a local engine name.

    Examples
    --------
    >>> plan(vendor="apple", cloud=True)["chain"]
    ['paddleocr-vl', 'mistral-ocr', 'kreuzberg-paddle']
    >>> plan(local="off", vendor="nvidia")["chain"]
    ['kreuzberg-paddle']
    """
    if local not in ("auto", "off", *LOCAL_ENGINES):
        raise ValueError(f"local must be 'auto', 'off' or one of {LOCAL_ENGINES}, not {local!r}")
    if local == "auto":
        if vendor is None:
            import os_helper as osh

            vendor = osh.gpu_vendor()
        engine = machine_engine(vendor)
    else:
        engine = None if local == "off" else local
    chain = [e for e in (engine, "mistral-ocr" if cloud else None, "kreuzberg-paddle") if e]
    return {
        "vendor": vendor,
        "local": engine,
        "chain": chain,
        "local_max_pages": default_local_max_pages(engine),
    }


# ---------------------------------------------------------------------------
# Kreuzberg
#
# Kreuzberg plays two parts in the chain, at both ends:
#
# - first, with OCR off: most PDFs carry their own text, and reading it is
#   local, exact and about a second for a few pages. Nothing else runs then;
# - last, with its PaddleOCR backend (PP-OCR through ONNX Runtime, on the CPU):
#   it works on any machine, without a GPU, a model server or a key, so the
#   chain always ends with an answer.
#
# Kreuzberg 4.9 can also send pages to a vision-language model through
# ``OcrConfig(vlm_config=LlmConfig(...))``. That path is a generic
# OpenAI-compatible chat call, and it fits neither local model this helper
# routes to: Nemotron Parse needs ``skip_special_tokens: false`` and a decoder
# for its box tokens, PaddleOCR-VL needs its own layout stage. Hence the
# dedicated sections below.
# ---------------------------------------------------------------------------


def _kreuzberg(doc: dict[str, Any], config: Any) -> Any:
    """Run Kreuzberg on a document's bytes with ``config``.

    Parameters
    ----------
    doc : dict
        A document from :func:`load_document`.
    config : kreuzberg.ExtractionConfig
        What to extract and how.

    Returns
    -------
    kreuzberg.ExtractionResult
        Kreuzberg's result (``content``, ``metadata``).

    Examples
    --------
    >>> import kreuzberg as k
    >>> cfg = k.ExtractionConfig(disable_ocr=True)
    >>> _kreuzberg(load_document(blank_pdf(1)), cfg).content.strip()
    ''
    """
    import kreuzberg as k

    return k.extract_bytes_sync(doc["data"], doc["mime"], config)


def text_layer(doc: dict[str, Any]) -> tuple[str, int]:
    """Read the text a PDF already carries, as Markdown, with no OCR at all.

    Parameters
    ----------
    doc : dict
        A document from :func:`load_document`.

    Returns
    -------
    tuple of (str, int)
        The Markdown and the page count. An image has no text layer: ``("", 1)``.

    Examples
    --------
    >>> text, pages = text_layer(load_document(blank_pdf(2)))
    >>> text.strip(), pages
    ('', 2)
    """
    if doc["mime"] != "application/pdf":
        return "", doc["pages"]
    import kreuzberg as k

    # use_cache off: the caller decides about caching (wallet-helper, for one),
    # and a cache keyed on bytes would keep a user's document on disk unasked.
    cfg = k.ExtractionConfig(disable_ocr=True, output_format="markdown", use_cache=False)
    return _kreuzberg(doc, cfg).content or "", doc["pages"]


def classic_ocr(doc: dict[str, Any], lang: str = "en") -> str:
    """OCR every page with Kreuzberg's PaddleOCR backend (CPU, ONNX Runtime).

    Parameters
    ----------
    doc : dict
        A document from :func:`load_document`.
    lang : str
        Two-letter language of the document (``"fr"``, ``"en"``, ...).

    Returns
    -------
    str
        The Markdown Kreuzberg produced.

    Examples
    --------
    >>> isinstance(classic_ocr(load_document(blank_pdf(1))), str)  # doctest: +SKIP
    True
    """
    import kreuzberg as k

    cfg = k.ExtractionConfig(
        ocr=k.OcrConfig(backend="paddleocr", language=lang),
        force_ocr=True,
        output_format="markdown",
        use_cache=False,
    )
    return _kreuzberg(doc, cfg).content or ""


# ---------------------------------------------------------------------------
# Nemotron Parse (NVIDIA), served by vLLM
#
# The model is not loaded in this process. Its model card supports Linux on
# Ampere, Hopper, Blackwell and Turing GPUs through vLLM, and the one-off cost
# of loading it belongs to a long-running server, not to every document:
#
#   vllm serve nvidia/NVIDIA-Nemotron-Parse-2.0 --dtype bfloat16 \
#       --max-num-seqs 8 --limit-mm-per-prompt '{"image": 1}' \
#       --trust-remote-code --port 8000
#
# This section sends it one page picture at a time over its OpenAI-compatible
# API (NEMOTRON_PARSE_URL, default http://127.0.0.1:8000/v1). A newer
# nvidia/Nemotron-3.5-Parse exists; NEMOTRON_PARSE_MODEL names whichever model
# the server runs, as long as it keeps the same prompt and output format.
#
# The raw answer interleaves box and class tokens with the text:
# ``<x_0.1><y_0.2>text<x_0.9><y_0.3><class_Text>``. nemotron_to_markdown keeps
# the text in reading order and drops running headers and footers. Tables come
# back in LaTeX, as the model writes them.
# ---------------------------------------------------------------------------

NEMOTRON_DEFAULT_URL = "http://127.0.0.1:8000/v1"
NEMOTRON_DEFAULT_MODEL = "nvidia/NVIDIA-Nemotron-Parse-2.0"
#: The model card's default task: boxes, classes, Markdown, no text read inside pictures.
NEMOTRON_PROMPT = "</s><s><predict_bbox><predict_classes><output_markdown><predict_no_text_in_pic>"
#: One block of raw output, as in the model's own ``postprocessing.extract_classes_bboxes``.
_NEMOTRON_BLOCK = re.compile(
    r"<x_\d+(?:\.\d+)?><y_\d+(?:\.\d+)?>(.*?)<x_\d+(?:\.\d+)?><y_\d+(?:\.\d+)?><class_([^>]+)>",
    re.DOTALL,
)
#: Repeated on every page, so noise in a document that is read as one text.
_NEMOTRON_SKIP = frozenset({"Page-header", "Page-footer"})


def nemotron_to_markdown(raw: str) -> str:
    """Turn one page of raw Nemotron Parse output into Markdown.

    Parameters
    ----------
    raw : str
        The model's answer, decoded with ``skip_special_tokens=False``.

    Returns
    -------
    str
        The blocks' text joined by blank lines, headers and footers dropped.
        Output with no recognisable block is returned with its tags stripped.

    Examples
    --------
    >>> nemotron_to_markdown(
    ...     "<x_0.1><y_0.1># Title<x_0.9><y_0.2><class_Title>"
    ...     "<x_0.1><y_0.3>Body.<x_0.9><y_0.4><class_Text>"
    ... )
    '# Title\\n\\nBody.'
    >>> nemotron_to_markdown("<x_0.1><y_0.0>Report<x_0.9><y_0.1><class_Page-header>")
    ''
    >>> nemotron_to_markdown("plain <b>text</b>")
    'plain text'
    """
    blocks = _NEMOTRON_BLOCK.findall(raw)
    if not blocks:
        return re.sub(r"<[^>\s]+>", "", raw).strip()
    # The two markers the model's postprocessing removes: a table continued on
    # the next page, and an unknown glyph.
    texts = (
        t.replace("<tbc>", "").replace("\\<|unk|\\>", "").strip()
        for t, c in blocks
        if c not in _NEMOTRON_SKIP
    )
    return "\n\n".join(t for t in texts if t)


def _nemotron_request(png: bytes, model: str) -> dict[str, Any]:
    """Build the chat-completions body for one page, as the model card writes it.

    Parameters
    ----------
    png : bytes
        The page picture.
    model : str
        The served model name.

    Returns
    -------
    dict
        The JSON body.

    Examples
    --------
    >>> body = _nemotron_request(b"x", "m")
    >>> body["skip_special_tokens"], body["messages"][0]["content"][0]["text"] == NEMOTRON_PROMPT
    (False, True)
    """
    image = "data:image/png;base64," + base64.b64encode(png).decode()
    return {
        "model": model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": NEMOTRON_PROMPT},
                    {"type": "image_url", "image_url": {"url": image}},
                ],
            }
        ],
        "max_tokens": 8192,
        "temperature": 0.0,
        # Greedy, slightly penalised against loops; and the special tokens kept,
        # since the boxes and classes ARE special tokens.
        "repetition_penalty": 1.1,
        "top_k": 1,
        "skip_special_tokens": False,
    }


def read_nemotron_parse(
    doc: dict[str, Any], url: str | None = None, model: str | None = None, transport: Any = None
) -> str | None:
    """Read every page of ``doc`` with a Nemotron Parse server.

    Parameters
    ----------
    doc : dict
        A document from :func:`load_document`.
    url : str, optional
        The server's OpenAI-compatible base URL; ``NEMOTRON_PARSE_URL`` or
        ``http://127.0.0.1:8000/v1`` by default.
    model : str, optional
        The served model name; ``NEMOTRON_PARSE_MODEL`` or
        ``nvidia/NVIDIA-Nemotron-Parse-2.0`` by default.
    transport : httpx.BaseTransport, optional
        For tests: a mock transport in place of the network.

    Returns
    -------
    str or None
        The Markdown, pages joined by blank lines; ``None`` when the server is
        absent or answers badly, so the caller moves to the next engine.

    Examples
    --------
    >>> doc = load_document(blank_pdf(1))
    >>> read_nemotron_parse(doc, url="http://127.0.0.1:9/v1") is None  # nothing listens on 9
    True
    """
    import httpx

    url = url or os.environ.get("NEMOTRON_PARSE_URL", NEMOTRON_DEFAULT_URL)
    model = model or os.environ.get("NEMOTRON_PARSE_MODEL", NEMOTRON_DEFAULT_MODEL)
    pages = []
    try:
        # One client, one connection, reused for every page. The connect
        # timeout is short on purpose: an absent server should cost seconds.
        timeout = httpx.Timeout(120, connect=3)
        with httpx.Client(base_url=url, timeout=timeout, transport=transport) as client:
            for png in page_pngs(doc):
                r = client.post("/chat/completions", json=_nemotron_request(png, model))
                r.raise_for_status()
                content = r.json()["choices"][0]["message"]["content"] or ""
                pages.append(nemotron_to_markdown(content))
    except (httpx.HTTPError, ValueError, KeyError, IndexError) as exc:
        logger.warning("Nemotron Parse did not answer at %s (%s: %s)", url, type(exc).__name__, exc)
        return None
    return "\n\n".join(pages)


# ---------------------------------------------------------------------------
# PaddleOCR-VL (PaddlePaddle), the Apple Silicon reader
#
# PaddleOCR documents Apple Silicon (M1 to M4) for two routes, and this
# section takes both:
#
# - in process (default): the whole pipeline, layout detection then the
#   vision-language model, on the CPU through PaddlePaddle. Needs the
#   [paddleocr-vl] extra. Measured on 2026-12-01 on a shared Apple Silicon Mac:
#   about 75 s per page, model load included, so it suits a few scanned
#   pages, not a long report;
# - MLX-VLM server (PADDLEOCR_VL_SERVER_URL): layout stays in PaddlePaddle,
#   the VLM stage runs on the GPU through mlx_vlm.server. Not measured here.
#
# Weights are downloaded on first use (a few hundred MB), then cached by
# PaddleOCR.
# ---------------------------------------------------------------------------

PADDLEOCR_VL_SERVER_MODEL = "PaddlePaddle/PaddleOCR-VL-1.6"
_SUFFIX = {"application/pdf": ".pdf", "image/png": ".png", "image/jpeg": ".jpg"}


def paddleocr_vl_available() -> bool:
    """Whether the PaddleOCR-VL pipeline can be imported here.

    Returns
    -------
    bool
        ``True`` when ``paddleocr`` (with its document-parser extra) is installed.

    Examples
    --------
    >>> isinstance(paddleocr_vl_available(), bool)
    True
    """
    import importlib.util

    return importlib.util.find_spec("paddleocr") is not None


def _paddleocr_vl_kwargs(server_url: str | None) -> dict[str, Any]:
    """Constructor arguments for ``PaddleOCRVL``: none in process, the MLX-VLM backend with a server.

    Parameters
    ----------
    server_url : str or None
        An ``mlx_vlm.server`` URL, or ``None`` for the in-process pipeline.

    Returns
    -------
    dict
        Keyword arguments for ``paddleocr.PaddleOCRVL``.

    Examples
    --------
    >>> _paddleocr_vl_kwargs(None)
    {}
    >>> _paddleocr_vl_kwargs("http://localhost:8111/")["vl_rec_backend"]
    'mlx-vlm-server'
    """
    if not server_url:
        return {}
    return {
        "vl_rec_backend": "mlx-vlm-server",
        "vl_rec_server_url": server_url,
        "vl_rec_api_model_name": os.environ.get("PADDLEOCR_VL_MODEL", PADDLEOCR_VL_SERVER_MODEL),
    }


def read_paddleocr_vl(doc: dict[str, Any], server_url: str | None = None) -> str | None:
    """Read ``doc`` with PaddleOCR-VL and return its Markdown.

    Parameters
    ----------
    doc : dict
        A document from :func:`load_document`.
    server_url : str, optional
        An ``mlx_vlm.server`` URL for the VLM stage; ``PADDLEOCR_VL_SERVER_URL``
        by default, the in-process pipeline when neither is set.

    Returns
    -------
    str or None
        The Markdown (tables merged across pages, titles re-levelled), or
        ``None`` when the pipeline is missing or fails, so the caller moves on.

    Examples
    --------
    >>> read_paddleocr_vl(load_document(blank_pdf(1)))  # doctest: +SKIP
    ''
    """
    server_url = server_url or os.environ.get("PADDLEOCR_VL_SERVER_URL") or None
    try:
        import os_helper as osh
        from paddleocr import PaddleOCRVL

        # PaddleOCR reads paths, not bytes: the document goes through a private
        # temporary file that is gone when the block ends.
        with osh.temporary_folder(prefix="ocr-helper-") as tmp:
            src = Path(tmp) / ("doc" + _SUFFIX[doc["mime"]])
            src.write_bytes(doc["data"])
            pipeline = PaddleOCRVL(**_paddleocr_vl_kwargs(server_url))
            pages = pipeline.restructure_pages(
                list(pipeline.predict(str(src))), merge_tables=True, relevel_titles=True
            )
            return "\n\n".join(p.markdown["markdown_texts"] for p in pages)
    # A local model fails in many ways: missing extra, weights, memory, a page it refuses.
    except Exception as exc:
        logger.warning("PaddleOCR-VL failed (%s: %s)", type(exc).__name__, exc)
        return None


# ---------------------------------------------------------------------------
# Mistral OCR, the cloud reader, only on request
#
# This helper is local-first: a document leaves the machine only when the
# caller passes cloud=True (CLI --cloud) AND a key is available. A
# MISTRAL_API_KEY that merely sits in the environment for another tool is not
# consent to send documents away.
#
# One request per document (Mistral reads every page of it), no retry: on any
# network or HTTP failure the chain moves on to the next engine.
# ---------------------------------------------------------------------------

MISTRAL_OCR_URL = "https://api.mistral.ai/v1/ocr"
MISTRAL_OCR_DEFAULT_MODEL = "mistral-ocr-latest"


def mistral_ocr_url() -> str:
    """Where the OCR request goes: ``MISTRAL_OCR_URL``, else ``MISTRAL_API_URL`` + ``/v1/ocr``, else the default.

    A caller that must keep documents in a region (Mistral's EU endpoint,
    ``https://api.eu.mistral.ai``) sets one of the two variables; ``MISTRAL_API_URL``
    is the base other Mistral clients already read, with or without ``/v1``.

    Returns
    -------
    str
        The full URL of the OCR endpoint.

    Examples
    --------
    >>> import os
    >>> os.environ.pop("MISTRAL_OCR_URL", None) is None or True
    True
    >>> os.environ["MISTRAL_API_URL"] = "https://api.eu.mistral.ai/v1/"
    >>> mistral_ocr_url()
    'https://api.eu.mistral.ai/v1/ocr'
    >>> del os.environ["MISTRAL_API_URL"]
    """
    explicit = os.environ.get("MISTRAL_OCR_URL", "").strip()
    if explicit:
        return explicit
    base = os.environ.get("MISTRAL_API_URL", "").strip().rstrip("/")
    if base:
        return (base if base.endswith("/v1") else base + "/v1") + "/ocr"
    return MISTRAL_OCR_URL


def _mistral_document(doc: dict[str, Any]) -> dict[str, str]:
    """The ``document`` field of the request: a PDF as ``document_url``, a picture as ``image_url``.

    Parameters
    ----------
    doc : dict
        A document from :func:`load_document`.

    Returns
    -------
    dict
        The request's ``document`` object, the bytes inlined as a data URL.

    Examples
    --------
    >>> _mistral_document({"data": b"x", "mime": "image/png"})["type"]
    'image_url'
    """
    url = f"data:{doc['mime']};base64," + base64.b64encode(doc["data"]).decode()
    if doc["mime"] == "application/pdf":
        return {"type": "document_url", "document_url": url}
    return {"type": "image_url", "image_url": url}


def read_mistral_ocr(
    doc: dict[str, Any], api_key: str | None = None, model: str | None = None, transport: Any = None
) -> str | None:
    """Read ``doc`` with Mistral OCR.

    Parameters
    ----------
    doc : dict
        A document from :func:`load_document`.
    api_key : str, optional
        The key; ``MISTRAL_API_KEY`` by default. Empty means no call.
    model : str, optional
        ``MISTRAL_OCR_MODEL`` or ``mistral-ocr-latest`` by default.
    transport : httpx.BaseTransport, optional
        For tests: a mock transport in place of the network.

    Returns
    -------
    str or None
        The Markdown, pages joined by blank lines; ``None`` without a key or on failure.

    Examples
    --------
    >>> read_mistral_ocr({"data": b"%PDF-", "mime": "application/pdf"}, api_key="") is None
    True
    """
    key = os.environ.get("MISTRAL_API_KEY", "") if api_key is None else api_key
    if not key:
        return None
    import httpx

    body = {
        "model": model or os.environ.get("MISTRAL_OCR_MODEL", MISTRAL_OCR_DEFAULT_MODEL),
        "document": _mistral_document(doc),
    }
    try:
        with httpx.Client(timeout=240, transport=transport) as client:
            r = client.post(
                mistral_ocr_url(), headers={"Authorization": f"Bearer {key}"}, json=body
            )
            r.raise_for_status()
            return "\n\n".join(p.get("markdown", "") for p in r.json().get("pages", []))
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        logger.warning("Mistral OCR did not answer (%s)", type(exc).__name__)
        return None


# ---------------------------------------------------------------------------
# The chain
# ---------------------------------------------------------------------------

#: Below this many characters per page, a PDF's text layer is taken for a scan.
SCANNED_CHARS_PER_PAGE = 80

#: An engine as the chain calls it: ``f(doc, lang) -> text or None``.
Engine = Callable[[dict[str, Any], str], "str | None"]


def _default_engines(mistral_api_key: str | None) -> dict[str, Engine]:
    """The OCR engines, keyed by name, each as ``f(doc, lang) -> text or None``.

    Parameters
    ----------
    mistral_api_key : str or None
        Passed to Mistral OCR; ``None`` lets it read ``MISTRAL_API_KEY``.

    Returns
    -------
    dict
        Engine name to callable.

    Examples
    --------
    >>> sorted(_default_engines(None))
    ['kreuzberg-paddle', 'mistral-ocr', 'nemotron-parse', 'paddleocr-vl']
    """
    return {
        "nemotron-parse": lambda doc, lang: read_nemotron_parse(doc),
        "paddleocr-vl": lambda doc, lang: read_paddleocr_vl(doc),
        "mistral-ocr": lambda doc, lang: read_mistral_ocr(doc, api_key=mistral_api_key),
        "kreuzberg-paddle": lambda doc, lang: classic_ocr(doc, lang=lang),
    }


def read_document(
    source: str | Path | bytes,
    lang: str = "en",
    max_pages: int | None = None,
    local: str = "auto",
    cloud: bool = False,
    mistral_api_key: str | None = None,
    local_max_pages: int | None = None,
    scanned_chars_per_page: int = SCANNED_CHARS_PER_PAGE,
    name: str | None = None,
    vendor: str | None = None,
    engines: dict[str, Engine] | None = None,
) -> dict[str, Any]:
    """Read a PDF, PNG or JPEG into Markdown.

    Parameters
    ----------
    source : str, Path or bytes
        The document, as a path or its bytes.
    lang : str
        Two-letter language, for the classic OCR (``"fr"``, ``"en"``, ...).
    max_pages : int, optional
        Read only the first ``max_pages`` pages; the result says it was truncated.
    local : str
        ``"auto"`` (the machine's reader), ``"off"``, ``"nemotron-parse"`` or ``"paddleocr-vl"``.
    cloud : bool
        Allow Mistral OCR. Off by default: the document then stays on this machine.
    mistral_api_key : str, optional
        The Mistral key; ``MISTRAL_API_KEY`` when omitted (and ``cloud`` is on).
    local_max_pages : int, optional
        Skip the local reader above this many pages; per engine by default
        (:func:`default_local_max_pages`).
    scanned_chars_per_page : int
        Below this text density, a PDF is treated as a scan.
    name : str, optional
        Display name of a document given as bytes.
    vendor : str, optional
        Accelerator vendor, instead of probing (``"nvidia"``, ``"apple"``, ``"cpu"``...).
    engines : dict, optional
        Replace engines by name (tests, or a custom reader). Same signature as the defaults.

    Returns
    -------
    dict
        ``{"markdown", "pages", "read", "method", "truncated", "tried", "plan", "name"}``.
        ``method`` is the engine that produced ``markdown``; ``tried`` lists
        ``{"engine", "ok", "seconds"}`` for each engine called, in order.

    Raises
    ------
    ValueError
        When the document is not a PDF / PNG / JPEG, or the PDF is unreadable.

    Examples
    --------
    >>> fake = {"kreuzberg-paddle": lambda d, lang: "x"}
    >>> res = read_document(blank_pdf(3), max_pages=1, local="off", engines=fake)
    >>> res["read"], res["truncated"]
    (1, True)
    """
    doc = load_document(source, name=name)
    part = first_pages(doc, max_pages) if max_pages else doc
    the_plan = plan(local=local, cloud=cloud, vendor=vendor)
    readers = {**_default_engines(mistral_api_key), **(engines or {})}
    tried: list[dict[str, Any]] = []

    def attempt(engine: str, fn: Callable[[], str | None]) -> str | None:
        """Run one engine, record it in ``tried``, return its text (``None`` when it stepped aside)."""
        t0 = time.monotonic()
        try:
            text = fn()
        # One engine's crash must not stop the chain.
        except Exception as exc:
            logger.warning("%s failed on %s (%s: %s)", engine, doc["name"], type(exc).__name__, exc)
            text = None
        ok = bool(text and text.strip())
        tried.append({"engine": engine, "ok": ok, "seconds": round(time.monotonic() - t0, 2)})
        return text if ok else None

    text = None
    method = None
    if part["mime"] == "application/pdf":
        layer = attempt("text-layer", lambda: text_layer(part)[0])
        if layer and len(layer.strip()) >= scanned_chars_per_page * part["pages"]:
            text, method = layer, "text-layer"
        elif layer:
            # Some text, but too little for the pages: a scan with stray characters.
            tried[-1]["ok"] = False
    if text is None:
        cap = local_max_pages if local_max_pages is not None else the_plan["local_max_pages"]
        for engine in the_plan["chain"]:
            if engine == the_plan["local"] and part["pages"] > cap:
                logger.info("%s skipped: %d pages > %d", engine, part["pages"], cap)
                continue
            text = attempt(engine, lambda e=engine: readers[e](part, lang))
            if text is not None:
                method = engine
                break
    return {
        "markdown": (text or "").strip() + "\n",
        "pages": doc["pages"],
        "read": part["pages"],
        "method": method,
        "truncated": part["pages"] < doc["pages"],
        "tried": tried,
        "plan": the_plan,
        "name": doc["name"],
    }
