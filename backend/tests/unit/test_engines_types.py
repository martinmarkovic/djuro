"""Tests for jarvis.engines.types"""

import pytest
from jarvis.engines.types import EngineAvailability
from dataclasses import FrozenInstanceError


def test_engine_availability_is_frozen():
    av = EngineAvailability(state="available")
    with pytest.raises(FrozenInstanceError):
        av.state = "unavailable"


def test_default_detail_is_none():
    av = EngineAvailability(state="available")
    assert av.detail is None


def test_state_and_detail_stored():
    av = EngineAvailability(state="error", detail="boom")
    assert av.state == "error"
    assert av.detail == "boom"
