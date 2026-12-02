"""
Local integration tests for ocr-helper: Kreuzberg at both ends of the chain.

These run the real Kreuzberg on documents generated on the fly: a PDF that
carries a text layer (read without OCR) and a picture of a page (read by the
classic PaddleOCR backend). No network beyond Kreuzberg's one-time download of
its PaddleOCR models; marked ``integration`` so they stay off the default
``pytest`` run.

Usage Example
-------------
>>> # Run the integration tests explicitly:
>>> #   pytest -m integration tests/test_local.py

Author
------
Warith Harchaoui, Ph.D. — https://linkedin.com/in/warith-harchaoui/
"""

from __future__ import annotations

import io

import pytest
from PIL import Image, ImageDraw, ImageFont

from ocr_helper import classic_ocr, load_document, read_document, text_layer

pytestmark = pytest.mark.integration

# ---------------------------------------------------------------------------
# Fixtures, built by hand so the tests carry no binary file
# ---------------------------------------------------------------------------

SENTENCE = "The quick brown fox jumps over the lazy dog"


def text_pdf(lines: list[str]) -> bytes:
    """A one-page PDF whose text layer holds ``lines``, in Helvetica.

    Written object by object so the cross-reference offsets are exact; no
    PDF library is needed to make a document a PDF library must read.
    """
    stream = "BT /F1 14 Tf 72 760 Td 18 TL " + " ".join(f"({x}) '" for x in lines) + " ET"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        "/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = "%PDF-1.4\n", []
    for i, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{body}\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n"
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n"
    return out.encode("latin-1")


def page_picture(lines: list[str]) -> bytes:
    """A PNG of black text on white, as a phone photo of a printed page would give."""
    img = Image.new("RGB", (1400, 120 + 70 * len(lines)), "white")
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=44)
    for i, line in enumerate(lines):
        draw.text((60, 60 + 70 * i), line, fill="black", font=font)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


# ---------------------------------------------------------------------------
# Text layer
# ---------------------------------------------------------------------------


def test_the_text_layer_is_read_exactly():
    text, pages = text_layer(load_document(text_pdf([SENTENCE])))
    assert pages == 1 and SENTENCE in text


def test_a_pdf_with_its_text_never_reaches_ocr():
    lines = [f"{SENTENCE} {i}." for i in range(8)]
    res = read_document(text_pdf(lines), vendor="cpu")
    assert res["method"] == "text-layer"
    assert [t["engine"] for t in res["tried"]] == ["text-layer"]


# ---------------------------------------------------------------------------
# Classic OCR
# ---------------------------------------------------------------------------


def test_classic_ocr_reads_a_picture_of_a_page():
    text = classic_ocr(load_document(page_picture([SENTENCE])), lang="en")
    assert "quick brown fox" in text.lower()


def test_a_picture_on_a_plain_cpu_goes_to_classic_ocr():
    res = read_document(page_picture([SENTENCE]), vendor="cpu", name="page.png")
    assert res["method"] == "kreuzberg-paddle"
    assert "lazy dog" in res["markdown"].lower()
