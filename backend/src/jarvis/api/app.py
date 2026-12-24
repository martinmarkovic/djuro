"""Composition root of the Jarvis HTTP API.

The application is built from the settings file and from the engine
definitions that it names; the API modules import the layers below them and
nothing imports them. This is the only module that builds the concrete
provider adapter.

The endpoints come from :func:`jarvis.api.routes.create_router`. An error
that a request ends in is turned here into the body that every error
shares: ``{"error": {"code": ..., "message": ...}}``.
"""

import contextlib
import logging
import time
from collections.abc import AsyncIterator
from pathlib import Path

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from jarvis.api.routes import create_router
from jarvis.chat import ChatService, EngineNotFoundError
from jarvis.engines.definitions import EngineDefinition, load_engine_definitions
from jarvis.engines.openai_compatible import OpenAICompatibleEngine
from jarvis.engines.registry import EngineRegistry
from jarvis.engines.types import ChatEngine, EngineUnavailableError, ProviderError
from jarvis.logging_setup import configure_logging
from jarvis.settings import Settings, load_settings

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


def create_app(settings_path: Path, registry: EngineRegistry | None = None) -> FastAPI:
    """Create the backend application configured by the TOML file at ``settings_path``.

    Raise :class:`~jarvis.settings.SettingsError` when the file cannot be
    read or holds an invalid value; no application is then created. Unless
    ``registry`` is given, the engines are loaded from the ``engines_file``
    that the settings name, which stops the creation with
    :class:`~jarvis.engines.definitions.EngineConfigError` when the file is
    missing or invalid. Logging writes one JSON line per record at the
    configured ``log_level``, and the creation of the application is
    reported by one ``startup`` record. The interactive documentation pages
    are off and the schema stays at ``/openapi.json``. The endpoints are
    those of :func:`jarvis.api.routes.create_router`; an error a request
    ends in is answered with the body that every error shares. When the
    application stops, the adapters of its engines are closed, through
    ``aclose`` of the registry when the registry has one.
    """
    settings = load_settings(settings_path)
    configure_logging(_logging_level_from(settings.log_level))
    if registry is None:
        registry = _registry_from(settings, settings_path.parent)

    @contextlib.asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        """Close the adapters of the engines when the application stops."""
        yield
        aclose = getattr(registry, "aclose", None)
        if aclose is not None:
            await aclose()

    app = FastAPI(
        title="Jarvis backend",
        docs_url=None,
        redoc_url=None,
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestLoggingMiddleware)
    _add_error_handlers(app)
    app.include_router(create_router(settings, registry, ChatService(registry)))

    _logger.info(
        "startup service=%s",
        settings.app_name,
        extra={"event": "startup", "service": settings.app_name},
    )
    return app


def _registry_from(settings: Settings, settings_dir: Path) -> EngineRegistry:
    """Build the engine registry that the files named in ``settings`` declare.

    ``engines_file`` and ``env_file`` are read from ``settings_dir``, the
    directory of the settings file, unless they name an absolute path. Raise
    :class:`~jarvis.engines.definitions.EngineConfigError` when the engine
    definitions cannot be read or hold an invalid value.
    """
    engines_file = settings_dir / settings.engines_file
    env_file = settings_dir / settings.env_file
    definitions = load_engine_definitions(engines_file, env_file)
    return EngineRegistry.from_definitions(
        definitions, env_file, build_adapter=_build_adapter
    )


def _build_adapter(definition: EngineDefinition, api_key: str | None) -> ChatEngine:
    """Build the OpenAI-compatible adapter for ``definition``, the only adapter
    there is."""
    return OpenAICompatibleEngine(definition, api_key=api_key)


def _add_error_handlers(app: FastAPI) -> None:
    """Make ``app`` answer each error a request can end in with its status and
    error code.

    | Status | Code | Error |
    | --- | --- | --- |
    | 404 | ``engine_not_found`` | :class:`~jarvis.chat.EngineNotFoundError` |
    | 422 | ``invalid_request`` | :class:`RequestValidationError` |
    | 503 | ``engine_unavailable`` | :class:`EngineUnavailableError` |
    | 502 | ``provider_error`` | :class:`ProviderError` |
    | 500 | ``internal_error`` | any other exception |

    An error that no handler names is answered by the 500 handler, because
    it is registered for :class:`Exception` itself.
    """
    app.add_exception_handler(RequestValidationError, _invalid_request_handler)
    app.add_exception_handler(EngineNotFoundError, _engine_not_found_handler)
    app.add_exception_handler(EngineUnavailableError, _engine_unavailable_handler)
    app.add_exception_handler(ProviderError, _provider_error_handler)
    app.add_exception_handler(Exception, _internal_error_handler)


def _error_response(status_code: int, code: str, message: str) -> JSONResponse:
    """Return an error response whose body holds ``code`` and ``message``
    under ``error``, the shape of every error of the API."""
    content = {"error": {"code": code, "message": message}}
    return JSONResponse(status_code=status_code, content=content)


def _invalid_request_handler(
    request: Request, error: RequestValidationError
) -> JSONResponse:
    """Answer a request whose body failed validation."""
    return _error_response(422, "invalid_request", _invalid_request_message(error))


def _engine_not_found_handler(
    request: Request, error: EngineNotFoundError
) -> JSONResponse:
    """Answer a chat that names an engine that is not configured."""
    return _error_response(404, "engine_not_found", str(error))


def _engine_unavailable_handler(
    request: Request, error: EngineUnavailableError
) -> JSONResponse:
    """Answer a chat to an engine that cannot be used now; the message says
    why, as the availability probe reported it."""
    return _error_response(503, "engine_unavailable", str(error))


def _provider_error_handler(request: Request, error: ProviderError) -> JSONResponse:
    """Answer a chat whose provider answered with an error or with no usable
    text; the message is the adapter's."""
    return _error_response(502, "provider_error", str(error))


def _internal_error_handler(request: Request, error: Exception) -> JSONResponse:
    """Answer an unexpected fault.

    The body says only that a fault happened. The fault itself, with its
    traceback, is written to the log by this handler. The record carries no
    ``method`` and no ``path`` attribute: those identify a request record.
    """
    _logger.error(
        "internal_error method=%s path=%s",
        request.method,
        request.url.path,
        exc_info=error,
        extra={"event": "internal_error"},
    )
    return _error_response(
        500, "internal_error", "An unexpected error ended the request"
    )


def _invalid_request_message(error: RequestValidationError) -> str:
    """Say what is wrong with a request body, naming each faulty field.

    The message repeats nothing of the body's content: it names a field and
    the rule it broke.
    """
    faults = []
    for fault in error.errors():
        where = ".".join(str(part) for part in fault["loc"])
        faults.append(f"{where}: {fault['msg']}")
    return "The request is invalid. " + "; ".join(faults)
