"""Composition root of the Jarvis HTTP API.

The application is built from the settings file; the API modules import the
layers below them and nothing imports them.
"""

import logging
import time
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from jarvis.logging_setup import configure_logging
from jarvis.settings import load_settings

_logger = logging.getLogger(__name__)


class RequestLoggingMiddleware:
    """Log one record for each HTTP request that passes through the application.

    The record carries ``method``, ``path`` and ``duration_ms``, and as
    ``status_code`` the status of the response the application sent. A request
    whose processing raised before any response started is logged with the
    status 500 that the enclosing error handler answers with; the exception
    itself is not caught here.
    """

    def __init__(self, app: ASGIApp) -> None:
        """Wrap the ASGI application ``app``."""
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Handle one ASGI scope, and log it when it is an HTTP request."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        started = time.perf_counter()
        status_code = 500

        async def send_noting_status(message: Message) -> None:
            """Send ``message``, and remember the status when the response starts."""
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, send_noting_status)
        finally:
            _log_request(scope, status_code, time.perf_counter() - started)


def _log_request(scope: Scope, status_code: int, elapsed_seconds: float) -> None:
    """Write the record of one handled HTTP request.

    The record carries ``method``, ``path``, ``status_code`` and ``duration_ms``,
    the time the application took in milliseconds, rounded to three decimals.
    """
    method = scope["method"]
    path = scope["path"]
    duration_ms = round(elapsed_seconds * 1000, 3)
    _logger.info(
        "request method=%s path=%s status_code=%s duration_ms=%s",
        method,
        path,
        status_code,
        duration_ms,
        extra={
            "method": method,
            "path": path,
            "status_code": status_code,
            "duration_ms": duration_ms,
        },
    )


def _logging_level_from(name: str) -> int:
    """Return the numeric logging level for a level name such as ``"INFO"``.

    Raise :class:`ValueError` for a name that :mod:`logging` does not know. The
    settings accept only known names, so this guards the boundary.
    """
    level = logging.getLevelName(name)
    if not isinstance(level, int):
        raise ValueError(f"Unknown logging level name {name!r}")
    return level


def create_app(settings_path: Path) -> FastAPI:
    """Create the backend application configured by the TOML file at ``settings_path``.

    Raise :class:`~jarvis.settings.SettingsError` when the file cannot be read
    or holds an invalid value; no application is then created. Logging writes
    one JSON line per record at the configured ``log_level``, and the creation
    of the application is reported by one ``startup`` record. The interactive
    documentation pages are off and the schema stays at ``/openapi.json``.
    """
    settings = load_settings(settings_path)
    configure_logging(_logging_level_from(settings.log_level))
    app = FastAPI(
        title="Jarvis backend",
        docs_url=None,
        redoc_url=None,
        openapi_url="/openapi.json",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestLoggingMiddleware)

    @app.get("/api/v1/health")
    async def health() -> dict[str, str]:
        """Report that the process is serving, under the configured service name."""
        return {"status": "ok", "service": settings.app_name}

    _logger.info(
        "startup service=%s",
        settings.app_name,
        extra={"event": "startup", "service": settings.app_name},
    )
    return app
