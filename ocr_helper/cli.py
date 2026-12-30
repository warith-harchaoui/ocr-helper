"""
OCR Helper — the ``ocr-helper`` command line.

The single command-line surface of the package, implemented with
:mod:`click` so shell completion, colored ``--help`` and nested groups come
for free.

Subcommands
-----------
- ``read`` — read a PDF, PNG or JPEG into Markdown
- ``plan`` — show the accelerator found and the engines a scan would go
  through, without reading anything

Design notes
------------
- ``read`` takes its document as a positional argument: it takes one path
  only, so there is no order to get backwards.
- The Markdown goes to stdout (or ``--output``) and the one-line report of
  which engine read it goes to stderr, so ``ocr-helper read scan.pdf > scan.md``
  keeps a pure Markdown file.
- A library exception is caught by :func:`main` and printed as one clean
  ``Error: ...`` line + exit 1; click only handles its own exceptions.

Usage Example
-------------
>>> #   ocr-helper plan
>>> #   ocr-helper read scan.pdf --output scan.md --lang fr
>>> #   ocr-helper read photo.jpg --cloud --json

Author
------
Warith Harchaoui, Ph.D. — https://linkedin.com/in/warith-harchaoui/
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

import click
import os_helper as osh

# The library functions — one source of truth, shared with the HTTP surface.
from . import LOCAL_ENGINES, plan, read_document

# ---------------------------------------------------------------------------
# Top-level group
# ---------------------------------------------------------------------------


@click.group(
    epilog="⭐️ on GitHub: https://github.com/warith-harchaoui/ocr-helper",
    context_settings={"help_option_names": ["-h", "--help"], "max_content_width": 100},
)
# ``-V`` beside ``--version``: ``-v`` is --verbose. The version string comes
# from the installed distribution metadata — the package exposes no
# ``__version__``.
@click.version_option(None, "-V", "--version", package_name="ocr-helper", prog_name="ocr-helper")
@click.option("-v", "--verbose", is_flag=True, help="Log each engine tried.")
def cli(verbose: bool) -> None:
    """OCR Helper — read PDFs and pictures into Markdown with the best OCR this machine has."""
    # The entry point configures logging; the library only declares loggers.
    # stderr, never stdout: stdout carries the Markdown or the JSON alone.
    # ``live_stream`` follows a stream swapped after this call (a test runner).
    osh.init_logging(
        level=logging.INFO if verbose else logging.WARNING,
        stdout=False,
        log_format="%(levelname)s %(name)s: %(message)s",
        live_stream=True,
    )


_LOCAL = click.Choice(["auto", "off", *LOCAL_ENGINES])


# ---------------------------------------------------------------------------
# plan
# ---------------------------------------------------------------------------


@cli.command("plan")
@click.option(
    "--local",
    type=_LOCAL,
    default="auto",
    show_default=True,
    help="Local reader: follow the hardware, none, or force one.",
)
@click.option("--cloud", is_flag=True, help="Include Mistral OCR in the chain.")
def plan_cmd(local: str, cloud: bool) -> None:
    """Show the accelerator found and the engines a scan would go through."""
    p = plan(local=local, cloud=cloud)
    click.echo(f"accelerator: {p['vendor'] or 'not probed'}")
    if p["local"]:
        click.echo(f"local reader: {p['local']} (up to {p['local_max_pages']} pages)")
    else:
        click.echo("local reader: none")
    click.echo("scan chain: " + " -> ".join(p["chain"]))


# ---------------------------------------------------------------------------
# read
# ---------------------------------------------------------------------------


@cli.command("read")
@click.argument("source", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option(
    "-o",
    "--output",
    type=click.Path(dir_okay=False, path_type=Path),
    help="Write the Markdown here (stdout otherwise).",
)
@click.option(
    "--lang", default="en", show_default=True, help="Two-letter language, for the classic OCR."
)
@click.option("--max-pages", type=int, default=None, help="Read only the first N pages.")
@click.option(
    "--local",
    type=_LOCAL,
    default="auto",
    show_default=True,
    help="Local reader: follow the hardware, none, or force one.",
)
@click.option(
    "--local-max-pages", type=int, default=None, help="Skip the local reader above N pages."
)
@click.option(
    "--cloud",
    is_flag=True,
    help="Allow Mistral OCR (MISTRAL_API_KEY); the document leaves this machine.",
)
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    help="Print the whole result as JSON (method, pages, engines tried).",
)
def read_cmd(
    source: Path,
    output: Path | None,
    lang: str,
    max_pages: int | None,
    local: str,
    local_max_pages: int | None,
    cloud: bool,
    as_json: bool,
) -> None:
    """Read SOURCE (PDF, PNG or JPEG) into Markdown."""
    res = read_document(
        source,
        lang=lang,
        max_pages=max_pages,
        local=local,
        cloud=cloud,
        local_max_pages=local_max_pages,
    )
    if output:
        output.write_text(res["markdown"], encoding="utf-8")
    if as_json:
        click.echo(json.dumps(res, ensure_ascii=False, indent=2))
    elif not output:
        click.echo(res["markdown"], nl=False)
    # Where it came from goes to stderr, so stdout stays pure Markdown for a pipe.
    method = res["method"] or "nothing"
    click.echo(f"{res['name']}: {res['read']}/{res['pages']} page(s) read by {method}", err=True)
    if res["method"] is None:
        sys.exit(1)


def main() -> None:
    """Console entry point (``ocr-helper``).

    Click's own error handling only special-cases ``ClickException`` /
    ``Abort``; a plain library exception (a ``ValueError`` for a file that is
    not a PDF, PNG or JPEG, say) would otherwise propagate as a raw Python
    traceback. This wraps the whole invocation and translates that case into
    a one-line stderr message + exit 1 — click's own control flow (usage
    errors, ``--help``, an explicit ``sys.exit``) raises ``SystemExit``, a
    ``BaseException`` this does not catch, so it passes through untouched.
    """
    # A redirected cp1252 console has no ⭐️ for the help's last line.
    osh.console_never_refuses_a_character()
    try:
        cli(prog_name="ocr-helper")
    except Exception as err:  # noqa: BLE001 — last resort: see docstring
        click.echo(f"Error: {err}", err=True)
        sys.exit(1)


if __name__ == "__main__":  # pragma: no cover
    main()
