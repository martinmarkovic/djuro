"""The endpoints of the Jarvis API.

Each endpoint validates what enters the backend with a model of
:mod:`jarvis.api.contracts` and answers with one. An endpoint raises the
error a request ends in; the handlers in :mod:`jarvis.api.app` turn it into
the body that every error shares.
"""

from fastapi import APIRouter

from jarvis.api.contracts import (
    ChatMessageIn,
    ChatRequest,
    ChatResponse,
    EngineAvailabilityModel,
    EngineEntry,
    EnginesResponse,
    EngineUsed,
)
from jarvis.chat import ChatService
from jarvis.engines.definitions import EngineDefinition
from jarvis.engines.registry import EngineRegistry, WiredEngine
from jarvis.engines.types import EngineAvailability
from jarvis.settings import Settings

_API_PREFIX = "/api/v1"
_ASSISTANT_ROLE = "assistant"


def create_router(
    settings: Settings, registry: EngineRegistry, chat_service: ChatService
) -> APIRouter:
    """Return the API's endpoints, using ``settings``, ``registry`` and
    ``chat_service``.

    ``chat_service`` must be the one service of the application: the queue
    of each engine lives in it, and a request must not get a service of its
    own.
    """
    router = APIRouter(prefix=_API_PREFIX)

    @router.get("/health")
    async def health() -> dict[str, str]:
        """Report that the process is serving, under the configured service name."""
        return {"status": "ok", "service": settings.app_name}

    @router.get("/engines")
    async def engines() -> EnginesResponse:
        """List the configured engines in file order, each with its probed
        availability."""
        probed = await registry.availability()
        listed: list[EngineEntry] = []
        for engine_id in registry.ids():
            engine = registry.get(engine_id)
            if engine is None:
                raise LookupError(
                    f"The registry lists engine {engine_id!r} "
                    f"but has no engine with that id"
                )
            listed.append(_engine_entry(engine, probed[engine_id]))
        return EnginesResponse(engines=listed)

    @router.post("/chat")
    async def chat(request: ChatRequest) -> ChatResponse:
        """Send a conversation to the engine it names and return the model's
        answer together with the engine that gave it."""
        outcome = await chat_service.chat(
            request.engine_id,
            [message.model_dump() for message in request.messages],
        )
        return ChatResponse(
            message=ChatMessageIn(role=_ASSISTANT_ROLE, content=outcome.text),
            engine=_engine_used(outcome.engine),
        )

    return router


def _engine_entry(
    engine: WiredEngine, availability: EngineAvailability
) -> EngineEntry:
    """Return one engine and its availability in the shape of the engine list."""
    definition = engine.definition
    return EngineEntry(
        id=definition.id,
        provider=definition.provider,
        model=definition.model,
        location=definition.location,
        availability=EngineAvailabilityModel(
            state=availability.state, detail=availability.detail
        ),
    )


def _engine_used(definition: EngineDefinition) -> EngineUsed:
    """Return the engine of a chat response: the registry entry of the
    adapter that was called."""
    return EngineUsed(
        id=definition.id,
        provider=definition.provider,
        model=definition.model,
        location=definition.location,
    )
