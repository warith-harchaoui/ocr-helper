# OCR Helper Examples

[🇫🇷 EXEMPLES.md](https://github.com/warith-harchaoui/ocr-helper/blob/main/EXEMPLES.md) · 🇬🇧 English

Practical recipes for the public surface of `ocr-helper`. Every snippet below
was run on 2026-12-01 on an Apple Silicon Mac, against three small documents
you can rebuild with the script in [Setup](#setup), and the output comments are
the output that came back:

- `report.pdf`: one page that carries its own text (thirty lines);
- `page.png`: a picture of a printed page, three lines;
- `scan.pdf`: the same picture wrapped in a PDF, with no text layer.

Times depend on the machine and on what else it is doing: the PaddleOCR-VL
reading below took 207 s with another model running beside it, 70 s on a quiet
machine.

---

## Table of Contents

1. [Setup](#setup)
2. [What would this machine do with a scan?](#1-what-would-this-machine-do-with-a-scan)
3. [A PDF that carries its text](#2-a-pdf-that-carries-its-text)
4. [A scan, and which engine read it](#3-a-scan-and-which-engine-read-it)
5. [Force or skip the local reader](#4-force-or-skip-the-local-reader)
6. [A long report: cap the pages](#5-a-long-report-cap-the-pages)
7. [Allow the cloud for one document](#6-allow-the-cloud-for-one-document)
8. [NVIDIA: Nemotron Parse behind vLLM](#7-nvidia-nemotron-parse-behind-vllm)
9. [Apple Silicon: PaddleOCR-VL through MLX-VLM](#8-apple-silicon-paddleocr-vl-through-mlx-vlm)
10. [Command line](#command-line)
11. [HTTP API, MCP and the browser GUI](#http-api-mcp-and-the-browser-gui)
12. [Troubleshooting](#troubleshooting)

---

## Setup

```bash
# Text layer + classic OCR + the HTTP clients for Nemotron Parse and Mistral OCR
pip install ocr-helper

# The Apple Silicon reader, in process (PaddlePaddle, heavy)
pip install "ocr-helper[paddleocr-vl]"
```

The three documents, built from nothing (Pillow comes with `ocr-helper`):

```python
from PIL import Image, ImageDraw, ImageFont

# page.png: black text on white, as a photo of a printed page would give.
lines = ["Annual report 2026", "Revenue grew by 12 percent.", "The board met four times."]
img = Image.new("RGB", (1400, 120 + 70 * len(lines)), "white")
draw = ImageDraw.Draw(img)
font = ImageFont.load_default(size=44)
for i, line in enumerate(lines):
    draw.text((60, 60 + 70 * i), line, fill="black", font=font)
img.save("page.png")

# scan.pdf: the same picture as a PDF page, so a PDF with no text layer.
img.save("scan.pdf", "PDF", resolution=150)
```

`report.pdf` is any PDF exported from a word processor; the one used here is
the `text_pdf` fixture in `tests/test_local.py`.

Every later snippet starts from:

```python
import ocr_helper as ocrh
```

## 1. What would this machine do with a scan?

```python
p = ocrh.plan()
print(p)
# {'vendor': 'apple', 'local': 'paddleocr-vl', 'chain': ['paddleocr-vl', 'kreuzberg-paddle'], 'local_max_pages': 6}

print(ocrh.plan(vendor="nvidia", cloud=True)["chain"])
# ['nemotron-parse', 'mistral-ocr', 'kreuzberg-paddle']
```

`plan()` reads nothing. `vendor` comes from `os_helper.gpu_vendor()` unless you
pass it, which is how you see what another machine would do.

## 2. A PDF that carries its text

```python
res = ocrh.read_document("report.pdf")
print(res["method"], res["read"], "/", res["pages"])
# text-layer 1 / 1
print(res["markdown"][:52])
# Line 0: the quick brown fox jumps over the lazy dog.
```

No OCR ran: Kreuzberg read the text the PDF carries, in a fraction of a second.

## 3. A scan, and which engine read it

```python
res = ocrh.read_document("scan.pdf", lang="en")
print(res["method"], res["read"], "/", res["pages"])
# paddleocr-vl 1 / 1
for t in res["tried"]:
    print(t["engine"], "read it" if t["ok"] else "stepped aside", t["seconds"], "s")
# text-layer stepped aside 0.2 s
# paddleocr-vl read it 207.08 s
print(res["markdown"])
# Annual report 2026
#
# Revenue grew by 12 percent.
#
# The board met four times.
```

The text layer was tried first and found nothing, so the scan went down the
plan of recipe 1.

## 4. Force or skip the local reader

```python
# No local reader: straight to Kreuzberg's classic PaddleOCR, a few seconds.
res = ocrh.read_document("scan.pdf", local="off", lang="en")
print(res["method"], [(t["engine"], t["ok"]) for t in res["tried"]])
# kreuzberg-paddle [('text-layer', False), ('kreuzberg-paddle', True)]
print(res["markdown"])
# Annual report 2026
#
# Revenue grew by 12 percent.
#
# The board met four times.

# The local reader takes at most N pages; above it, the chain skips it.
res = ocrh.read_document("scan.pdf", local_max_pages=0, lang="en")
print(res["method"], [t["engine"] for t in res["tried"]])
# kreuzberg-paddle ['text-layer', 'kreuzberg-paddle']
```

On a clean printed page the classic OCR is as good and far faster. The
vision-language readers earn their time on layout: tables, columns, formulas,
handwriting.

## 5. A long report: cap the pages

```python
res = ocrh.read_document("annual-report.pdf", max_pages=60)
if res["truncated"]:
    print(f"read {res['read']} of {res['pages']} pages")
```

## 6. Allow the cloud for one document

```python
res = ocrh.read_document("blurry-fax.pdf", cloud=True, mistral_api_key="...")
```

Mistral OCR joins the chain after the local reader. The document leaves the
machine, which is why a key in the environment is never enough on its own.

## 7. NVIDIA: Nemotron Parse behind vLLM

Needs a Linux machine with an NVIDIA GPU, and the model server running:

```bash
vllm serve nvidia/NVIDIA-Nemotron-Parse-2.0 --dtype bfloat16 --max-num-seqs 8 \
    --limit-mm-per-prompt '{"image": 1}' --trust-remote-code --port 8000
```

```bash
ocr-helper read scan.pdf                    # the plan picks nemotron-parse
NEMOTRON_PARSE_URL=http://gpu-box:8000/v1 ocr-helper read scan.pdf --local nemotron-parse
```

Not run for this page: no NVIDIA machine was at hand. The client is tested
against the documented request and output format.

## 8. Apple Silicon: PaddleOCR-VL through MLX-VLM

The VLM stage moves to the GPU through an MLX-VLM server; the page cap rises
from 6 to 20:

```bash
pip install "mlx-vlm>=0.3.11" && mlx_vlm.server --port 8111
PADDLEOCR_VL_SERVER_URL=http://localhost:8111/ ocr-helper read scan.pdf
```

Not measured for this page.

## Command line

One command line, built with click, installed with the package.

```bash
$ ocr-helper plan
accelerator: apple
local reader: paddleocr-vl (up to 6 pages)
scan chain: paddleocr-vl -> kreuzberg-paddle

$ ocr-helper plan --local off --cloud
accelerator: not probed
local reader: none
scan chain: mistral-ocr -> kreuzberg-paddle

$ ocr-helper read report.pdf --output report.md
report.pdf: 1/1 page(s) read by text-layer

$ ocr-helper read page.png --local off
Annual report 2026 Revenue grew by 12 percent. The board met four times.
page.png: 1/1 page(s) read by kreuzberg-paddle

$ ocr-helper read scan.pdf --json            # method, pages, engines tried
$ ocr-helper read scan.pdf --cloud           # allow Mistral OCR (MISTRAL_API_KEY)
```

stdout carries the Markdown alone, so `ocr-helper read scan.pdf > scan.md`
keeps a pure file; the line saying which engine read it goes to stderr. The
exit code is 1 when no engine could read the document.

## HTTP API, MCP and the browser GUI

The same functions, over HTTP, behind the `[api]` extra:

```bash
pip install "ocr-helper[api]"
uvicorn ocr_helper.api:app --port 8000
```

```bash
$ curl -s http://localhost:8000/health
{"status":"ok"}

$ curl -s "http://localhost:8000/plan?local=off"
{"vendor":null,"local":null,"chain":["kreuzberg-paddle"],"local_max_pages":60}

$ curl -s -F 'file=@report.pdf' http://localhost:8000/read
{"markdown":"Line 0: the quick brown fox ...","pages":1,"read":1,"method":"text-layer",...}
```

`GET /gui` serves the **Reading Desk**: see the plan, drop a document, read the
Markdown beside its rendering; see
[GUI.md](https://github.com/warith-harchaoui/ocr-helper/blob/main/GUI.md).
And `ocr-helper-mcp` (the `[mcp]` extra) republishes the app's routes as MCP
tools for an agent host:

```bash
pip install "ocr-helper[mcp]"
ocr-helper-mcp
# same app, plus an /mcp endpoint, on 127.0.0.1:8017
```

## Troubleshooting

**`method` is `paddleocr-vl` but it took minutes.** That is PaddleOCR-VL on a
CPU. Either run its VLM stage on an MLX-VLM server (recipe 8), lower the cap
with `local_max_pages`, or pass `local="off"` for clean printed pages.

**A scan was read by `kreuzberg-paddle` on a Mac.** Look at `res["tried"]`. If
`paddleocr-vl` is absent, the document had more pages than the cap; if it is
there and stepped aside, the `[paddleocr-vl]` extra is missing (run with `-v` to
see the log line).

**Nemotron Parse is never used on an NVIDIA machine.** The server is not
answering at `NEMOTRON_PARSE_URL`; the chain gives it three seconds to connect
and moves on.

**`Error: document: not a PDF, PNG or JPEG`.** The type is sniffed from the
bytes, not the extension: a `.pdf` that is really HTML is refused.

See [TRIGGERS.md](https://github.com/warith-harchaoui/ocr-helper/blob/main/TRIGGERS.md)
for the full catalogue of phrasings, commands and file types.
