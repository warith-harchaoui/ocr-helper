# ocr-helper — exhaustive trigger catalogue

The catalogue of what `ocr-helper` does and of the phrasings, commands,
functions and situations that should invoke it.

It lives twice, byte-identical: `TRIGGERS.md` at the repo root for people, and
`skills/ocr-helper/references/triggers.md` for the skill. `tests/test_skill.py`
fails when the two drift apart, and when the `description:` in `SKILL.md`
outgrows its 1024-character cap.

`ocr-helper` reads a **PDF, PNG or JPEG into Markdown**, choosing the engine by
document (text layer or scan) and by machine (NVIDIA GPU, Apple Silicon, plain
CPU). It is local-first: the cloud engine runs only on request. It does **not**
convert Word or PowerPoint, train models, or transcribe audio.

## Operations → how to invoke

| Intent | CLI | Library | API |
|--------|-----|---------|-----|
| Read a document into Markdown | `ocr-helper read FILE` | `read_document(path)` | `POST /read` |
| See the engines this machine would use | `ocr-helper plan` | `plan()` | `GET /plan` |
| Which local reader suits an accelerator | n/a | `machine_engine(vendor)` | n/a |
| Force or disable the local reader | `--local paddleocr-vl\|nemotron-parse\|off` | `local=` | form field `local` |
| Allow the cloud engine | `--cloud` | `cloud=True` | form field `cloud` |
| Cap the pages read | `--max-pages N` | `max_pages=` | form field `max_pages` |
| Machine-readable result | `--json` | the returned dict | the JSON body |

## Natural-language triggers

- "OCR this PDF", "OCR this scan", "read this scanned document"
- "extract the text from this PDF", "PDF to Markdown", "convert this PDF to text"
- "turn this photo of a page into text", "read the text in this image"
- "which OCR should I use on this machine", "use the GPU for OCR"
- "detect whether we have a Mac or an NVIDIA card for OCR"
- "PaddleOCR-VL", "Nemotron Parse", "Kreuzberg OCR", "PP-OCR"
- "read this PDF locally, nothing leaves the machine"
- "lis ce PDF", "fais l'OCR de ce scan", "extrais le texte de ce document"

## Names

`ocr-helper`, `ocr-helper-mcp`, `import ocr_helper as ocrh`, `read_document`,
`machine_engine`, `plan`.

## Do NOT use for

- Word / PowerPoint / Markdown conversion (md2star).
- Transcribing speech (vocal-helper).
- Training or fine-tuning an OCR model, or building a handwriting dataset.
