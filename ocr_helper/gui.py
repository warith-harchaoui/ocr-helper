"""
OCR Helper — single-page GUI ("Reading Desk").

This module holds nothing but the self-contained HTML document served by the
FastAPI app at ``GET /gui`` (see :mod:`ocr_helper.api`). It is deliberately
build-step-free: one string of HTML + Tailwind (via CDN) + vanilla JavaScript.
There is no bundler, no framework, no npm — the whole page is a static asset
the API returns verbatim.

Where the words live
--------------------
In the markup, in English. Each one is wrapped as ``{{_("…")}}`` in the HTML,
or listed in :data:`_JS_NAME_TO_SOURCE` for the script, and
:class:`os_helper.Catalog` translates it through the compiled ``gettext``
catalogues under ``locales/`` (``CODING.md`` 21.3).

English is the msgid, so it needs no catalogue and cannot fall out of sync with
one; a string the French catalogue has not caught up with renders as readable
English instead of as a key. The cost is the mirror image: rewording the
English here orphans its French entry, and gettext would quietly serve the
English. ``tests/test_gui_i18n.py`` exists to catch that — it hands every source
string to :meth:`os_helper.Catalog.problems`, so an orphaned translation is a
red build rather than a half-reverted page.

Engine names (``nemotron-parse``, ``paddleocr-vl``…) stay out of the catalogue
on purpose: they are the values the request carries and the names the result
reports, so the page shows the wire's spelling.

:func:`render_gui` resolves a language and returns the finished page.

What the page does
------------------
- Shows, on load, what this machine would do with a scan (``GET /plan``): the
  accelerator found, the local reader, the whole chain in order.
- Drop / pick a PDF, PNG or JPEG; it is previewed in the page (kept
  client-side until *Read* is pressed).
- Read it with ``POST /read``, the same endpoint the CLI's library call sits
  behind, with the language, the local reader, the cloud switch and a page cap.
- Show which engine read it, every engine tried with its time, and the
  Markdown twice: as source and rendered. Copy it or download it as ``.md``.

CDN libraries (no build step)
-----------------------------
- Tailwind CSS — utility styling.
- marked — Markdown to HTML for the rendered view.
- DOMPurify — sanitises that HTML: the Markdown comes from a document, and a
  document is untrusted input.

Author
------
Warith Harchaoui, Ph.D. — https://linkedin.com/in/warith-harchaoui/
"""

from __future__ import annotations

import functools
import html
import json
import re
from pathlib import Path

import os_helper as osh

# Inside the package, not beside it: a file one level up is not package data
# and does not travel in the wheel.
_LOCALES_DIR = Path(__file__).resolve().parent / "locales"

#: The gettext domain, and therefore each ``.mo`` file's stem.
_DOMAIN = "ocr_helper"

#: The language served when the request names one we cannot render.
_DEFAULT_LANGUAGE = "fr"


@functools.lru_cache(maxsize=1)
def _catalog() -> osh.Catalog:
    """Resolve the catalogue directory once, through the suite's shared loader."""
    return osh.Catalog.from_package(_LOCALES_DIR, _DOMAIN, default_language=_DEFAULT_LANGUAGE)


def supported_languages() -> tuple[str, ...]:
    """Language codes the GUI can render: English plus every compiled catalogue."""
    return _catalog().languages


def default_language() -> str:
    """The language an unknown or absent ``?lang=`` falls back to."""
    return _catalog().default_language


# The language toggle is computed, not translated. Its three parts all mean
# "the other language", which is data rather than copy.
#
#: Flag shown for a language — the flag of that language, not of the page.
_FLAGS: dict[str, str] = {"fr": "🇫🇷", "en": "🇬🇧"}

#: How each language names itself. Deliberately NOT translated: a French page
#: offering English says "English version" in English, which is what a reader
#: scanning for their own language actually looks for.
_ENDONYMS: dict[str, str] = {"fr": "Version française", "en": "English version"}


# The inline script's strings. The JS names are the contract between this
# module and the script below; the English beside each one is the msgid.
# Injected as JSON, which is the one encoding an apostrophe cannot break out
# of — and French copy is full of them.
_JS_NAME_TO_SOURCE: dict[str, str] = {
    "accelerator": "Accelerator: {vendor}",
    "localReader": "Local reader: {engine} (up to {pages} pages)",
    "noLocalReader": "No local reader on this machine",
    "planFailed": "Could not reach the server: {error}",
    "needFile": "Pick a PDF, PNG or JPEG first.",
    "reading": "Reading… {seconds} s",
    "readBy": "{read}/{pages} page(s) read by {engine} in {seconds} s",
    "readNothing": "No engine could read this document.",
    "truncated": "Only the first {read} pages were read.",
    "failed": "Reading failed: {error}",
    "engineOk": "read it",
    "engineSkipped": "stepped aside",
    "copied": "Markdown copied.",
}


#: One ``{{_("…")}}`` site in the template. Non-greedy and newline-free, so a
#: run of them on one line stays separate and an unterminated one is left
#: alone rather than swallowing the rest of the page.
_SOURCE_RE = re.compile(r'\{\{_\("(.*?)"\)\}\}')

_GUI_TEMPLATE: str = r"""<!doctype html>
<html lang="{{LANG}}" class="h-full">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{{_("OCR Helper — Reading Desk")}}</title>
  <!-- Tailwind via CDN: keeps the page a single self-contained file, no build. -->
  <script src="https://cdn.tailwindcss.com"></script>
  <!-- marked renders the Markdown; DOMPurify cleans it, since a document is untrusted input. -->
  <script src="https://cdn.jsdelivr.net/npm/marked@12.0.2/marked.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/dompurify@3.1.6/dist/purify.min.js"></script>
  <style>
    .md h1 { font-size: 1.5rem; font-weight: 700; margin: 1rem 0 .5rem; }
    .md h2 { font-size: 1.25rem; font-weight: 700; margin: 1rem 0 .5rem; }
    .md h3 { font-size: 1.1rem; font-weight: 600; margin: .75rem 0 .5rem; }
    .md p, .md ul, .md ol, .md table { margin: .5rem 0; }
    .md ul { list-style: disc; padding-left: 1.5rem; }
    .md ol { list-style: decimal; padding-left: 1.5rem; }
    .md table { border-collapse: collapse; }
    .md td, .md th { border: 1px solid #cbd5e1; padding: .25rem .5rem; }
    @media (prefers-reduced-motion: reduce) { * { transition: none !important; } }
  </style>
</head>
<body class="h-full bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100 font-sans">
  <header class="border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
    <div class="max-w-6xl mx-auto px-4 py-4 flex items-center justify-between gap-4">
      <div>
        <h1 class="text-xl font-semibold">{{_("OCR Helper — Reading Desk")}}</h1>
        <p class="text-sm text-slate-600 dark:text-slate-400">
          {{_("Read a PDF or a picture into Markdown with the best OCR this machine has.")}}
        </p>
      </div>
      <a href="{{LANG_HREF}}" aria-label="{{LANG_ARIA}}" title="{{LANG_ARIA}}"
         class="text-2xl rounded focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500">{{LANG_FLAG}}</a>
    </div>
  </header>

  <main class="max-w-6xl mx-auto px-4 py-6 grid gap-6 lg:grid-cols-[22rem_1fr]">
    <!-- Left column: what this machine does, and the reading form. -->
    <section class="space-y-6">
      <div class="rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
        <h2 class="font-semibold mb-2">{{_("This machine")}}</h2>
        <p id="plan-vendor" class="text-sm"></p>
        <p id="plan-local" class="text-sm"></p>
        <p class="text-sm mt-2 text-slate-600 dark:text-slate-400">{{_("A scan goes through, in order:")}}</p>
        <ol id="plan-chain" class="text-sm list-decimal pl-6 font-mono"></ol>
        <p class="text-xs mt-2 text-slate-500">{{_("A PDF that carries its own text is read directly, without OCR.")}}</p>
      </div>

      <form id="form" class="rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-4">
        <label id="drop" for="file"
               class="block rounded-lg border-2 border-dashed border-slate-300 dark:border-slate-700 p-6 text-center cursor-pointer focus-within:ring-2 focus-within:ring-sky-500">
          <span class="block font-medium">{{_("Drop a PDF, PNG or JPEG here")}}</span>
          <span class="block text-sm text-slate-500">{{_("or click to choose a file")}}</span>
          <span id="file-name" class="block text-sm mt-2 font-mono"></span>
          <input id="file" name="file" type="file" accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg" class="sr-only" />
        </label>

        <div class="grid grid-cols-2 gap-3">
          <label class="text-sm">{{_("Language")}}
            <select id="lang" class="mt-1 w-full rounded border border-slate-300 dark:border-slate-700 bg-transparent p-1">
              <option value="fr">fr</option><option value="en">en</option><option value="de">de</option>
              <option value="es">es</option><option value="it">it</option>
            </select>
          </label>
          <label class="text-sm">{{_("Page cap")}}
            <input id="max-pages" type="number" min="1" placeholder="{{_("all")}}"
                   class="mt-1 w-full rounded border border-slate-300 dark:border-slate-700 bg-transparent p-1" />
          </label>
        </div>

        <label class="block text-sm">{{_("Local reader")}}
          <select id="local" class="mt-1 w-full rounded border border-slate-300 dark:border-slate-700 bg-transparent p-1">
            <option value="auto">{{_("Follow the hardware")}}</option>
            <option value="nemotron-parse">nemotron-parse</option>
            <option value="paddleocr-vl">paddleocr-vl</option>
            <option value="off">{{_("None")}}</option>
          </select>
        </label>

        <label class="flex items-start gap-2 text-sm">
          <input id="cloud" type="checkbox" class="mt-1" />
          <span>{{_("Allow Mistral OCR (the document leaves this machine)")}}</span>
        </label>

        <button id="read" type="submit"
                class="w-full rounded bg-sky-600 hover:bg-sky-700 text-white font-medium py-2 focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-400">
          {{_("Read")}}
        </button>
        <p id="status" role="status" aria-live="polite" class="text-sm min-h-[1.25rem]"></p>
      </form>
    </section>

    <!-- Right column: the document, then what was read. -->
    <section class="space-y-6">
      <div class="rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4">
        <h2 class="font-semibold mb-2">{{_("Document")}}</h2>
        <div id="preview" class="text-sm text-slate-500">{{_("Nothing chosen yet.")}}</div>
      </div>

      <div id="result" class="hidden rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="font-semibold">{{_("Markdown")}}</h2>
          <div class="flex gap-2">
            <button id="copy" type="button" class="rounded border border-slate-300 dark:border-slate-700 px-3 py-1 text-sm focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500">{{_("Copy")}}</button>
            <button id="download" type="button" class="rounded border border-slate-300 dark:border-slate-700 px-3 py-1 text-sm focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500">{{_("Download")}}</button>
          </div>
        </div>
        <p id="summary" class="text-sm"></p>
        <details class="text-sm">
          <summary class="cursor-pointer">{{_("Engines tried")}}</summary>
          <ul id="tried" class="mt-2 space-y-1 font-mono"></ul>
        </details>
        <div class="grid gap-4 xl:grid-cols-2">
          <div>
            <h3 class="text-sm font-medium mb-1">{{_("Source")}}</h3>
            <textarea id="md-source" readonly aria-label="{{_("Markdown source")}}"
                      class="w-full h-96 rounded border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 p-2 font-mono text-xs"></textarea>
          </div>
          <div>
            <h3 class="text-sm font-medium mb-1">{{_("Rendered")}}</h3>
            <div id="md-rendered" class="md h-96 overflow-auto rounded border border-slate-300 dark:border-slate-700 p-3 text-sm"></div>
          </div>
        </div>
      </div>
    </section>
  </main>

  <script>
    const T = {{T_JSON}};
    // Fill "{name}" placeholders AFTER translation: an interpolated sentence matches no catalogue entry.
    const fmt = (s, vars) => s.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? vars[k] : m));
    const $ = (id) => document.getElementById(id);
    let chosen = null;
    let lastName = "document";

    async function showPlan() {
      try {
        const r = await fetch("/plan");
        const p = await r.json();
        $("plan-vendor").textContent = fmt(T.accelerator, { vendor: p.vendor || "?" });
        $("plan-local").textContent = p.local
          ? fmt(T.localReader, { engine: p.local, pages: p.local_max_pages })
          : T.noLocalReader;
        $("plan-chain").replaceChildren(...p.chain.map((e) => {
          const li = document.createElement("li");
          li.textContent = e;
          return li;
        }));
      } catch (err) {
        $("plan-vendor").textContent = fmt(T.planFailed, { error: err.message });
      }
    }

    function choose(file) {
      if (!file) return;
      chosen = file;
      lastName = file.name.replace(/\.[^.]+$/, "") || "document";
      $("file-name").textContent = file.name;
      const url = URL.createObjectURL(file);
      const box = $("preview");
      if (file.type === "application/pdf") {
        const frame = document.createElement("iframe");
        frame.src = url;
        frame.title = file.name;
        frame.className = "w-full h-96 rounded border border-slate-200 dark:border-slate-800";
        box.replaceChildren(frame);
      } else {
        const img = document.createElement("img");
        img.src = url;
        img.alt = file.name;
        img.className = "max-h-96 mx-auto";
        box.replaceChildren(img);
      }
    }

    $("file").addEventListener("change", (e) => choose(e.target.files[0]));
    const drop = $("drop");
    drop.addEventListener("dragover", (e) => { e.preventDefault(); drop.classList.add("border-sky-500"); });
    drop.addEventListener("dragleave", () => drop.classList.remove("border-sky-500"));
    drop.addEventListener("drop", (e) => {
      e.preventDefault();
      drop.classList.remove("border-sky-500");
      choose(e.dataTransfer.files[0]);
    });

    $("form").addEventListener("submit", async (e) => {
      e.preventDefault();
      const status = $("status");
      if (!chosen) { status.textContent = T.needFile; return; }
      const body = new FormData();
      body.append("file", chosen);
      body.append("lang", $("lang").value);
      body.append("local", $("local").value);
      body.append("cloud", $("cloud").checked ? "true" : "false");
      if ($("max-pages").value) body.append("max_pages", $("max-pages").value);

      const button = $("read");
      button.disabled = true;
      const t0 = performance.now();
      const seconds = () => ((performance.now() - t0) / 1000).toFixed(0);
      status.textContent = fmt(T.reading, { seconds: 0 });
      const tick = setInterval(() => { status.textContent = fmt(T.reading, { seconds: seconds() }); }, 1000);
      try {
        const r = await fetch("/read", { method: "POST", body });
        const res = await r.json();
        if (!r.ok) throw new Error(res.detail || r.status);
        show(res, seconds());
        status.textContent = "";
      } catch (err) {
        status.textContent = fmt(T.failed, { error: err.message });
      } finally {
        clearInterval(tick);
        button.disabled = false;
      }
    });

    function show(res, seconds) {
      $("result").classList.remove("hidden");
      let summary = res.method
        ? fmt(T.readBy, { read: res.read, pages: res.pages, engine: res.method, seconds })
        : T.readNothing;
      if (res.truncated) summary += " " + fmt(T.truncated, { read: res.read });
      $("summary").textContent = summary;
      $("tried").replaceChildren(...res.tried.map((t) => {
        const li = document.createElement("li");
        li.textContent = `${t.ok ? "✓" : "·"} ${t.engine} — ${t.seconds} s — ${t.ok ? T.engineOk : T.engineSkipped}`;
        return li;
      }));
      $("md-source").value = res.markdown;
      $("md-rendered").innerHTML = DOMPurify.sanitize(marked.parse(res.markdown));
    }

    $("copy").addEventListener("click", async () => {
      await navigator.clipboard.writeText($("md-source").value);
      $("status").textContent = T.copied;
    });
    $("download").addEventListener("click", () => {
      const blob = new Blob([$("md-source").value], { type: "text/markdown" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = lastName + ".md";
      a.click();
      URL.revokeObjectURL(a.href);
    });

    // The document language defaults to the page language.
    if ([...$("lang").options].some((o) => o.value === document.documentElement.lang)) {
      $("lang").value = document.documentElement.lang;
    }
    showPlan();
  </script>
</body>
</html>
"""


def render_gui(lang: str = "") -> str:
    """Render the single-page GUI in the requested language.

    Parameters
    ----------
    lang : str
        Two-letter language code. Anything without a compiled catalogue —
        including the empty string — falls back to :data:`_DEFAULT_LANGUAGE`,
        so an unknown ``?lang=`` never 500s.

    Returns
    -------
    str
        The complete HTML document for that language.

    Examples
    --------
    >>> "<!doctype html>" in render_gui("en")
    True
    >>> render_gui("tlh") == render_gui(default_language())
    True
    """
    cat = _catalog()
    resolved = cat.resolve(lang)
    translate = cat.translator_for(resolved).gettext

    # The other language, for the toggle: the next one round, so the flag is a
    # cycle rather than a dead end if a third catalogue ever lands.
    languages = cat.languages
    other = languages[(languages.index(resolved) + 1) % len(languages)]

    def _render_source(match: re.Match[str]) -> str:
        """Translate one ``{{_("…")}}`` site and escape it for HTML.

        Escaping is not optional: these land in attributes (placeholder,
        aria-label) as readily as in text nodes, and a French apostrophe in an
        attribute would close it early.
        """
        return html.escape(translate(match.group(1)), quote=True)

    page = _SOURCE_RE.sub(_render_source, _GUI_TEMPLATE)
    page = page.replace("{{LANG}}", html.escape(resolved, quote=True))
    page = page.replace("{{LANG_HREF}}", html.escape(f"/gui?lang={other}", quote=True))
    page = page.replace("{{LANG_FLAG}}", _FLAGS.get(other, other.upper()))
    page = page.replace("{{LANG_ARIA}}", html.escape(_ENDONYMS.get(other, other), quote=True))

    # The script's strings go in as JSON rather than as substituted text: it is
    # the encoding that cannot be broken out of by an apostrophe.
    table = {name: translate(source) for name, source in _JS_NAME_TO_SOURCE.items()}
    return page.replace("{{T_JSON}}", json.dumps(table, ensure_ascii=False))


def __getattr__(name: str) -> str:
    """Serve ``GUI_HTML`` on first access rather than building it at import.

    A module-level ``__getattr__`` only fires for names that are NOT otherwise
    defined, so the name is deliberately left unbound: building it eagerly
    would read the catalogue on every import, including in callers that never
    serve the GUI.
    """
    if name == "GUI_HTML":
        return render_gui()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
