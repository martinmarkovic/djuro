"""Tests for EngineRegistry"""

import pytest
import asyncio
from jarvis.engines.definitions import load_engine_definitions
from jarvis.engines.types import EngineAvailability
from jarvis.engines.registry import EngineRegistry
from pathlib import Path

# Simple fake adapter implementing check_availability
class FakeAdapter:
    def __init__(self, availability: EngineAvailability):
        self._availability = availability
    async def check_availability(self):
        return self._availability
    async def chat(self, messages):
        raise NotImplementedError

@pytest.fixture
def simple_defs(tmp_path: Path):
    toml_path = tmp_path / "engines.toml"
    toml_path.write_text(
        """[[engine]]
id = \"e1\"
provider = \"p\"
engine_type = \"llm\"
location = \"cloud\"
adapter = \"openai_compatible\"
model = \"m\"
base_url = \"http://example.com\"

[[engine]]
id = \"e2\"
provider = \"p2\"
engine_type = \"llm\"
location = \"local\"
adapter = \"openai_compatible\"
model = \"m2\"
base_url = \"http://example.org\"
secret_name = \"SECRET\"

[[engine]]
id = \"e3\"
provider = \"p3\"
engine_type = \"llm\"
location = \"cloud\"
adapter = \"openai_compatible\"
model = \"m3\"
base_url = \"http://example.net\"
"""
    )
    return load_engine_definitions(toml_path, Path())

def test_registry_ids_order(simple_defs):
    registry = EngineRegistry.from_definitions(simple_defs, build_adapter=lambda d, k: FakeAdapter(EngineAvailability(state="available")))
    assert registry.ids() == [d.id for d in simple_defs]

def test_registry_get_and_availability(monkeypatch, simple_defs):
    # Define a FakeAdapter that raises an unexpected exception for e2
    class ExceptionAdapter:
        async def check_availability(self):
            raise RuntimeError("unexpected")
        async def chat(self, messages):
            raise NotImplementedError
    # Build adapter based on definition id
    def build_adapter(definition, secret):
        if definition.id == "e1" or definition.id == "e3":
            return FakeAdapter(EngineAvailability(state="available"))
        elif definition.id == "e2":
            return ExceptionAdapter()
        else:
            return FakeAdapter(EngineAvailability(state="error", detail="unknown"))
    registry = EngineRegistry.from_definitions(simple_defs, build_adapter=build_adapter)
    e1 = registry.get("e1")
    assert e1 is not None
    assert e1.definition.id == "e1"
    avail_map = asyncio.run(registry.availability())
    assert avail_map["e1"].state == "available"
    # e2 should map to error with exception class name in detail
    assert avail_map["e2"].state == "error"
    assert "RuntimeError" in (avail_map["e2"].detail or "")
    # e3 should be available as well
    assert avail_map["e3"].state == "available"

