"""The engine registry: the configured engines, each with its adapter.

The registry knows no provider. For every definition it is given a function
that builds the adapter, so the composition root decides which class talks
to a provider and a test can supply a fake. The registry reads the secret
that a definition names, so the key an adapter receives is looked up in one
place only.
"""

import asyncio
import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from jarvis.engines.definitions import EngineDefinition
from jarvis.engines.types import ChatEngine, EngineAvailability
from jarvis.secrets import get_secret

_logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class WiredEngine:
    """An engine definition with the adapter that talks to its provider."""

    definition: EngineDefinition
    adapter: ChatEngine


class EngineRegistry:
    """The configured engines, held in the order of their definitions.

    Each engine is a :class:`WiredEngine`, which is also reachable as
    ``EngineRegistry.WiredEngine``. The adapters are closed by :meth:`aclose`.
    """

    WiredEngine = WiredEngine

    def __init__(self, engines: Sequence[WiredEngine]) -> None:
        """Hold ``engines``, each reachable by the id of its definition."""
        self._engines = {engine.definition.id: engine for engine in engines}
        self._closed = False

    @classmethod
    def from_definitions(
        cls,
        definitions: Sequence[EngineDefinition],
        env_file: Path | None = None,
        *,
        build_adapter: Callable[[EngineDefinition, str | None], ChatEngine],
    ) -> EngineRegistry:
        """Wire every definition in ``definitions`` to an adapter.

        For each definition, the secret it names is read from the process
        environment and the ``.env`` file at ``env_file``, and is passed as
        the second argument to ``build_adapter``, which returns the
        definition's adapter. A definition that names no secret, or whose
        secret is not set, passes ``None``.
        """
        return cls(
            WiredEngine(
                definition,
                build_adapter(definition, _api_key_for(definition, env_file)),
            )
            for definition in definitions
        )

    def ids(self) -> list[str]:
        """Return the ids of the engines, in the order of their definitions."""
        return list(self._engines)

    def get(self, engine_id: str) -> WiredEngine | None:
        """Return the engine with ``engine_id``, or ``None`` when none has it."""
        return self._engines.get(engine_id)

    async def availability(self) -> dict[str, EngineAvailability]:
        """Probe every engine at once and return each availability by engine id.

        A probe that fails with an unexpected exception yields the state
        ``error`` for its engine alone; the other engines are probed and
        reported all the same.
        """
        engines = list(self._engines.values())
        probes = await asyncio.gather(*(_probe(engine) for engine in engines))
        return {
            engine.definition.id: availability
            for engine, availability in zip(engines, probes, strict=True)
        }

    async def aclose(self) -> None:
        """Close the adapter of every engine that offers an ``aclose``.

        The adapters are closed one after another. An adapter that fails to
        close does not stop the others: the adapters after it are closed all
        the same, the failure is reported as a warning in the log, and this
        method does not raise. The registry counts as closed from the first
        call on, so a second call does nothing, whether or not the first one
        completed.
        """
        if self._closed:
            return
        self._closed = True
        for engine in self._engines.values():
            await _aclose_adapter(engine)


async def _aclose_adapter(engine: WiredEngine) -> None:
    """Close the adapter of ``engine`` when it offers an ``aclose``.

    A close that raises is reported as a warning that names the engine and
    the error. It is not raised again, so the adapters after it are closed
    all the same.
    """
    aclose = getattr(engine.adapter, "aclose", None)
    if aclose is None:
        return
    try:
        await aclose()
    except Exception as error:
        _logger.warning(
            "engine_close_failed engine_id=%s error=%r", engine.definition.id, error
        )


def _api_key_for(definition: EngineDefinition, env_file: Path | None) -> str | None:
    """Return the secret that ``definition`` names, or ``None`` when it names none."""
    if definition.secret_name is None:
        return None
    return get_secret(definition.secret_name, env_file)


async def _probe(engine: WiredEngine) -> EngineAvailability:
    """Return the engine's availability, with an unexpected failure answered as
    ``error``."""
    try:
        return await engine.adapter.check_availability()
    except Exception as error:
        return EngineAvailability(
            state="error", detail=f"The availability probe failed: {error!r}"
        )
