# Jarvis

Jarvis is a desktop-first AI assistant with an independent, continuously
running backend. Phase 2 delivered the first working application: a Python
backend with a real conversation through selected AI engines, and a desktop
window that talks to it.

## Getting started (Windows)

Commands run from the repository root. One-time requirements on this machine:
Rust with the MSVC profile (for the desktop build), Microsoft's C++ Build
Tools, the WebView2 runtime (present on Windows 10), Node.js with npm, and
[uv](https://docs.astral.sh/uv/).

One-time setup:

```shell
uv sync --directory backend
npm --prefix desktop install
```

## Running Jarvis

**Terminal 1 — start the backend** (keeps running; stop it with Ctrl+C):

```shell
uv run --directory backend uvicorn jarvis.main:app --app-dir src --host 127.0.0.1 --port 8000
```

Check it is alive: open <http://127.0.0.1:8000/api/v1/health> in a browser — it
should answer `{"status":"ok","service":"jarvis"}`.

**Terminal 2 — open the desktop window** (the first run compiles Rust for
several minutes; later runs start in seconds):

```shell
npm --prefix desktop run tauri dev
```

The window shows the connection status, the configured engines with their
availability, an engine selector, and the conversation. Type a message and
press **Enter** (or click Send). Each answer carries
`Answered by <provider> / <model> (<location>)` — exactly which engine
answered. The first message through the local engine can take up to a minute
while the model loads into memory; later answers are faster.

Close the window whenever you like: the backend keeps running independently
(still `ok` on the health page) and any future client can reconnect.

## Working with the agent workforce

| Command | What it does |
| --- | --- |
| `/orchestrate <request>` | Runs the full workforce: plan, tests first, implementation, verification, review |
| `/tdd <task>` | Runs a small change through the Build agent with the Tester |
| `/plan <request>` | Produces a plan without implementing |
| `/implement <task>` | Implements with test-driven development |
| `/test <scope>` | Writes or improves tests and runs them |
| `/code-review <scope>` | Independently reviews changes and returns a verdict |

Model assignments for each agent are in `.opencode/opencode.jsonc`.

## Engines

`backend/engines.toml` configures the engines; both are ready on this machine:

| Engine | What it needs to work |
| --- | --- |
| `ollama-local` (llama3.2:3b, on this machine) | The Ollama app running locally; no key |
| `ollama-cloud` (gpt-oss:120b, answered in ~1 s) | The API key in `backend/.env` as `OLLAMA_CLOUD_API_KEY=...` |

`backend/.env` is Git-ignored. `backend/.env.example` shows the names.

## Testing

```shell
uv run --directory backend python -m pytest
node --test desktop/tests/api.test.mjs
npm --prefix desktop test
```

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| The window shows `Not connected` | The backend is not running (start it in Terminal 1) or it stopped. It listens on `127.0.0.1:8000` only; start it exactly as documented — another port would need the address inside `desktop/src/api.js` changed too. |
| `address already in use` on startup | Another program holds port 8000. Stop that program, or change the `--port`, keeping the address in `desktop/src/api.js` in sync. |
| The first local answer takes ~60 seconds | The local model is loading into memory. Once loaded, answers take seconds. This is normal for a local engine's first request. |
| The cloud engine shows `credential_missing` | The key is missing from `backend/.env` (see `backend/.env.example`). |
| The cloud engine shows `unauthorized` | The key is wrong; check `backend/.env`. |
| A local engine shows `unreachable` | The Ollama application is not running. Start it and re-select the engine or reload the page. |

## What to test manually

Launch both terminals, then, in the window:

1. The status shows `Connected` and the two engines are listed with their
   availability.
2. Select an engine, send a message, press Enter, and check the reply and the
   `Answered by ...` line.
3. Send a second message; the reply shows the conversation was carried (it
   remembers your first message).
4. Switch engines and repeat.
5. Stop the backend (Ctrl+C in Terminal 1): within about five seconds the
   window shows `Not connected` with Send disabled.
6. Start the backend again: the window reconnects and the engine list
   refreshes.
7. Close the window and confirm the backend still reports `ok` on the health
   page — the desktop window and the backend are independent.

## Documentation

- `AGENTS.md`: instructions every agent follows
- `docs/development/`: environment audit, workforce, model assignments, TDD
  workflow, testing, engineering and Git standards
- `docs/architecture/`: architecture overview and decision record
- `docs/plans/2026-12-24-phase2-first-application.md`: the Phase 2 plan with
  milestones and acceptance criteria
