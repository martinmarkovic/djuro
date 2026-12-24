"""Tests for OpenAICompatibleEngine.chat (milestone M4).
These tests are written before the implementation exists, so they are expected to fail.
"""

import pytest
import httpx2
import asyncio
from jarvis.engines.definitions import EngineDefinition
from jarvis.engines.openai_compatible import OpenAICompatibleEngine

# Assume these exception classes will be added to jarvis.engines.types
from jarvis.engines.types import ProviderError, EngineUnavailableError, ChatResult

BASE_DEFINITION = EngineDefinition(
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


def make_engine(api_key=None, transport=None):
    client = None
    if transport is not None:
        client = httpx2.AsyncClient(transport=transport, base_url=BASE_DEFINITION.base_url)
    return OpenAICompatibleEngine(BASE_DEFINITION, api_key=api_key, http_client=client)


async def _run_chat(engine, messages):
    return await engine.chat(messages)


def test_chat_successful_response():
    # Provide a response with a non‑empty content.
    def handler(request: httpx2.Request):
        assert request.method == "POST"
        assert request.url.path == "/v1/chat/completions"
        return httpx2.Response(200, json={"choices": [{"message": {"content": "hello"}}]})
    engine = make_engine(transport=httpx2.MockTransport(handler))
    result = asyncio.run(_run_chat(engine, [{"role": "user", "content": "hi"}]))
    # Expected to return a ChatResult instance.
    assert isinstance(result, ChatResult)
    assert result.text == "hello"


def test_chat_empty_content_raises_provider_error():
    def handler(request: httpx2.Request):
        return httpx2.Response(200, json={"choices": [{"message": {"content": ""}}]})
    engine = make_engine(transport=httpx2.MockTransport(handler))
    with pytest.raises(ProviderError):
        asyncio.run(_run_chat(engine, [{"role": "user", "content": "hi"}]))


def test_chat_missing_choices_raises_provider_error():
    def handler(request: httpx2.Request):
        return httpx2.Response(200, json={})
    engine = make_engine(transport=httpx2.MockTransport(handler))
    with pytest.raises(ProviderError):
        asyncio.run(_run_chat(engine, [{"role": "user", "content": "hi"}]))


def test_chat_invalid_json_raises_provider_error():
    def handler(request: httpx2.Request):
        return httpx2.Response(200, content="<html>not json</html>", headers={"Content-Type": "text/html"})
    engine = make_engine(transport=httpx2.MockTransport(handler))
    with pytest.raises(ProviderError):
        asyncio.run(_run_chat(engine, [{"role": "user", "content": "hi"}]))


def test_chat_unauthorized_raises_engine_unavailable_error():
    def handler(request: httpx2.Request):
        return httpx2.Response(401)
    engine = make_engine(transport=httpx2.MockTransport(handler))
    with pytest.raises(EngineUnavailableError) as exc:
        asyncio.run(_run_chat(engine, [{"role": "user", "content": "hi"}]))
    assert "401" in str(exc.value)


def test_chat_server_error_raises_provider_error():
    def handler(request: httpx2.Request):
        return httpx2.Response(502)
    engine = make_engine(transport=httpx2.MockTransport(handler))
    with pytest.raises(ProviderError) as exc:
        asyncio.run(_run_chat(engine, [{"role": "user", "content": "hi"}]))
    assert "502" in str(exc.value)


def test_chat_connection_error_raises_engine_unavailable_error():
    class BadTransport(httpx2.AsyncBaseTransport):
        async def handle_async_request(self, request):
            raise httpx2.ConnectError("conn refused", request=request)
    engine = make_engine(transport=BadTransport())
    with pytest.raises(EngineUnavailableError):
        asyncio.run(_run_chat(engine, [{"role": "user", "content": "hi"}]))


def test_chat_timeout_error_raises_engine_unavailable_error():
    class BadTransport(httpx2.AsyncBaseTransport):
        async def handle_async_request(self, request):
            raise httpx2.TimeoutException("timeout", request=request)
    engine = make_engine(transport=BadTransport())
    with pytest.raises(EngineUnavailableError):
        asyncio.run(_run_chat(engine, [{"role": "user", "content": "hi"}]))
