# Landscape

[🇫🇷 PAYSAGE.md](https://github.com/warith-harchaoui/ocr-helper/blob/main/PAYSAGE.md) · 🇬🇧 English

Document readers and OCR libraries, compared with `ocr-helper`. Ratings run
from ⭐ (1) to ⭐⭐⭐⭐⭐ (5), scored on `ocr-helper`'s job: turning a mixed pile
of PDFs and scans into Markdown on your own hardware, inside an AI pipeline. A
tool built for a different job is not marked down for it; the score only
reflects fit to *this* one.

`ocr-helper` trains no model and ships none. It routes between existing ones,
and what it adds is the decision, made per machine and per document, plus a
chain that always ends with an answer.

## At a glance

<!-- TABLE:START -->
| Document OCR | Runs locally | Text-layer PDFs | Scans / layout / tables | Picks the engine per machine | Works without a GPU | Light setup | Follows the state of the art | AI-pipeline ergonomics |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **ocr-helper** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| Kreuzberg | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ |
| PaddleOCR-VL | ⭐⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐⭐ | ⭐ | ⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| Nemotron Parse | ⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐⭐ | ⭐ | ⭐ | ⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| Mistral OCR (API) | ⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ |
| Docling | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ |
| Marker | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐ |
| MinerU | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| olmOCR | ⭐⭐⭐⭐ | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐ | ⭐ | ⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| Tesseract | ⭐⭐⭐⭐⭐ | ⭐ | ⭐⭐ | ⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐ | ⭐⭐ |
<!-- TABLE:END -->

## Positioning map

<!-- FIGURE:START -->
2D representation of the table above.

![Positioning map](https://raw.githubusercontent.com/warith-harchaoui/ocr-helper/main/assets/landscape.png)

The map is a 2-D summary of the eight criteria, so read it as a shape, not a scoreboard. `ocr-helper` is at the top-right corner. The axes read **Horizontal: Nimble ↔ Refined** and **Vertical: Accessible ↔ Adaptable**.

The positioning map reveals a clear distinction between approaches to OCR. Options clustered on the left prioritize ease of use and minimal resource requirements, excelling in scenarios where a lightweight solution is paramount. Conversely, those on the right demonstrate a greater emphasis on sophisticated features and advanced capabilities, often at the expense of simplicity. The horizontal axis largely separates these two philosophies, with systems like Tesseract representing the nimble end and ocr-helper, along with several others, embodying a more refined approach.

The vertical axis highlights a trade-off between flexibility and ease of integration. Those positioned higher on the map demonstrate a capacity to handle diverse input formats and adapt to complex workflows, while those lower down prioritize straightforward operation and accessibility. Notably, ocr-helper leads overall, occupying the upper-right corner, suggesting a strong balance of both refinement and adaptability. However, it's worth noting that while ocr-helper leads on both axes, other options like Tesseract excel in accessibility, demonstrating a different set of strengths.

Several options find themselves grouped together for distinct reasons. PaddleOCR-VL, Nemotron Parse, Marker, and MinerU all share the right-bottom corner, indicating a focus on refinement coupled with a commitment to accessibility. Docling, Kreuzberg, and Mistral OCR (API) similarly occupy the right-top corner, signifying a shared emphasis on refinement and adaptability. Tesseract, alone in the left-bottom corner, stands out as the most accessible and nimble option, prioritizing ease of use over advanced features.
<!-- FIGURE:END -->

## Positioning

Document OCR is a surprisingly active field. Vision-language readers that did
not exist two years ago now top the public benchmarks (OmniDocBench,
olmOCR-Bench), and the order changes every few months: PaddleOCR-VL, MinerU,
Nemotron Parse, olmOCR, dots.ocr, each took a lead for a while. A pipeline that
hard-codes one of them is out of date by its next release.

`ocr-helper` is built for that churn. **We regularly take the best of what is
open and runnable locally**, measure it on our own documents and hardware, and
swap it into the chain; every caller gets the better reader without changing a
line. The engines in the table today are the current choice, not a permanent
one. `CONTRIBUTING.md` says what replacing one involves.

The current choice, and why:

- **The text layer first, with Kreuzberg.** Most PDFs carry their text. Reading
  it is exact and takes about a second; rendering those pages to pictures for a
  model to re-read would be slower and less faithful. VLM-only readers
  (PaddleOCR-VL, Nemotron Parse) score low on that column for that reason
  alone; olmOCR does a little better, since it hands the page's own text to
  the model as an anchor.
- **Nemotron Parse on an NVIDIA GPU.** Served by vLLM, it reads a page picture
  into Markdown with boxes and classes, tables in LaTeX. Its model card supports
  Linux on NVIDIA GPUs only, hence one star without a GPU.
- **PaddleOCR-VL on Apple Silicon.** PaddleOCR documents M1 to M4 in process
  (PaddlePaddle, CPU) or with its VLM stage on an MLX-VLM server. In process it
  was measured here at about 75 s per page, so a few pages only.
- **Mistral OCR, only when asked.** Fast and good, but the document leaves the
  machine; one star on "Runs locally" is the whole point of that column.
- **Kreuzberg's classic PaddleOCR last.** PP-OCR on ONNX Runtime runs on any
  CPU, and the chain needs one engine that always answers.

Docling, Marker and MinerU are full document-conversion pipelines with their own
layout models. They are strong alternatives when you want one tool and accept
its choice of model; `ocr-helper` stays smaller and lets the hardware decide.

## When to pick what

- **`ocr-helper`**: a mixed pile of PDFs and scans, read locally, on whatever
  machine the code lands on, with a record of which engine read what.
- **Kreuzberg alone**: text-layer PDFs and office formats, with classic OCR for
  the odd scan; the lightest install of the lot.
- **PaddleOCR-VL / Nemotron Parse alone**: you know the hardware and only read
  scans.
- **Mistral OCR**: the document may leave the machine and you want speed
  without a GPU.
- **Docling / Marker / MinerU**: one opinionated conversion pipeline, with
  figures, equations and reading order handled by its own models.
- **olmOCR**: batch conversion of large PDF collections on a GPU server.
- **Tesseract**: plain-text OCR of clean printed pages, nothing more.

## Sources and as-of date

**As of 2026-12-01.** The stars are a judgement about fit to `ocr-helper`'s job,
not a benchmark: accuracy figures published by each vendor use different test
sets and are not comparable, so accuracy is not scored here.

Versions and dates were read from each project's PyPI metadata
(`https://pypi.org/pypi/<name>/json`) on 2026-12-01:

| Project | Latest release | Released |
| --- | --- | --- |
| `kreuzberg` | 4.10.4 | 2026-09-21 |
| `paddleocr` | 3.7.0 | 2026-06-11 |
| `docling` | 2.155.0 | 2026-11-30 |
| `marker-pdf` | 2.2.1 | 2026-11-27 |
| `mineru` | 4.2.3 | 2026-11-16 |
| `olmocr` | 0.4.27 | 2026-03-12 |
| `pytesseract` | 0.3.13 | 2024-08-16 |
| `mistralai` | 3.10.0 | 2026-11-30 |
| `vllm` | 0.34.0 | 2026-11-16 |

Where the other claims come from:

- **75 s per page for PaddleOCR-VL in process**: measured on 2026-12-01 on a
  shared Apple Silicon Mac, CPU, model load included (one page in 70 s warm,
  three pages in 219 s). The same page took 207 s while another model was
  running on the machine: on a CPU, the figure is a floor, not a promise.
- **Nemotron Parse's hardware and protocol**: its model card on Hugging Face
  (`nvidia/NVIDIA-Nemotron-Parse-2.0`, licence OpenMDW-1.1), which also points
  to the newer `nvidia/Nemotron-3.5-Parse`. Not run here: no NVIDIA machine was
  at hand; the client is tested against the documented request and output
  format.
- **PaddleOCR-VL on Apple Silicon**: PaddleOCR 3.7's documentation of the
  `PaddleOCRVL` pipeline and its `mlx-vlm-server` backend.
- **`ocr-helper`'s own ratings**: this repository at version 0.1.0.

Deliberately left as opinion rather than sourced: the *Follows the state of the
art* and *AI-pipeline ergonomics* columns, and the order of the recommendations
above.

## Ideas worth stealing

- **Docling — one document model for every format.** Its `DoclingDocument`
  keeps headings, tables and figures as structure rather than as Markdown text.
  Returning that structure beside the Markdown would let a caller cite a table
  cell rather than a line.
- **olmOCR — a benchmark you can run.** olmOCR-Bench ships unit tests per page
  ("this sentence comes before that one"). A small private set of the same kind
  is what would turn "the best available" into a number at each swap.
- **Marker — per-page fallbacks.** A page the fast path misreads is re-read by a
  stronger model, page by page, not document by document. The chain here
  decides per document today.
