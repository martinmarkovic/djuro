"""Fault cases for engine definitions loader"""

import pytest
from pathlib import Path

from jarvis.engines.definitions import load_engine_definitions, EngineConfigError

def _write_toml(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")

# Helper to generate base valid engine TOML and then modify
BASE_ENGINE = """
[[engine]]
id = \"e1\"
provider = \"p\"
engine_type = \"llm\"
location = \"cloud\"
adapter = \"openai_compatible\"
model = \"m\"
base_url = \"http://example.com\"
"""

@pytest.mark.parametrize(
    "desc, modify, expected_msg",
    [
        (
            "got 'bad_adapter'",
            "adapter = \"bad_adapter\"",
            "got 'bad_adapter'",
        ),
        (
            "invalid engine_type",
            "engine_type = \"text\"",
            "engine_type",
        ),
        (
            "invalid location",
            "location = \"satellite\"",
            "location",
        ),
        (
            "missing id",
            "# id line removed",
            "key 'id' is missing",
        ),
        (
            "missing provider",
            "# provider line removed",
            "key 'provider' is missing",
        ),
        (
            "missing model",
            "# model line removed",
            "key 'model' is missing",
        ),
        (
            "missing base_url",
            "# base_url line removed",
            "key 'base_url' is missing",
        ),
        (
            "empty id",
            "id = \"   \"",
            "must be a string with at least one non-whitespace character",
        ),
        (
            "secret_name empty string",
            "secret_name = \"\"",
            "must be a string with at least one non-whitespace character",
        ),
        (
            "secret_name non-string",
            "secret_name = 123",
            "must be a string with at least one non-whitespace character",
        ),
        (
            "timeout_seconds zero",
            "timeout_seconds = 0",
            "must be a positive finite number",
        ),
        (
            "timeout_seconds negative",
            "timeout_seconds = -5",
            "must be a positive finite number",
        ),
        (
            "timeout_seconds non-number",
            "timeout_seconds = \"fast\"",
            "must be a positive finite number",
        ),
    ],
)
def test_fault_cases(tmp_path: Path, desc, modify, expected_msg):
    toml_path = tmp_path / "engines.toml"
    content = BASE_ENGINE
    # Apply modification
    if modify.startswith("#"):
        # Delete the line containing the specified key
        parts = modify.split()
        # Expect format "# <key> ..."
        key = parts[1] if len(parts) > 1 else ""
        lines = [l for l in content.splitlines() if not l.strip().startswith(f"{key} ")]
        content = "\n".join(lines)
    else:
        # Replace existing line or append if not present
        key = modify.split()[0]
        if any(l.strip().startswith(f"{key} ") for l in content.splitlines()):
            lines = [modify if l.strip().startswith(f"{key} ") else l for l in content.splitlines()]
        else:
            # Append the new key/value line
            lines = list(content.splitlines()) + [modify]
        content = "\n".join(lines)
    _write_toml(toml_path, content)
    with pytest.raises(EngineConfigError) as exc:
        load_engine_definitions(toml_path, Path())
    assert expected_msg.lower() in str(exc.value).lower(), f"{desc} did not raise expected message"
