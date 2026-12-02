---
name: ocr-helper
description: >-
  Read a PDF or a picture (PNG, JPEG) into Markdown with the best OCR the
  machine has: Kreuzberg's text layer for PDFs that carry text, then for scans
  the local vision-language reader the hardware suits (Nemotron Parse via vLLM
  on an NVIDIA GPU, PaddleOCR-VL on an Apple Silicon Mac), Mistral OCR only on
  request, and Kreuzberg's classic PaddleOCR as the last resort on any CPU.
  Use when the user says "OCR this PDF", "read this scan", "extract the text
  of this document", "PDF to Markdown", "turn this photo of a page into text",
  "which OCR should I use on this machine", "detect GPU or Mac for OCR",
  "PaddleOCR-VL", "Nemotron Parse", "Kreuzberg OCR", or names `ocr-helper`,
  `ocr-helper-mcp`, `import ocr_helper as ocrh`, `read_document`. Do NOT use
  for Word or PowerPoint conversion (md2star), handwriting datasets, training
  an OCR model, or transcribing audio (vocal-helper).
license: BSD-3-Clause
metadata:
  author: Warith Harchaoui
  package: ocr-helper
  suite: ai-helpers
---

# ocr-helper — the best OCR this machine has

A PDF that carries its text is read exactly by Kreuzberg, with no OCR. A scan
(or a picture) goes down a chain the hardware decides:

1. the local vision-language reader: **Nemotron Parse** on an NVIDIA GPU (a vLLM
   server), **PaddleOCR-VL** on Apple Silicon (in process, or MLX-VLM);
2. **Mistral OCR**, only with `cloud=True` / `--cloud`;
3. **Kreuzberg + classic PaddleOCR**, which runs anywhere.

## Before anything: what will this machine do?

```bash
ocr-helper plan
```

## Read

```bash
ocr-helper read scan.pdf --output scan.md --lang fr
ocr-helper read scan.pdf --json        # method, pages, engines tried
```

```python
import ocr_helper as ocrh

res = ocrh.read_document("scan.pdf", lang="fr", max_pages=60)
res["markdown"], res["method"], res["tried"]
```

## Rules for the agent

- Never pass `--cloud` / `cloud=True` unless the user agreed that the document
  may leave the machine.
- PaddleOCR-VL on a CPU takes about 75 s per page: for a long scan on a Mac,
  suggest an MLX-VLM server (`PADDLEOCR_VL_SERVER_URL`) or accept the classic OCR.
- Nemotron Parse needs its vLLM server running (`NEMOTRON_PARSE_URL`); without
  it the chain steps aside to the next engine, and the result says so.

## Other doors

The same reading is a FastAPI route (`POST /read`), an MCP tool
(`ocr-helper-mcp`) and a browser page (`GET /gui`, the Reading Desk) for a human
who wants to drop a file and look at the Markdown.

## References

- `references/cli-reference.md`: every subcommand and flag, the output contract.
- `references/surfaces.md`: library, HTTP API, MCP and the GUI.
- `references/triggers.md`: the full trigger catalogue.
