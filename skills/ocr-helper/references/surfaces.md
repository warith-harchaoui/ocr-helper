# ocr-helper non-CLI surfaces

## 1. Library

```python
import ocr_helper as ocrh
```

Public API (`ocr_helper.__all__`): `read_document` (the front door), `plan`,
`machine_engine`, `default_local_max_pages`, then the engines one by one
(`text_layer`, `classic_ocr`, `read_nemotron_parse`, `read_paddleocr_vl`,
`read_mistral_ocr`) and the page plumbing (`load_document`, `first_pages`,
`page_pngs`, `blank_pdf`).

`read_document(source, lang, max_pages, local, cloud, ...)` takes a path or
bytes and returns a dict: `markdown`, `method`, `pages`, `read`, `truncated`,
`tried`, `plan`, `name`. `engines={"name": fn}` replaces an engine, which is
how the tests run the chain without a model.

Every engine returns Markdown or `None`; none raises for a missing model or an
absent server, so the chain always moves on.

## 2. CLI — click (core)

`ocr-helper`, the single command line, installed with the core package. See
`cli-reference.md`.

## 3. HTTP API — FastAPI (`[api]`)

```bash
pip install 'ocr-helper[api]'
uvicorn ocr_helper.api:app --port 8000   # OpenAPI docs at /docs
```

| Method | Route |
|---|---|
| GET | `/health`, `/`, `/gui`, `/plan` |
| POST | `/read` (multipart `file`, plus `lang`, `max_pages`, `local`, `cloud`, `local_max_pages`) |

`/read` returns the same JSON as `read_document`. A file that is not a PDF,
PNG or JPEG is a 400.

## 4. MCP — `fastapi-mcp` over the *same* app (`[mcp]`)

```bash
pip install 'ocr-helper[mcp]'
ocr-helper-mcp                    # same app, MCP mounted at /mcp, port 8017
```

`ocr_helper.mcp` takes the FastAPI app from `ocr_helper.api` and mounts
`FastApiMCP` on it. Every MCP tool *is* an HTTP route (`read_document`,
`plan`, `health`), so the two surfaces cannot drift.

Register it with Claude Code:

```bash
claude mcp add ocr-helper --transport http http://127.0.0.1:8017/mcp
```

## 5. Reading Desk GUI (`[api]`)

`GET /gui` — see what this machine would do with a scan, drop a document, read
it, compare the Markdown source with its rendering, download it. In French or
English (`?lang=fr|en`). See the repo's `GUI.md`.
