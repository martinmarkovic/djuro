"""Tests for chat related types added in milestone M4.

These tests are written before the implementation exists, so they are expected to fail
with import errors or missing attributes.
"""

import pytest

# The module where the new dataclasses and exceptions should be defined.
# It currently does not contain them.

def test_chat_result_exists():
    from jarvis.engines.types import ChatResult
    result = ChatResult(text="example")
    assert result.text == "example"

def test_provider_error_is_exception():
    from jarvis.engines.types import ProviderError
    assert issubclass(ProviderError, Exception)

def test_engine_unavailable_error_is_exception():
    from jarvis.engines.types import EngineUnavailableError
    assert issubclass(EngineUnavailableError, Exception)
