"""Entry point for uvicorn: ``jarvis.main:app``.

The settings file is read through a path relative to the working directory,
which is ``backend/`` when the server is started with the documented command.
"""

from pathlib import Path

from jarvis.api.app import create_app

app = create_app(Path("settings.toml"))
