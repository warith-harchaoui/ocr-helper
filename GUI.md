# GUI: OCR Helper

This document has two parts: **(1) what ships today**, the **Reading Desk**, a
single page served by the FastAPI app, **and (2) the roadmap**, surfaces we may
build later. The roadmap is explicitly *not yet implemented*; do not mistake it
for current behaviour.

The Reading Desk keeps the suite's house style: **vanilla JS + Tailwind (CDN),
no build step, no framework, no npm.** Markdown is rendered by marked and
sanitised by DOMPurify, both loaded via CDN `<script>` tags.

---

## Part 1: what ships today, the Reading Desk

A single, self-contained HTML page served by the existing FastAPI app.

- **Route**: `GET /gui` (and `GET /` redirects to it). Source:
  `ocr_helper/gui.py` (`render_gui(lang)`), wired in `ocr_helper/api.py`.
- **Languages**: French and English. `GET /gui?lang=fr|en` picks one, a flag in
  the header toggles between them, and an unknown code falls back to the
  default (French). The strings live in the gettext catalogue under
  `ocr_helper/locales/`.
- **Run it**:
  ```bash
  pip install 'ocr-helper[api]'
  uvicorn ocr_helper.api:app --port 8000
  # open http://localhost:8000/gui
  ```

### 1. This machine

On load, the page asks `GET /plan` and shows the accelerator found, the local
reader it implies with its page cap, and the scan chain in order. A user sees
what will happen to a scan before handing one over.

### 2. Drop, preview, read

Drop or pick a PDF, PNG or JPEG. It is previewed in the page (a PDF in the
browser's own viewer, a picture as an image) and stays client-side until
**Read** is pressed. Then one `POST /read` carries it with the language, the
local reader (follow the hardware, force one, or none), the Mistral OCR switch
and an optional page cap. A counter shows the seconds elapsed: a local VLM on a
CPU takes minutes, and a silent page would look stuck.

### 3. What was read, and how

- One line: pages read, the engine that read them, the time; a note when the
  page cap truncated the document.
- **Engines tried**, folded: each engine, its time, whether it read the
  document or stepped aside.
- The Markdown twice, side by side: the source (copyable) and its rendering.
  The rendering is sanitised, because a document is untrusted input.
- **Copy** and **Download** (`<name>.md`).

### Stack (as shipped)

- Tailwind CSS (CDN), dark-mode peers, visible focus rings, reduced-motion guard.
- marked 12 + DOMPurify 3 (CDN).
- No server state: the page is a client of `/plan` and `/read`, nothing else.

---

## Part 2: roadmap (aspirational, not implemented)

- **Page-by-page view.** The scan on the left, the Markdown of that page on the
  right, scrolled together. Needs `/read` to return the Markdown per page.
- **Engine comparison.** Read the same document with two engines and diff the
  Markdown, which is how a candidate engine would be judged before it replaces
  one in the chain.
- **Batch drop.** Several documents at once, a table of results, one zip of
  Markdown files.

## Design principles

- The page never decides anything the library does not: it shows the plan and
  the result, both computed server-side.
- The cloud is an explicit, unchecked-by-default box whose label says the
  document leaves the machine.
- Engine names are shown as the wire spells them, in both languages.

## Non-goals

- Editing the Markdown in the page: use a real editor on the downloaded file.
- Accounts, history, storage: the server keeps nothing.
