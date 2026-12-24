"""The contracts of the HTTP API: what a request body may hold and what a
response body looks like.

Every model here is a Pydantic model. FastAPI validates a request body with
a request model before anything in the backend works with it, and it
serializes a response with a response model. Response models are built by
the endpoints only.
"""

from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

from jarvis.engines.types import AvailabilityState

#: The roles a message of a conversation can have.
ChatRole = Literal["system", "user", "assistant"]

_MAX_CONTENT_LENGTH = 32000
_MAX_MESSAGES = 200


class ChatMessageIn(BaseModel):
    """One message of the conversation as the client sends it.

    ``role`` is ``system``, ``user`` or ``assistant``. ``content`` is at most
    32000 characters long.
    """

    role: ChatRole
    content: str = Field(max_length=_MAX_CONTENT_LENGTH)


class ChatRequest(BaseModel):
    """The body of a chat request: the whole conversation and the engine to
    use.

    ``messages`` holds one to 200 messages, and the last of them has the
    role ``user``. ``engine_id`` names the engine to use; when it is absent
    or ``null``, the first available engine answers.
    """

    engine_id: str | None = None
    messages: list[ChatMessageIn] = Field(
        min_length=1, max_length=_MAX_MESSAGES
    )

    @model_validator(mode="after")
    def check_last_message_is_user(self) -> Self:
        """Reject a conversation whose last message is not from the user."""
        if self.messages[-1].role != "user":
            raise ValueError("The last message must have the role 'user'")
        return self


class EngineUsed(BaseModel):
    """The engine that answered a chat.

    It is the registry entry of the adapter that was called, never
    something the model's text says.
    """

    id: str
    provider: str
    model: str
    location: str


class ChatResponse(BaseModel):
    """The body of a chat response: the model's answer and the engine that
    gave it.

    The chat endpoint always sets ``engine``. The default only lets a
    response be built without it.
    """

    message: ChatMessageIn
    engine: EngineUsed | None = None


class EngineAvailabilityModel(BaseModel):
    """Whether an engine can be used now, and why it cannot.

    ``state`` is one of the states of an availability probe. ``detail`` says
    why the state is not ``available``, and is ``null`` when it is.
    """

    state: AvailabilityState
    detail: str | None = None


class EngineEntry(BaseModel):
    """One configured engine in the engine list, with its availability."""

    id: str
    provider: str
    model: str
    location: str
    availability: EngineAvailabilityModel


class EnginesResponse(BaseModel):
    """The body of the engine list, in the order of the engine file."""

    engines: list[EngineEntry]
