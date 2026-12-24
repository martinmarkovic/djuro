"""Tests for the ChatService (milestone M4).
These tests are written before the implementation exists, so they are expected to fail with import errors.
"""

import pytest
import asyncio
from collections import Counter
from jarvis.engines.types import EngineAvailability, ChatResult

# Assume ChatService will be defined in jarvis.chat
from jarvis.chat import ChatService

# Fake adapter that records concurrency
class ConcurrencyAdapter:
    def __init__(self, shared, availability_state="available"):
        self._shared = shared
        self._availability_state = availability_state
    async def check_availability(self):
        return EngineAvailability(state=self._availability_state, detail=None)
    async def chat(self, messages):
        # Increment counter
        self._shared["active"] += 1
        # Record max
        if self._shared["active"] > self._shared["max"]:
            self._shared["max"] = self._shared["active"]
        await asyncio.sleep(0)
        self._shared["active"] -= 1
        return ChatResult(text="response")

class SimpleEngine:
    def __init__(self, id, provider, model, location, availability_state="available"):
        self.definition = type('Def', (), {
            'id': id,
            'provider': provider,
            'model': model,
            'location': location,
        })()
        self._shared = {"active": 0, "max": 0}
        self._availability_state = availability_state
        self.adapter = ConcurrencyAdapter(self._shared, availability_state)
    async def check_availability(self):
        return EngineAvailability(state=self._availability_state, detail=None)

class SimpleRegistry:
    def __init__(self, engines):
        self._engines = {e.definition.id: e for e in engines}
        self._order = [e.definition.id for e in engines]
    def ids(self):
        return self._order
    def get(self, eid):
        return self._engines.get(eid)
    async def availability(self):
        return {eid: await e.check_availability() for eid, e in self._engines.items()}


def test_concurrent_calls_same_engine_serialized():
    engine = SimpleEngine("e1", "prov", "model", "cloud")
    registry = SimpleRegistry([engine])
    service = ChatService(registry)
    # Launch two chats concurrently via an event loop
    async def _run():
        await asyncio.gather(
            service.chat(None, [{"role": "user", "content": "hi"}]),
            service.chat(None, [{"role": "user", "content": "hello"}]),
        )
    asyncio.run(_run())
    # The adapter recorded max concurrent calls
    assert engine._shared["max"] == 1


def test_concurrent_calls_different_engines_independent():
    e1 = SimpleEngine("e1", "prov1", "model1", "cloud")
    e2 = SimpleEngine("e2", "prov2", "model2", "local")
    registry = SimpleRegistry([e1, e2])
    service = ChatService(registry)
    # Run chats on both engines concurrently via an event loop
    async def _run():
        await asyncio.gather(
            service.chat("e1", [{"role": "user", "content": "hi"}]),
            service.chat("e2", [{"role": "user", "content": "hello"}]),
        )
    asyncio.run(_run())
    # Each adapter's max should be 1
    assert e1._shared["max"] == 1
    assert e2._shared["max"] == 1

def test_engine_not_found_raises():
    registry = SimpleRegistry([])
    service = ChatService(registry)
    with pytest.raises(Exception):  # placeholder for the specific error type
        asyncio.run(service.chat("missing", []))
