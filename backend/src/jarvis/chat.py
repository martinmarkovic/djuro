"""The chat service: the path from a chat request to one engine's adapter.

The service resolves the engine a request names, asks that engine whether
it can be used now and, when it can, sends the conversation to its adapter.
The requests to one engine run one at a time, so a model is never asked to
answer twice at once. Requests to different engines do not wait for each
other.

The service knows no provider. It uses an engine only through the
:class:`~jarvis.engines.types.ChatEngine` contract of its adapter, and it
reports as the answering engine the registry entry of the adapter it
called, never anything the model's text says.
"""

import asyncio
import logging
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from jarvis.engines.definitions import EngineDefinition
from jarvis.engines.registry import EngineRegistry, WiredEngine
from jarvis.engines.types import (
    EngineAvailability,
    EngineUnavailableError,
    ProviderError,
)

_logger = logging.getLogger(__name__)
_AVAILABLE = "available"


class EngineNotFoundError(Exception):
    """Raised when no configured engine has the id a request names."""


@dataclass(frozen=True)
class ChatOutcome:
    """What one chat call produced: the model's text and the engine that
    answered.

    ``engine`` is the definition of the registry entry whose adapter was
    called.
    """

    text: str
    engine: EngineDefinition


class ChatService:
    """Answer chat requests through the adapters of a registry's engines.

    One service serves one registry for as long as the application runs:
    the queue of each engine lives in the service.
    """

    def __init__(self, registry: EngineRegistry) -> None:
        """Serve the engines of ``registry``."""
        self._registry = registry
        self._locks: dict[tuple[asyncio.AbstractEventLoop, str], asyncio.Lock] = {}

    async def chat(
        self, engine_id: str | None, messages: Sequence[Mapping[str, str]]
    ) -> ChatOutcome:
        """Send ``messages`` to one engine and return what it answered.

        ``engine_id`` names the engine to use. ``None`` selects the first
        available engine, in the order of the registry. Raise
        :class:`EngineNotFoundError` when no engine has the id, and
        :class:`EngineUnavailableError` when the engine cannot be used now.
        Whatever the adapter raises is raised unchanged.
        """
        started = time.perf_counter()
        engine_id_of_outcome = engine_id
        try:
            engine = await self._resolve(engine_id)
            engine_id_of_outcome = engine.definition.id
            async with self._lock_for(engine):
                result = await engine.adapter.chat(messages)
                text = result.text
        except Exception as error:
            _log_outcome(engine_id_of_outcome, time.perf_counter() - started, error)
            raise
        _log_outcome(engine_id_of_outcome, time.perf_counter() - started, None)
        return ChatOutcome(text=text, engine=engine.definition)

    async def _resolve(self, engine_id: str | None) -> WiredEngine:
        """Return the engine that answers a request for ``engine_id``.

        An engine that is named is asked whether it can be used now.
        ``None`` selects the first engine that answers that it can, in the
        order of the registry. Raise :class:`EngineNotFoundError` when no
        engine has the id and :class:`EngineUnavailableError` when the
        engine, or every engine, cannot be used now.
        """
        if engine_id is None:
            return await self._first_available()
        engine = self._registry.get(engine_id)
        if engine is None:
            raise EngineNotFoundError(
                f"No engine is configured with the id {engine_id!r}"
            )
        availability = await engine.adapter.check_availability()
        if availability.state != _AVAILABLE:
            raise EngineUnavailableError(
                availability.detail or f"Engine {engine_id!r} is {availability.state}"
            )
        return engine

    async def _first_available(self) -> WiredEngine:
        """Return the first engine that can be used now, in registry order.

        Every engine is probed once, all at once, through the registry.
        Raise :class:`EngineUnavailableError` when none can be used; the
        message then names the reason for each.
        """
        probed = await self._registry.availability()
        for candidate_id in self._registry.ids():
            availability = probed.get(candidate_id)
            if availability is None or availability.state != _AVAILABLE:
                continue
            engine = self._registry.get(candidate_id)
            if engine is None:
                raise LookupError(
                    f"The registry lists engine {candidate_id!r} "
                    f"but has no engine with that id"
                )
            return engine
        raise EngineUnavailableError(_none_usable_in(probed))

    def _lock_for(self, engine: WiredEngine) -> asyncio.Lock:
        """Return the lock that makes the requests to one engine run one at
        a time.

        A lock belongs to the event loop it is first used in, so an engine
        has one lock per loop the service runs in. The application runs in
        one loop; a test client can start a new loop for each request.
        """
        key = (asyncio.get_running_loop(), engine.definition.id)
        lock = self._locks.get(key)
        if lock is None:
            lock = asyncio.Lock()
            self._locks[key] = lock
        return lock


def _none_usable_in(probed: Mapping[str, EngineAvailability]) -> str:
    """Return the message for a request that no engine can answer, naming the
    reason for each probed engine."""
    if not probed:
        return "No engine is configured"
    reasons = ", ".join(
        f"{engine_id} ({availability.detail or availability.state})"
        for engine_id, availability in probed.items()
    )
    return f"No engine is available: {reasons}"


def _log_outcome(
    engine_id: str | None, elapsed_seconds: float, error: BaseException | None
) -> None:
    """Write one record for how a chat call ended.

    The record carries ``engine``, the id of the engine the call went to,
    ``outcome``, ``reason`` and ``duration_ms``, the time the call took in
    milliseconds, rounded to three decimals. Nothing of the conversation is
    written. A call that ended in an unexpected exception names only the
    class of the exception here; the API layer writes the exception itself
    with its traceback.
    """
    duration_ms = round(elapsed_seconds * 1000, 3)
    reason = "-"
    if error is None:
        outcome = "answered"
        level = logging.INFO
    elif isinstance(error, EngineNotFoundError):
        outcome = "engine_not_found"
        reason = str(error)
        level = logging.WARNING
    elif isinstance(error, EngineUnavailableError):
        outcome = "engine_unavailable"
        reason = str(error)
        level = logging.WARNING
    elif isinstance(error, ProviderError):
        outcome = "provider_error"
        reason = str(error)
        level = logging.WARNING
    else:
        outcome = "internal_error"
        reason = type(error).__name__
        level = logging.ERROR
    _logger.log(
        level,
        "chat engine=%s outcome=%s reason=%s duration_ms=%s",
        engine_id,
        outcome,
        reason,
        duration_ms,
        extra={
            "event": "chat",
            "engine": engine_id,
            "outcome": outcome,
            "reason": reason,
            "duration_ms": duration_ms,
        },
    )
