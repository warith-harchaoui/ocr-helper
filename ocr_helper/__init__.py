"""
OCR Helper — public API surface.

Re-exports the functions from :mod:`ocr_helper.main` so that downstream code
can simply write ``import ocr_helper as ocrh`` and read a PDF or a picture into
Markdown with the best OCR this machine has, without knowing about the module
layout: the text layer through Kreuzberg, then for a scan the local reader the
hardware suits (Nemotron Parse on an NVIDIA GPU, PaddleOCR-VL on Apple
Silicon), Mistral OCR only on request, and Kreuzberg's classic PaddleOCR on any
machine.

Usage Example
-------------
>>> import ocr_helper as ocrh
>>> ocrh.plan(vendor="nvidia")["local"]
'nemotron-parse'
>>> #   res = ocrh.read_document("scan.pdf", lang="fr")
>>> #   print(res["method"], res["markdown"][:80])

Author
------
Warith Harchaoui, Ph.D. — https://linkedin.com/in/warith-harchaoui/
"""

__author__ = "Warith Harchaoui, Ph.D."
__email__ = "warithmetics@deraison.ai"

# Specify the public API of this module using __all__
__all__ = [
    "ENGINES",
    "LOCAL_ENGINES",
    "SUPPORTED_MIMES",
    "read_document",
    "plan",
    "machine_engine",
    "default_local_max_pages",
    "load_document",
    "first_pages",
    "page_pngs",
    "blank_pdf",
    "text_layer",
    "classic_ocr",
    "read_nemotron_parse",
    "nemotron_to_markdown",
    "read_paddleocr_vl",
    "paddleocr_vl_available",
    "read_mistral_ocr",
]


from .main import (
    ENGINES,
    LOCAL_ENGINES,
    SUPPORTED_MIMES,
    blank_pdf,
    classic_ocr,
    default_local_max_pages,
    first_pages,
    load_document,
    machine_engine,
    nemotron_to_markdown,
    paddleocr_vl_available,
    page_pngs,
    plan,
    read_document,
    read_mistral_ocr,
    read_nemotron_parse,
    read_paddleocr_vl,
    text_layer,
)
