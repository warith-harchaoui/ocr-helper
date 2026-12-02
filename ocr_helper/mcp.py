"""
OCR Helper: Model Context Protocol (MCP) surface.

A thin adapter that exposes the FastAPI app from :mod:`ocr_helper.api` as MCP
tools, so any MCP-aware host (an agent runtime, an IDE integration, a custom
shell) can read a PDF or a picture into Markdown, and ask which engines this
machine would use, as first-class tools. Uses `fastapi-mcp`
(https://github.com/tadata-org/fastapi_mcp): one wrapper publishes the whole
existing HTTP surface, so the routes are never duplicated.

Install the extra to pull in ``fastapi-mcp``::

    pip install "ocr-helper[mcp]"

Then run the server (HTTP API + MCP endpoint at ``/mcp``)::

    ocr-helper-mcp                 # console entry point
    python -m ocr_helper.mcp       # equivalent

Author
------
Warith Harchaoui, Ph.D. — https://linkedin.com/in/warith-harchaoui/
"""

from __future__ import annotations

try:
    from fastapi_mcp import FastApiMCP
except ImportError as exc:  # pragma: no cover - exercised only without the extra
    raise ImportError(
        'The MCP surface needs the [mcp] extra: pip install "ocr-helper[mcp]"'
    ) from exc

# Reuse the exact same FastAPI app: MCP is a thin wrapper on top, no new routes.
from ocr_helper.api import app

# Publish the HTTP endpoints (read / plan / health) as MCP tools.
mcp = FastApiMCP(
    app,
    name="ocr-helper",
    description=(
        "ocr-helper MCP tools: read a PDF or a picture into Markdown with the best OCR "
        "this machine has (Kreuzberg text layer, Nemotron Parse on NVIDIA, PaddleOCR-VL on "
        "Apple Silicon, classic PaddleOCR anywhere; Mistral OCR only on request), and show "
        "which engines a scan would go through."
    ),
)
# Newer fastapi-mcp splits mount() into transport-specific mount_http(); fall back to
# the legacy mount() so a range of fastapi-mcp versions keeps working.
if hasattr(mcp, "mount_http"):
    mcp.mount_http()
else:  # pragma: no cover - legacy fastapi-mcp
    mcp.mount()


def main(argv: list[str] | None = None) -> None:
    """Console entry point (``ocr-helper-mcp``): serve the API + MCP endpoint.

    Boots the FastAPI app (now serving both the plain HTTP routes and the
    ``/mcp`` MCP endpoint) with uvicorn in a single worker. Local-first: binds
    to loopback by default (override with ``--host`` / ``--port`` or
    ``OCR_HELPER_HOST`` / ``OCR_HELPER_PORT``). A click command, so ``--help``
    answers instead of starting the server.
    """
    import click

    @click.command(context_settings={"help_option_names": ["-h", "--help"]})
    @click.option("--host", envvar="OCR_HELPER_HOST", default="127.0.0.1", show_default=True)
    @click.option("--port", envvar="OCR_HELPER_PORT", default=8017, type=int, show_default=True)
    def serve(host: str, port: int) -> None:
        """Serve the ocr-helper HTTP API with its MCP endpoint at /mcp."""
        import uvicorn

        click.echo(f"OCR Helper API + MCP -> http://{host}:{port}  (MCP at /mcp)")
        uvicorn.run(app, host=host, port=port, workers=1)

    serve.main(args=argv, prog_name="ocr-helper-mcp")


if __name__ == "__main__":  # pragma: no cover
    main()
