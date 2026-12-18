import logging
import os
import secrets

from fastapi import Request
from fastapi.responses import JSONResponse


logger = logging.getLogger("nova.backend.auth")


def configure_backend_auth(app):
    desktop_mode = os.environ.get("NOVA_DESKTOP_MODE") == "1"

    if not desktop_mode:
        return

    token = os.environ.get("NOVA_BACKEND_TOKEN", "")

    if len(token) != 64:
        raise RuntimeError(
            "Desktop backend authentication is not configured."
        )

    expected = token.encode("utf-8")

    @app.middleware("http")
    async def authenticate_backend(request: Request, call_next):
        host = request.headers.get("host", "")
        origin = request.headers.get("origin")

        if host != "127.0.0.1:8000":
            logger.warning(
                "Backend request rejected: reason=invalid_host method=%s path=%r",
                request.method,
                request.url.path,
            )
            return JSONResponse(
                status_code=403,
                content={"success": False, "message": "Invalid host"},
            )

        if origin not in (None, "http://127.0.0.1:8000"):
            logger.warning(
                "Backend request rejected: reason=invalid_origin method=%s path=%r",
                request.method,
                request.url.path,
            )
            return JSONResponse(
                status_code=403,
                content={"success": False, "message": "Invalid origin"},
            )

        supplied = request.headers.get(
            "X-Nova-Backend-Token", ""
        ).encode("utf-8")

        if not secrets.compare_digest(supplied, expected):
            logger.warning(
                "Backend request rejected: reason=invalid_token method=%s path=%r",
                request.method,
                request.url.path,
            )
            return JSONResponse(
                status_code=401,
                content={
                    "success": False,
                    "message": "Unauthorized local request",
                },
                headers={"Cache-Control": "no-store"},
            )

        response = await call_next(request)

        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"

        return response
