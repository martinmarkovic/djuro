"""Composition root of the Jarvis HTTP API.

The application is built from the settings file and from the engine
definitions that it names; the API modules import the layers below them and
nothing imports them. This is the only module that builds the concrete
provider adapter.
"""

import contextlib
import logging
import time
from collections.abc import AsyncIterator
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from jarvis.engines.definitions import EngineDefinition, load_engine_definitions
from jarvis.engines.openai_compatible import OpenAICompatibleEngine
from jarvis.engines.registry import EngineRegistry, WiredEngine
from jarvis.engines.types import ChatEngine, EngineAvailability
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
    are off and the schema stays at ``/openapi.json``. When the application
    stops, the adapters of its engines are closed, through ``aclose`` of the
    registry when the registry has one.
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

    @app.get("/api/v1/health")
    async def health() -> dict[str, str]:
        """Report that the process is serving, under the configured service name."""
        return {"status": "ok", "service": settings.app_name}

    @app.get("/api/v1/engines")
    async def engines() -> dict[str, list[dict[str, object]]]:
        """List the configured engines in file order, each with its probed
        availability."""
        probed = await registry.availability()
        listed: list[dict[str, object]] = []
        for engine_id in registry.ids():
            engine = registry.get(engine_id)
            if engine is None:
                raise LookupError(
                    f"The registry lists engine {engine_id!r} "
                    f"but has no engine with that id"
                )
            listed.append(_engine_entry(engine, probed[engine_id]))
        return {"engines": listed}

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


def _engine_entry(
    engine: WiredEngine, availability: EngineAvailability
) -> dict[str, object]:
    """Return one engine and its availability in the shape of the engine list."""
    definition = engine.definition
    return {
        "id": definition.id,
        "provider": definition.provider,
        "model": definition.model,
        "location": definition.location,
        "availability": {
            "state": availability.state,
            "detail": availability.detail,
        },
    }
