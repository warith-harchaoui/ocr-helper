# ocr-helper CLI reference

One command line, `ocr-helper`, built with click and shipped with the core
package. `-h` / `--help` works on the group and on every subcommand; `-V`
prints the version; `-v` (before the subcommand) logs each engine tried.

Every flag below is copied from the command's own `--help`.

## `plan` — what would this machine do with a scan?

```bash
ocr-helper plan [--local auto|off|nemotron-parse|paddleocr-vl] [--cloud]
```
Prints three lines: the accelerator `os_helper.gpu_vendor()` found, the local
reader it implies with its page cap, and the scan chain in order. Reads nothing.

## `read` — a document into Markdown

```bash
ocr-helper read SOURCE [--output OUT.md] [--lang fr] [--max-pages N] \
    [--local auto|off|nemotron-parse|paddleocr-vl] [--local-max-pages N] \
    [--cloud] [--json]
```
`SOURCE` is a PDF, PNG or JPEG, sniffed from its bytes rather than its
extension.

| Flag | Default | Meaning |
|---|---|---|
| `--output`, `-o` | stdout | Write the Markdown to this file. |
| `--lang` | `en` | Two-letter language, used by the classic OCR. |
| `--max-pages` | all | Read only the first N pages; the result says it was truncated. |
| `--local` | `auto` | The local reader: follow the hardware, none, or force one. |
| `--local-max-pages` | per engine | Skip the local reader above N pages (PaddleOCR-VL: 6 on the CPU, 20 with an MLX-VLM server; Nemotron Parse: 60). |
| `--cloud` | off | Allow Mistral OCR (`MISTRAL_API_KEY`). The document leaves the machine. |
| `--json` | off | Print the whole result as JSON. |

## Output contract

- stdout: the Markdown (or the JSON with `--json`), nothing else, so
  `ocr-helper read scan.pdf > scan.md` keeps a pure file.
- stderr: one line, `<name>: <read>/<pages> page(s) read by <engine>`.
- Exit 0 when an engine read the document; exit 1 when none could, or on a
  file that is not a PDF, PNG or JPEG (one `Error: ...` line, no traceback).

The JSON result:

```json
{
  "markdown": "# Title\n\n...",
  "pages": 12, "read": 12, "truncated": false,
  "method": "paddleocr-vl",
  "tried": [{"engine": "text-layer", "ok": false, "seconds": 0.4},
            {"engine": "paddleocr-vl", "ok": true, "seconds": 410.2}],
  "plan": {"vendor": "apple", "local": "paddleocr-vl",
           "chain": ["paddleocr-vl", "kreuzberg-paddle"], "local_max_pages": 6},
  "name": "scan.pdf"
}
```

## Environment

| Variable | Used by |
|---|---|
| `NEMOTRON_PARSE_URL`, `NEMOTRON_PARSE_MODEL` | the vLLM server of Nemotron Parse (default `http://127.0.0.1:8000/v1`, `nvidia/NVIDIA-Nemotron-Parse-2.0`) |
| `PADDLEOCR_VL_SERVER_URL`, `PADDLEOCR_VL_MODEL` | an MLX-VLM server for PaddleOCR-VL's VLM stage |
| `MISTRAL_API_KEY`, `MISTRAL_OCR_MODEL` | Mistral OCR, only with `--cloud` |
| `MISTRAL_OCR_URL`, `MISTRAL_API_URL` | where the Mistral OCR request goes: the full URL, else a base such as `https://api.eu.mistral.ai` plus `/v1/ocr` |
| `OCR_HELPER_HOST`, `OCR_HELPER_PORT` | `ocr-helper-mcp` (default `127.0.0.1:8017`) |
