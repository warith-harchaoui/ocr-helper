# Changelog

All notable changes to ocr-helper are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/), and the project adheres to
semantic versioning.

## [Unreleased]

### Added

- The Mistral OCR request goes where the caller says: `MISTRAL_OCR_URL`, else `MISTRAL_API_URL` + `/v1/ocr` (for example Mistral's EU endpoint, `https://api.eu.mistral.ai`), else the default endpoint.

### Changed

- `ocr-helper --help` prints on a Windows console redirected to cp1252, where the ⭐️ of its last line used to crash it. The fix is os-helper's `console_never_refuses_a_character()`.
- The GUI page is drawn by os-helper's `Catalog.render_page`, identical to the byte in French, in English and in an unknown language. Logging goes through `osh.init_logging`, on stderr, with the same line format.
- Dependencies keep a floor only (`os-helper>=4.3.0`, no `<5`), except `mcp<2`, which fastapi-mcp still needs.

## [0.1.0] - 2026-12-01

### Added

- `read_document`: a PDF, PNG or JPEG into Markdown. The text layer first (Kreuzberg, no OCR); for a scan, the local reader the hardware suits, then Mistral OCR on request, then Kreuzberg's classic PaddleOCR.
- Routing by accelerator through `os_helper.gpu_vendor()`: Nemotron Parse (vLLM server) on NVIDIA, PaddleOCR-VL (in process or MLX-VLM) on Apple Silicon, none elsewhere. `plan()` shows the chain before anything runs.
- A page cap per local reader (PaddleOCR-VL: 6 pages on the CPU, measured at about 75 s per page; 20 with an MLX-VLM server), above which the chain moves on.
- Click CLI (`ocr-helper read`, `ocr-helper plan`), FastAPI (`POST /read`, `GET /plan`), MCP (`ocr-helper-mcp`), agent skill, and the Reading Desk GUI (`GET /gui`, French and English through the suite's gettext catalogue).
- The AI Helpers layout of audio-helper: one implementation module (`ocr_helper/main.py`) re-exported by `ocr_helper/__init__.py`; `requirements.txt` mirrored from `pyproject.toml` and held by a test; `environment.yaml`, Dockerfile and `docker-compose.yml`; `CODING.md`, `CONTRIBUTING.md`, `GUI.md`; landscape CSVs and positioning maps; how-it-works diagrams in both languages; `scripts/check_triggers.py`; the suite's shared guard tests (help, star line, personal paths, documented commands, install pins, catalogue integrity).
- Integration tests (`-m integration`): Kreuzberg's text layer and classic OCR on generated documents, and this machine's own local reader end to end.
- `CONTRIBUTING.md` says how an engine is replaced when a better open model ships: measure, record in LANDSCAPE / PAYSAGE, route, test on fakes.
