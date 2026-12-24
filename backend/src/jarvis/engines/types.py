"""The runtime contract between the backend and an engine adapter.

An adapter is anything that fulfils :class:`ChatEngine`. The registry, the
chat service and the API use an adapter only through that contract, so a
provider's name and protocol stay inside its adapter module.

The two runtime errors are raised by an adapter and are mapped to an HTTP
status by the API. Neither holds a key: its message names the fault and
nothing of a request's headers or of a provider's response body.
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


@dataclass(frozen=True)
class ChatResult:
    """The text a model answered with, as one chat call produced it."""

    text: str


class ProviderError(Exception):
    """Raised when a provider answered a chat request with an error status,
    or with an answer that holds no usable text.

    The engine itself may be reachable; the fault is on the provider's side.
    """


class EngineUnavailableError(Exception):
    """Raised when an engine cannot be used for a chat now.

    That is the case when the engine's key is not set, when the provider
    rejected the request's credentials, or when the provider cannot be
    reached.
    """


class ChatEngine(Protocol):
    """What an engine adapter offers to the rest of the backend."""

    async def check_availability(self) -> EngineAvailability:
        """Ask the provider whether the engine's model can be used now."""

    async def chat(self, messages: Sequence[Mapping[str, str]]) -> ChatResult:
        """Send the conversation to the model and return its answer as a
        :class:`ChatResult`."""
