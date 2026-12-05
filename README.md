# OCR Helper

[🇫🇷](https://github.com/warith-harchaoui/ocr-helper/blob/main/LISEZMOI.md) · [🇬🇧](https://github.com/warith-harchaoui/ocr-helper/blob/main/README.md)

[![CI](https://github.com/warith-harchaoui/ocr-helper/actions/workflows/ci.yml/badge.svg)](https://github.com/warith-harchaoui/ocr-helper/actions/workflows/ci.yml) [![License: BSD-3-Clause](https://img.shields.io/badge/License-BSD%203--Clause-blue.svg)](https://github.com/warith-harchaoui/ocr-helper/blob/main/LICENSE) [![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](#) [![Local-first](https://img.shields.io/badge/local--first-Kreuzberg%20%2B%20local%20VLMs-brightgreen.svg)](#the-promise)

`OCR Helper` belongs to a collection of libraries called `AI Helpers` developed for building Artificial Intelligence.

[🌍 AI Helpers](https://deraison.ai/ai-helpers)

OCR Helper reads a PDF or a picture into Markdown with the best OCR the machine it runs on has. A PDF that carries its own text is read exactly by Kreuzberg. A scan goes to the local vision-language reader that suits the hardware: Nemotron Parse on an NVIDIA GPU, PaddleOCR-VL on an Apple Silicon Mac. Kreuzberg's classic PaddleOCR closes the chain on any machine, and Mistral OCR joins it only when you ask.

Drop a [⭐️](https://github.com/warith-harchaoui/ocr-helper) on GitHub if my help deserves it.

OCR Helper is young (0.1.0, alpha). Every change ships through automated tests and continuous integration, and versions follow [Semantic Versioning](https://semver.org/). It depends on [`os-helper`](https://github.com/warith-harchaoui/os-helper), the shared foundation of the suite, which also tells it what accelerator the machine has.

## The Promise

OCR Helper is **local-first** by design. Three honest cases:

1. **Local by default.** A PDF's text layer, PaddleOCR-VL, Nemotron Parse and
   the classic PaddleOCR all run on your machine (or on a model server you
   start yourself). There is **no telemetry, no account, no SaaS** dependency.
2. **The one caveat: model weights.** PaddleOCR-VL and Kreuzberg's PaddleOCR
   download their weights **once**, on first use, then work offline. Nemotron
   Parse is downloaded by the vLLM server you run.
3. **Your decision.** Mistral OCR sends the document to Mistral's API. It runs
   only when you pass `cloud=True` (`--cloud`): a `MISTRAL_API_KEY` sitting in
   your environment for another tool is not consent.

## Documentation

[🗺️ Landscape](https://github.com/warith-harchaoui/ocr-helper/blob/main/LANDSCAPE.md)

[📋 Examples](https://github.com/warith-harchaoui/ocr-helper/blob/main/EXAMPLES.md)

## Always the best open OCR available

Document OCR is a surprisingly active field: new open models land every few
months, and the public benchmarks (OmniDocBench, olmOCR-Bench) reorder with
each one. OCR Helper is built for that churn. **We regularly take the best of
what is open and runnable locally**, measure it on our own documents and
hardware, and swap it into the chain; every caller gets the better reader
without changing a line.

The engines below are today's choice, dated and justified in
[LANDSCAPE.md](https://github.com/warith-harchaoui/ocr-helper/blob/main/LANDSCAPE.md);
[CONTRIBUTING.md](https://github.com/warith-harchaoui/ocr-helper/blob/main/CONTRIBUTING.md)
says what replacing one involves.

## Features

One call, `read_document`, and a fixed order:

1. **Text layer.** Kreuzberg reads the text a PDF already carries, with no OCR: exact, local, about a second for a few pages. Most PDFs stop here.
2. **Local reader.** A scan (under 80 characters per page) or a picture goes to the model the accelerator suits, found by `os_helper.gpu_vendor()`:

   | Accelerator | Local reader | How it runs |
   |---|---|---|
   | NVIDIA GPU | Nemotron Parse 2.0 | a vLLM server you start once; each page is sent as a picture |
   | Apple Silicon | PaddleOCR-VL 1.6 | in process (PaddlePaddle, CPU), or its VLM stage on an MLX-VLM server |
   | anything else | none | straight to step 4 |

3. **Mistral OCR**, only with `cloud=True` (CLI `--cloud`). The document then leaves the machine.
4. **Kreuzberg + classic PaddleOCR** (PP-OCR on ONNX Runtime, CPU). Works everywhere, always answers.

An engine that is missing, fails, or is handed more pages than it can take in reasonable time steps aside and the next one reads. The result says which engine read the document and how long each one tried.

PaddleOCR-VL in process was measured at about **75 s per page** on an Apple Silicon CPU, model load included. Hence a default cap of 6 pages for it (20 with an MLX-VLM server), above which the chain skips to the next engine.

**Five surfaces, one toolkit.** Every operation above is reachable as:

- **Library**: `import ocr_helper as ocrh`.
- **CLI**: `ocr-helper` — one command line, built with click, always installed.
- **HTTP API**: FastAPI app (`[api]` extra), OpenAPI docs at `/docs`.
- **MCP**: the same FastAPI app exposed through the Model Context Protocol
  (MCP), a standard that lets an AI agent call a program's functions as tools
  (`ocr-helper-mcp`, `[mcp]` extra).
- **GUI**: a build-step-free browser **Reading Desk** served at `GET /gui`.
  See what this machine would do with a scan, drop a document, read the
  Markdown beside its rendering, download it.
  See [GUI.md](https://github.com/warith-harchaoui/ocr-helper/blob/main/GUI.md).

For the exhaustive trigger catalogue, see
[TRIGGERS.md](https://github.com/warith-harchaoui/ocr-helper/blob/main/TRIGGERS.md).

## How it works

![How ocr-helper works: a PDF or a picture in, the text layer then the machine's own reader, Markdown out](https://raw.githubusercontent.com/warith-harchaoui/ocr-helper/main/assets/diagrams/how-it-works.png)

## Installation

**Prerequisites**: **Python 3.10 or later** and **git**, cross-platform:

- 🍎 **macOS** ([Homebrew](https://brew.sh)): `brew install python git`
- 🐧 **Ubuntu/Debian**: `sudo apt update && sudo apt install -y python3 python3-pip git`
- 🪟 **Windows** (PowerShell): `winget install Python.Python.3.12 Git.Git`

We recommend using Python environments. Check this link if you're unfamiliar with setting one up: [🥸 Tech tips](https://deraison.ai/4ml/#install).

### From PyPI (recommended)

```bash
# Text layer + classic OCR + the HTTP clients for Nemotron Parse and Mistral OCR
pip install ocr-helper

# The Apple Silicon reader, in process (PaddlePaddle, heavy)
pip install "ocr-helper[paddleocr-vl]"

# Optional surfaces
pip install "ocr-helper[api]"       # FastAPI HTTP surface + GUI
pip install "ocr-helper[mcp]"       # MCP tools (pulls [api] in)
```

### From source (no PyPI)

```bash
git clone https://github.com/warith-harchaoui/ocr-helper.git
cd ocr-helper
pip install -e .

# The Apple Silicon reader, in process
pip install -e ".[paddleocr-vl]"

# Optional surfaces
pip install -e ".[api]"
pip install -e ".[mcp]"
```

On an NVIDIA machine, start the model server once (Linux, vLLM):

```bash
vllm serve nvidia/NVIDIA-Nemotron-Parse-2.0 --dtype bfloat16 --max-num-seqs 8 \
    --limit-mm-per-prompt '{"image": 1}' --trust-remote-code --port 8000
```

## Quick start

For the full catalog of recipes, see [📋 EXAMPLES.md](https://github.com/warith-harchaoui/ocr-helper/blob/main/EXAMPLES.md).

```python
import ocr_helper as ocrh

# What would this machine do with a scan? Nothing is read yet.
print(ocrh.plan()["chain"])
# ['paddleocr-vl', 'kreuzberg-paddle']      (on an Apple Silicon Mac)

res = ocrh.read_document("scan.pdf", lang="fr", max_pages=60)
print(res["method"], res["read"], "/", res["pages"])
# paddleocr-vl 3 / 3
print(res["markdown"][:60])
# # Rapport annuel ...
```

## Multi-surface exposure

`ocr-helper` is not just a library: the same functions are exposed as a CLI, a
FastAPI HTTP surface and MCP tools:

```bash
# CLI (installed automatically)
ocr-helper plan
ocr-helper read scan.pdf --output scan.md --lang fr
ocr-helper read photo.jpg --json
ocr-helper read report.pdf --cloud

# FastAPI HTTP surface + GUI (needs the [api] extra)
pip install "ocr-helper[api]"
uvicorn ocr_helper.api:app --port 8000
# → OpenAPI docs at http://localhost:8000/docs, GUI at http://localhost:8000/gui

# MCP tools for any MCP-aware agent host (needs the [mcp] extra)
pip install "ocr-helper[mcp]"
ocr-helper-mcp
# → same app + an /mcp endpoint (fastapi-mcp), on 127.0.0.1:8017
```

Docker image (CPU only: the chain is the text layer, then classic PaddleOCR,
or Mistral OCR when a request asks for it):

```bash
docker build -t ocr-helper .
docker run --rm -p 8000:8000 ocr-helper
```

The **Reading Desk** GUI is served by the FastAPI app at `GET /gui`. It speaks
**French and English**: `GET /gui?lang=fr|en` picks one, a flag in the header
toggles between them, and an unknown code falls back to the default. Every
string lives in
[`ocr_helper/locales/fr/LC_MESSAGES/ocr_helper.po`](https://github.com/warith-harchaoui/ocr-helper/blob/main/ocr_helper/locales/fr/LC_MESSAGES/ocr_helper.po),
a standard `gettext` catalogue read through `os_helper.Catalog`, the loader
shared across the suite. Engine names stay as the wire spells them.

### Configuration

| Variable | Default | Meaning |
|---|---|---|
| `NEMOTRON_PARSE_URL` | `http://127.0.0.1:8000/v1` | the vLLM server |
| `NEMOTRON_PARSE_MODEL` | `nvidia/NVIDIA-Nemotron-Parse-2.0` | the model it serves (`nvidia/Nemotron-3.5-Parse` is newer) |
| `PADDLEOCR_VL_SERVER_URL` | unset | an `mlx_vlm.server` URL for PaddleOCR-VL's VLM stage |
| `PADDLEOCR_VL_MODEL` | `PaddlePaddle/PaddleOCR-VL-1.6` | the model that server runs |
| `MISTRAL_API_KEY` | unset | read only when `cloud=True` |
| `MISTRAL_OCR_MODEL` | `mistral-ocr-latest` | |
| `MISTRAL_OCR_URL` | unset | the full URL of the OCR request; wins over `MISTRAL_API_URL` |
| `MISTRAL_API_URL` | `https://api.mistral.ai` | the base, with or without `/v1`, to which `/v1/ocr` is added; `https://api.eu.mistral.ai` keeps documents in the EU |
| `OCR_HELPER_HOST`, `OCR_HELPER_PORT` | `127.0.0.1`, `8017` | the HTTP + MCP server |

### Why not everything through Kreuzberg?

Kreuzberg can send pages to a vision-language model
(`OcrConfig(vlm_config=LlmConfig(...))`), through a generic OpenAI-compatible
call. Neither local model fits it: Nemotron Parse needs
`skip_special_tokens: false` and a decoder for its box tokens, and
PaddleOCR-VL needs its own layout stage before the model. So Kreuzberg does
what it does best, at both ends of the chain, and the two models have their
own sections in `ocr_helper/main.py`.

### Use it as an agent skill

`skills/ocr-helper/` packages ocr-helper as a **Claude Skill** *and* an
**OpenCode skill**, so an agent can reach for it on your behalf. See
[`skills/README.md`](https://github.com/warith-harchaoui/ocr-helper/blob/main/skills/README.md)
to install it, and
[`TRIGGERS.md`](https://github.com/warith-harchaoui/ocr-helper/blob/main/TRIGGERS.md)
for the exhaustive trigger catalogue — `scripts/check_triggers.py` keeps the
skill's description in sync with it, and the test suite fails if a capability
stops being named.

## Author

 - [Warith HARCHAOUI](https://linkedin.com/in/warith-harchaoui)

## Acknowledgements

Special thanks to [Mohamed Chelali](https://mchelali.github.io) and [Bachir Zerroug](https://www.linkedin.com/in/bachirzerroug) for fruitful discussions.

## License

This project is licensed under the BSD-3-Clause License: see the [LICENSE](https://github.com/warith-harchaoui/ocr-helper/blob/main/LICENSE) file for details. Kreuzberg, PaddleOCR and the model weights keep their own licences: check Nemotron Parse's (OpenMDW-1.1 on Hugging Face) before commercial use.
