import os

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles


def configure_desktop_ui(app: FastAPI) -> None:
    """Serve the compiled NOVA frontend locally."""

    if os.environ.get("NOVA_DESKTOP_MODE") != "1":
        return

    configured_path = os.environ.get(
        "NOVA_FRONTEND_DIR"
    )

    if not configured_path:
        raise RuntimeError(
            "NOVA_FRONTEND_DIR is not configured."
        )

    frontend_dir = Path(
        configured_path
    ).resolve()

    index_file = frontend_dir / "index.html"
    assets_dir = frontend_dir / "assets"

    if not index_file.is_file():
        raise RuntimeError(
            "NOVA frontend build was not found."
        )

    if not assets_dir.is_dir():
        raise RuntimeError(
            "NOVA frontend assets were not found."
        )

    app.mount(
        "/assets",
        StaticFiles(directory=str(assets_dir)),
        name="desktop-assets",
    )

    @app.get(
        "/desktop",
        include_in_schema=False,
    )
    async def desktop_home():
        return FileResponse(
            index_file,
            headers={
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": (
                    "default-src 'self'; "
                    "script-src 'self'; "
                    "style-src 'self' 'unsafe-inline'; "
                    "img-src 'self' data: blob:; "
                    "font-src 'self'; "
                    "connect-src 'self'; "
                    "media-src 'self' blob:; "
                    "object-src 'none'; "
                    "base-uri 'none'; "
                    "frame-ancestors 'none'; "
                    "form-action 'self';"
                ),
            },
        )
