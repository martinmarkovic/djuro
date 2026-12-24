"""Test for planned EngineRegistry.aclose method"""

import pytest
import asyncio
from pathlib import Path

from dataclasses import replace
from jarvis.engines.definitions import EngineDefinition
from jarvis.engines.registry import EngineRegistry


# Adapter that raises on aclose
class FailingAdapter:
    async def check_availability(self):
        return EngineAvailability(state="available")
    async def aclose(self):
        raise RuntimeError("close failed")

class CloseRecordingAdapter:
    def __init__(self):
        self.closed = False
    async def check_availability(self):
        return EngineAvailability(state="available")
    async def aclose(self):
        self.closed = True

# Fake engine definition
FAKE_DEF = EngineDefinition(
    id="e1",
    provider="p",
    engine_type="llm",
    location="local",
    adapter="openai_compatible",
    model="m",
    base_url="http://example.com",
    secret_name=None,
    timeout_seconds=120.0,
)

# Second definition with a different id for isolation testing
FAKE_DEF2 = replace(FAKE_DEF, id="e2")




def test_aclose_idempotent(tmp_path: Path):
    # Build registry manually with one wired engine
    wired = EngineRegistry.WiredEngine(FAKE_DEF, CloseRecordingAdapter())
    registry = EngineRegistry([wired])
    # First close should succeed
    asyncio.run(registry.aclose())
    assert wired.adapter.closed is True
    # Second close should not raise
    asyncio.run(registry.aclose())
    assert wired.adapter.closed is True


def test_aclose_failure_isolation(tmp_path: Path):
    # Two engines, first raises, second records close
    failing = EngineRegistry.WiredEngine(FAKE_DEF, FailingAdapter())
    recorder = EngineRegistry.WiredEngine(FAKE_DEF2, CloseRecordingAdapter())
    registry = EngineRegistry([failing, recorder])
    # aclose should not raise despite first adapter failure
    asyncio.run(registry.aclose())
    assert recorder.adapter.closed is True

