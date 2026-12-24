"""The runtime contract between the backend and an engine adapter.

An adapter is anything that fulfils :class:`ChatEngine`. The registry, the
chat service and the API use an adapter only through that contract, so a
provider's name and protocol stay inside its adapter module.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal, Protocol

#: The states an availability probe can end in.
AvailabilityState = Literal[
    "available",
    "unreachable",
    "unauthorized",
    "credential_missing",
    "model_missing",
    "error",
]


@dataclass(frozen=True)
class EngineAvailability:
    """The outcome of probing one engine.

    ``state`` is one of the names of :data:`AvailabilityState`. ``detail``
    says why the state is not ``available`` and is ``None`` when it is.
    """

    state: AvailabilityState
    detail: str | None = None


class ChatEngine(Protocol):
    """What an engine adapter offers to the rest of the backend."""

    async def check_availability(self) -> EngineAvailability:
        """Ask the provider whether the engine's model can be used now."""

    async def chat(self, messages: Sequence[Mapping[str, str]]) -> str:
        """Send the conversation to the model and return its answer."""
