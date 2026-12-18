
import os

# Restrict newly created local files and directories.
if os.name == "posix":
    os.umask(0o077)

# Privacy-first runtime configuration
os.environ["ANONYMIZED_TELEMETRY"] = "False"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

from app.core.config import settings

# Require encrypted storage in macOS desktop mode.
if os.environ.get("NOVA_DESKTOP_MODE") == "1":
    import sys

    if sys.platform == "darwin":
        if os.environ.get("NOVA_VAULT_ACTIVE") != "1":
            raise RuntimeError("Encrypted storage is required.")

        data_path = settings.rag_data_dir
        mount_path = data_path.parent

        from pathlib import Path

        expected_path = (
            Path.home()
            / "Library"
            / "Application Support"
            / (
                "Nova-Desktop-Vault"
                if os.environ.get("NOVA_PACKAGED_MODE") == "1"
                else "Nova-Vault"
            )
            / "mounted"
            / "data"
        )

        if (
            data_path != expected_path
            or data_path.is_symlink()
            or mount_path.is_symlink()
            or not data_path.is_dir()
        ):
            raise RuntimeError("Invalid encrypted storage path.")

        if settings.ollama_url != "http://127.0.0.1:11435":
            raise RuntimeError("Invalid desktop AI runtime endpoint.")

        if not os.path.ismount(mount_path):
            raise RuntimeError("Encrypted volume is not mounted.")

    from app.core.storage_security import harden_local_storage

    if os.name == "posix":
        harden_local_storage(settings.rag_data_dir)

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes.chat import router as chat_router
from app.api.routes.health import router as health_router
from app.api.routes.hello import router as hello_router
from app.api.routes.memory import router as memory_router
from app.api.routes.speech import router as speech_router
from app.api.routes.documents import router as documents_router

from app.core.logging import logger
from app.api.routes import rag
from app.api.routes import actions

desktop_mode = os.environ.get("NOVA_DESKTOP_MODE") == "1"

app = FastAPI(
    title=settings.app_name,
    debug=False if desktop_mode else settings.debug,
    docs_url=None if desktop_mode else "/docs",
    redoc_url=None if desktop_mode else "/redoc",
    openapi_url=None if desktop_mode else "/openapi.json",
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request validation error handler
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    errors = []

    for error in exc.errors():
        errors.append({
            "location": list(error.get("loc", [])),
            "message": error.get("msg", "Invalid input"),
            "type": error.get("type", "validation_error"),
        })

    logger.warning(
        "Request validation failed: %s error(s)",
        len(errors),
    )

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "message": "Validation failed",
            "error": {
                "details": errors,
            },
        },
    )


# Unexpected application error handler
@app.exception_handler(Exception)
async def unhandled_exception_handler(
    request: Request,
    exc: Exception,
):
    logger.error(
        "Unhandled application error: %s",
        type(exc).__name__,
    )

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "success": False,
            "message": "Internal server error",
            "error": {
                "details": "An unexpected local processing error occurred.",
            },
        },
    )


# Register API routes
app.include_router(health_router)
app.include_router(hello_router)
app.include_router(chat_router)
app.include_router(speech_router)
app.include_router(memory_router)
app.include_router(documents_router)
app.include_router(rag.router)
app.include_router(actions.router)


# Root endpoint
@app.get("/")
def root():
    return {
        "success": True,
        "message": "Nova backend ready",
        "data": {
            "status": "ok",
        },
    }


# Production desktop interface
from app.core.desktop_ui import configure_desktop_ui

configure_desktop_ui(app)


# Local hardware detection
from app.api.routes.system import router as system_router

app.include_router(system_router)


# Persistent local conversation history
from app.api.routes.conversations import router as conversations_router

app.include_router(conversations_router)


# Authenticate all desktop backend requests
from app.core.backend_auth import configure_backend_auth

configure_backend_auth(app)


# Privacy and security diagnostics
from app.api.routes.privacy import router as privacy_router

app.include_router(privacy_router)
