"""The adapter for a provider that serves the OpenAI-compatible REST API.

This is the only module that imports the HTTP client. It probes availability
with ``GET /models`` and sends no request at all when the engine needs a key
that is not set. The key travels only in the ``Authorization`` header: it is
written to no log record and to no availability detail.
"""

from collections.abc import Mapping, Sequence

import httpx2

from jarvis.engines.definitions import EngineDefinition
from jarvis.engines.types import EngineAvailability

_MODELS_PATH = "/models"
_REJECTED_STATUSES = (401, 403)
_OK_STATUS = 200


class OpenAICompatibleEngine:
    """The adapter for one engine behind an OpenAI-compatible API.

    ``api_key`` is the engine's key, or ``None`` for an engine that needs no
    key or whose key is not set. ``http_client`` replaces the client the
    adapter would otherwise create for the definition's ``base_url`` and
    ``timeout_seconds``; a test supplies one this way, with a transport that
    answers without a network. A client the adapter created is closed by
    :meth:`aclose`; one that was passed in stays open, for whoever passed it
    to close.
    """

    def __init__(
        self,
        definition: EngineDefinition,
        api_key: str | None = None,
        http_client: httpx2.AsyncClient | None = None,
    ) -> None:
        """Hold ``definition`` with its key and the client used to reach it."""
        self._definition = definition
        self._api_key = api_key
        self._http = http_client
        self._owns_http_client = http_client is None
        if self._http is None:
            self._http = httpx2.AsyncClient(
                base_url=definition.base_url,
                timeout=httpx2.Timeout(definition.timeout_seconds),
            )

    async def check_availability(self) -> EngineAvailability:
        """Probe whether the engine's model can be used now.

        No request is made when the engine names a key that is not set; the
        answer is then ``credential_missing``. Otherwise the provider's model
        list is requested, and the answer or the failure is mapped to a state.
        """
        secret_name = self._definition.secret_name
        if secret_name is not None and not self._api_key:
            return EngineAvailability(
                state="credential_missing", detail=f"{secret_name} is not set"
            )
        headers = {"Authorization": f"Bearer {self._api_key}"} if self._api_key else {}
        try:
            response = await self._http.get(_MODELS_PATH, headers=headers)
        except (httpx2.NetworkError, httpx2.TimeoutException) as error:
            return EngineAvailability(
                state="unreachable",
                detail=f"{self._definition.base_url} is unreachable: {error}",
            )
        return _availability_from_response(response, self._definition.model)

    async def chat(self, messages: Sequence[Mapping[str, str]]) -> str:
        """Send the conversation to the model and return its answer."""
        # TODO(milestone M4): send the conversation to the provider and return
        # the answer's text. Nothing calls this until the chat service exists.
        raise NotImplementedError("chat arrives in milestone M4")

    async def aclose(self) -> None:
        """Close the HTTP client the adapter created for itself.

        A client that was passed to the adapter stays open, for whoever
        passed it to close. A second call does nothing: closing an
        ``httpx2.AsyncClient`` that is already closed is harmless.
        """
        if self._owns_http_client:
            await self._http.aclose()


def _availability_from_response(
    response: httpx2.Response, model: str
) -> EngineAvailability:
    """Map the provider's answer to the model list request."""
    status = response.status_code
    if status in _REJECTED_STATUSES:
        return EngineAvailability(
            state="unauthorized",
            detail=f"The provider rejected the request with HTTP {status}",
        )
    if status != _OK_STATUS:
        return EngineAvailability(
            state="error",
            detail=f"The provider answered the model list request with HTTP {status}",
        )
    model_ids = _model_ids_in(response)
    if model_ids is None:
        return EngineAvailability(
            state="error",
            detail="The provider's model list is not in the expected form",
        )
    if model not in model_ids:
        return EngineAvailability(
            state="model_missing",
            detail=f"Model {model!r} is not offered by the provider",
        )
    return EngineAvailability(state="available")


def _model_ids_in(response: httpx2.Response) -> list[str] | None:
    """Return the ids in the provider's model list, or ``None`` when it has
    another form.

    The list is the ``data`` array of a JSON object, whose entries carry an
    ``id``. An entry without a string ``id`` cannot be the model and is skipped.
    """
    try:
        body = response.json()
    except ValueError:
        return None
    if not isinstance(body, dict) or not isinstance(body.get("data"), list):
        return None
    model_ids: list[str] = []
    for entry in body["data"]:
        if isinstance(entry, dict) and isinstance(entry.get("id"), str):
            model_ids.append(entry["id"])
    return model_ids
