"""Tests for the API contract Pydantic models (milestone M4).
These are written before the models exist, so they will currently fail.
"""

import pytest
from pydantic import ValidationError

# Expected location of contract models
from jarvis.api.contracts import ChatMessageIn, ChatRequest, ChatResponse, EngineUsed

def test_valid_chat_message_in():
    msg = ChatMessageIn(role="user", content="hello")
    assert msg.role == "user"
    assert msg.content == "hello"

def test_invalid_role_chat_message_in():
    with pytest.raises(ValidationError):
        ChatMessageIn(role="invalid", content="test")

def test_content_length_constraints():
    # Too long content
    long_content = "a" * 32001
    with pytest.raises(ValidationError):
        ChatMessageIn(role="assistant", content=long_content)

def test_chat_request_validation():
    # Empty messages list
    with pytest.raises(ValidationError):
        ChatRequest(messages=[])
    # Too many messages
    msgs = [ChatMessageIn(role="user", content="hi") for _ in range(201)]
    with pytest.raises(ValidationError):
        ChatRequest(messages=msgs)
    # Last message not user
    msgs = [ChatMessageIn(role="assistant", content="ok")]
    with pytest.raises(ValidationError):
        ChatRequest(messages=msgs)

def test_chat_response_structure():
    resp = ChatResponse(message=ChatMessageIn(role="assistant", content="reply"))
    assert resp.message.role == "assistant"
    assert resp.message.content == "reply"

def test_engine_used_structure():
    eng = EngineUsed(id="e1", provider="prov", model="gpt-4", location="cloud")
    assert eng.id == "e1"
    assert eng.provider == "prov"
