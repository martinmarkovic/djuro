"""Tests for OpenAICompatibleEngine.check_availability"""

import pytest
import httpx2
import asyncio
from jarvis.engines.definitions import EngineDefinition
from jarvis.engines.types import EngineAvailability
from jarvis.engines.openai_compatible import OpenAICompatibleEngine


@pytest.fixture
def base_definition():
    return EngineDefinition(
        id="engine1",
        provider="openai",
        engine_type="llm",
        location="cloud",
        adapter="openai_compatible",
        model="gpt-4",
        base_url="https://api.openai.com/v1",
        secret_name=None,
        timeout_seconds=5.0,
    )


def test_credential_missing_no_key(base_definition):
    # definition has secret_name but no API key provided
    definition = EngineDefinition(
        id=base_definition.id,
        provider=base_definition.provider,
        engine_type=base_definition.engine_type,
        location=base_definition.location,
        adapter=base_definition.adapter,
        model=base_definition.model,
        base_url=base_definition.base_url,
        secret_name="API_KEY",
        timeout_seconds=base_definition.timeout_seconds,
    )
    engine = OpenAICompatibleEngine(definition, api_key=None)
    avail = asyncio.run(engine.check_availability())
    assert isinstance(avail, EngineAvailability)
    assert avail.state == "credential_missing"
    assert "API_KEY" in (avail.detail or "")



def test_model_available_success(base_definition):
    # Mock transport returns list containing the model
    def handler(request: httpx2.Request):
        assert request.method == "GET"
        # Path includes base_url path '/v1' -> request.url.path should be '/v1/models'
        assert request.url.path == "/v1/models"
        # No Authorization header expected because api_key is None
        assert "Authorization" not in request.headers
        return httpx2.Response(200, json={"data": [{"id": "gpt-4"}]})
    transport = httpx2.MockTransport(handler)
    client = httpx2.AsyncClient(transport=transport, base_url=base_definition.base_url)
    engine = OpenAICompatibleEngine(base_definition, api_key=None, http_client=client)
    avail = asyncio.run(engine.check_availability())
    assert avail.state == "available"

def test_model_missing(base_definition):
    def handler(request: httpx2.Request):
        return httpx2.Response(200, json={"data": [{"id": "other-model"}]})
    transport = httpx2.MockTransport(handler)
    client = httpx2.AsyncClient(transport=transport, base_url=base_definition.base_url)
    engine = OpenAICompatibleEngine(base_definition, api_key=None, http_client=client)
    avail = asyncio.run(engine.check_availability())
    assert avail.state == "model_missing"
    assert base_definition.model in (avail.detail or "")


def test_unauthorized_status_codes(base_definition):
    for status in (401, 403):
        def handler(request: httpx2.Request):
            return httpx2.Response(status)
        transport = httpx2.MockTransport(handler)
        client = httpx2.AsyncClient(transport=transport, base_url=base_definition.base_url)
        engine = OpenAICompatibleEngine(base_definition, api_key=None, http_client=client)
        avail = asyncio.run(engine.check_availability())
        assert avail.state == "unauthorized"
        assert str(status) in (avail.detail or "")


def test_server_error_maps_to_error(base_definition):
    def handler(request: httpx2.Request):
        return httpx2.Response(502)
    transport = httpx2.MockTransport(handler)
    client = httpx2.AsyncClient(transport=transport, base_url=base_definition.base_url)
    engine = OpenAICompatibleEngine(base_definition, api_key=None, http_client=client)
    avail = asyncio.run(engine.check_availability())
    assert avail.state == "error"

def test_network_failure_maps_to_unreachable(base_definition):
    # Simulate a connection error by raising httpx2.ConnectError
    class BadTransport(httpx2.AsyncBaseTransport):
        async def handle_async_request(self, request):
            raise httpx2.ConnectError("connection refused", request=request)
    transport = BadTransport()
    client = httpx2.AsyncClient(transport=transport, base_url=base_definition.base_url)
    engine = OpenAICompatibleEngine(base_definition, api_key=None, http_client=client)
    avail = asyncio.run(engine.check_availability())
    assert avail.state == "unreachable"

def test_authorization_header_sent_when_key_present(base_definition):
    # Provide API key and capture Authorization header
    def handler(request: httpx2.Request):
        assert request.headers.get("Authorization") == "Bearer my-secret-key"
        return httpx2.Response(200, json={"data": [{"id": base_definition.model}]})
    transport = httpx2.MockTransport(handler)
    client = httpx2.AsyncClient(transport=transport, base_url=base_definition.base_url)
    engine = OpenAICompatibleEngine(base_definition, api_key="my-secret-key", http_client=client)
    avail = asyncio.run(engine.check_availability())
    assert avail.state == "available"

def test_no_authorization_header_when_no_key(base_definition):
    # No secret name, no API key
    def handler(request: httpx2.Request):
        assert "Authorization" not in request.headers
        return httpx2.Response(200, json={"data": [{"id": base_definition.model}]})
    transport = httpx2.MockTransport(handler)
    client = httpx2.AsyncClient(transport=transport, base_url=base_definition.base_url)
    engine = OpenAICompatibleEngine(base_definition, api_key=None, http_client=client)
    avail = asyncio.run(engine.check_availability())
    assert avail.state == "available"

def test_timeout_exception_maps_to_unreachable(base_definition):
    class BadTransport(httpx2.AsyncBaseTransport):
        async def handle_async_request(self, request):
            raise httpx2.TimeoutException("timeout", request=request)
    transport = BadTransport()
    client = httpx2.AsyncClient(transport=transport, base_url=base_definition.base_url)
    engine = OpenAICompatibleEngine(base_definition, api_key=None, http_client=client)
    avail = asyncio.run(engine.check_availability())
    assert avail.state == "unreachable"
    assert "timeout" in (avail.detail or "").lower()


