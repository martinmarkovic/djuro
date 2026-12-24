# Plan: Phase 2 — the first runnable Jarvis (branch `v1.0.2`)

Plan produced by the Planner and accepted by the Orchestrator on 2026-12-24.
Status: implementation in progress. Orchestrator answers to the planner's
questions are marked **Accepted** below.

## Problem and current state

**Problem.** The user launches a desktop window that connects to the
independent Python backend, shows real connection and engine health, picks an
engine, chats with it, sees which provider and model answered, and closes the
window. No mockups.

**Current state.** Only the example `backend/src/jarvis/settings.py` with its
52 tests, and a `backend/pyproject.toml` with pytest as the only dependency.
No `desktop/` directory, no application code.

**Environment facts.** Python 3.14, uv-managed venv. Verified while planning:
FastAPI is at 0.168.4, Starlette at 1.11.2, `httpx2` at 2.18.2, `python-dotenv`
at 1.2.4. Starlette's `TestClient` imports cleanly when `httpx2` is the only
HTTP client (observed on this machine). Toolchain for the desktop (Rust +
MSVC Build Tools) is being installed during this phase; WebView2 runtime is
present (v159). Local Ollama runs on 127.0.0.1:11434 with `llama3.2:3b...`;
Ollama Cloud (https://ollama.com/v1, `gpt-oss:120b`) has an API key, placed in
`backend/.env` (Git-ignored) by the Orchestrator without being printed.

## Orchestrator answers to the planner's questions

1. **Backend start:** starting the backend by hand in a terminal is accepted
   for this version. The desktop application does not start or supervise it.
2. **Remembering choices:** the window may forget the selection between
   launches and default to the first available engine. Remembering it per
   window with `localStorage` is acceptable as a user-interface convenience;
   the architectural preference store comes with the database, when one is
   needed.
3. **Installer:** `npm run tauri dev` is enough for this version. No installer.
4. **Application identifier:** `dev.jarvis.desktop` is accepted.

## 1. Module structure

**Backend, `backend/src/jarvis/`**

| Module | Responsibility |
| --- | --- |
| `main.py` | uvicorn entry only: creates the application from the working directory. Tests never import it. |
| `settings.py` | Process settings from `settings.toml` (the existing module, extended). |
| `secrets.py` | Named secrets from `.env`, with the process environment taking precedence. |
| `logging_setup.py` | One JSON object per log line, to stdout. |
| `engines/types.py` | Runtime contract: messages, result, availability, the `ChatEngine` protocol and the runtime errors. |
| `engines/definitions.py` | The engine definition schema, loading `engines.toml`, and `EngineConfigError`. |
| `engines/openai_compatible.py` | The one provider adapter; the only module that imports `httpx2`. |
| `engines/registry.py` | Holds the configured engines with their adapters; probes availability; resolves an engine by id. |
| `chat.py` | `ChatService`: resolves the engine, queues requests per engine, calls the adapter. |
| `api/app.py` | Composition root: loads configuration, builds the registry, adds middleware and error handlers. |
| `api/contracts.py` | Pydantic request and response models. |
| `api/routes.py` | The three endpoints. |

**Desktop, `desktop/`**

| Path | Responsibility |
| --- | --- |
| `package.json` | Dev tool only: `@tauri-apps/cli` and the test script. `"type": "module"`. |
| `src/index.html`, `src/styles.css` | Static page, no build step, no remote scripts. |
| `src/api.js` | Calls to the backend (`health`, `engines`, `chat`) and error mapping. `fetch` is passed in, so it is testable. |
| `src/app.js` | Page state and rendering: status, engines, selector, conversation, loading and error states. |
| `src-tauri/` | Generated Tauri 2 Rust project; title Jarvis, window and identifier adjusted. No custom Rust commands. |
| `tests/api.test.mjs` | Node's built-in test runner; no test framework dependency. |

## 2. Technology choices

- **FastAPI, uvicorn and Pydantic v2.** The documented target; new ADR.
- **`httpx2` instead of `httpx`.** One client for the adapter and the test
  client; avoids Starlette's deprecation warning about plain `httpx`.
- **JSON logging with the standard library.** A small formatter and
  `dictConfig`. No logging library.
- **Validated TOML for configuration, `.env` for secrets, no
  `pydantic-settings`.** An engine names the variable that holds its key, so
  the lookup must work for names that appear only in configuration. `.env`
  files are parsed by a small strict reader in `secrets.py`
  (`load_env_file`): whitespace is trimmed, one matching layer of quotes is
  stripped, comments and blank lines are ignored, and a malformed line stops
  the startup naming the file and the line. `python-dotenv` was removed after
  this parser replaced it (2026-12-24).
- **`settings.py` stays where it is and becomes the real settings module.** It
  keeps strict validation; `Settings` gains `cors_origins`, `engines_file` and
  `env_file`; `app_name` is the service name; `log_level` drives logging. The
  52 existing tests stay valid and are extended.
- **Still not packaged (ADR-0004 stands).** uvicorn finds `jarvis` through
  `--app-dir src`.
- **Tauri 2 over static HTML, CSS and JavaScript.** Plain `fetch`; the backend
  allows the Tauri origins; new ADR.
- **One OpenAI-compatible adapter serves both engines.** Local Ollama and
  Ollama Cloud differ only in base URL, model and key.

## 3. Dependencies

Added with `uv add --directory backend`; `backend/uv.lock` is committed.
Descriptions in `backend/pyproject.toml` are updated with the release. The
desktop needs Node.js and npm only inside `desktop/` for the Tauri CLI; no npm
package at run time.

| Dependency | Reason |
| --- | --- |
| `fastapi` | HTTP API and request validation. |
| `uvicorn` | Runs the application headless. |
| `httpx2>=2.18` | HTTP client for the adapter and for the API test client. |
| ~~`python-dotenv>=1.2.2`~~ | Removed on 2026-12-24: the strict `.env` parser in `backend/src/jarvis/secrets.py` replaced it (see ADR-0013). |

Pydantic arrives with FastAPI. `pydantic-settings` is not added.

## 4. API contracts

All paths carry the prefix `/api/v1`. Errors share one shape:

```json
{"error": {"code": "engine_unavailable", "message": "Ollama Cloud is unreachable: connection timed out."}}
```

**`GET /api/v1/health`** reports that the process is serving; makes no provider
calls.

```json
{"status": "ok", "service": "jarvis"}
```

**`GET /api/v1/engines`** lists the configured engines in file order and probes
every provider in parallel with a short timeout:

```json
{"engines": [{
  "id": "ollama-cloud",
  "provider": "ollama-cloud",
  "model": "gpt-oss:120b",
  "location": "cloud",
  "availability": {"state": "credential_missing", "detail": "OLLAMA_CLOUD_API_KEY is not set"}
}]}
```

`availability.state` is one of: `available`, `unreachable`, `unauthorized`,
`credential_missing`, `model_missing`, `error`. An unavailable engine stays in
the list. There is no separate readiness endpoint: the page treats the backend
as ready when at least one engine is `available`.

**`POST /api/v1/chat`**

```json
{"engine_id": "ollama-local", "messages": [{"role": "user", "content": "Hello"}]}
```

The request carries the whole conversation, so the backend keeps no session. It
is limited to 200 messages, roles `system`, `user` and `assistant`, and the last
message from the user. The response:

```json
{
  "message": {"role": "assistant", "content": "Hello! How can I help?"},
  "engine": {"id": "ollama-local", "provider": "ollama", "model": "llama3.2:3b-instruct-q4_0", "location": "local"}
}
```

`engine` comes from the registry entry of the adapter that was called, never
from the model's text.

| Status | `error.code` | When |
| --- | --- | --- |
| 404 | `engine_not_found` | The id is not configured. |
| 422 | `invalid_request` | The body fails validation. |
| 503 | `engine_unavailable` | The engine has no credential or cannot be reached. |
| 502 | `provider_error` | The provider answered with an error or with no usable text. |
| 500 | `internal_error` | An unexpected fault (detail only in the log). |

Streaming is not built. The design stays ready for it because input and output
are fully asynchronous and the client supplies the history.

## 5. Responsibilities and dependency direction

Imports point downward only:

1. `settings.py`, `secrets.py`, `logging_setup.py` and `engines/types.py`
   import nothing from `jarvis`.
2. `engines/definitions.py` and `engines/openai_compatible.py` import
   `engines/types.py`.
3. `engines/registry.py` imports `types` and `definitions`, and knows no
   provider.
4. `chat.py` imports the registry and the types.
5. `api/` imports all of the above. Only `api/app.py` imports the concrete
   adapter, to build it.

The adapter interface lives in `engines/types.py`:

```python
class ChatEngine(Protocol):
    async def check_availability(self) -> EngineAvailability: ...
    async def chat(self, messages: Sequence[ChatMessage]) -> ChatResult: ...
```

Tests pass a fake adapter through this interface. The adapter itself is tested
with `httpx2.MockTransport`.

## 6. Milestones

Each backend milestone runs Tester first, then Developer, then Tester again,
then Reviewer.

### M1: the backend starts and reports health

**Modules:** dependencies, `settings.py`, `logging_setup.py`, `api/*`,
`main.py`, `backend/settings.toml`.

**Acceptance**

- This command starts the backend:
  `uv run --directory backend uvicorn jarvis.main:app --app-dir src --host 127.0.0.1 --port 8000`.
- `http://127.0.0.1:8000/api/v1/health` returns 200 with the contract body.
- Startup and every request write a JSON log line; the request line includes
  `method`, `path`, `status_code` and `duration_ms`.
- A request from an allowed origin receives CORS headers; any other origin does
  not.
- An invalid `settings.toml` stops the start with a `SettingsError` naming the
  fault.

**Tests**

- Unit: the extended settings (defaults, invalid values, order of checks).
- Unit: the log formatter output parses as JSON with the expected fields.
- Integration: health, CORS, and loading from a real `settings.toml` in
  `tmp_path` through the test client.

### M2: desktop toolchain and window

**Modules:** `desktop/`, `.gitignore` entries for `node_modules/` and
`src-tauri/target/`.

**Acceptance**

- The page in the window shows "Connected" when the backend runs, and "Not
  connected" with the start command when it is stopped.
- The window opens titled Jarvis without template text.
- The desktop tests pass with Node's built-in runner.

**Tests:** `tests/api.test.mjs` covers request building, a non-JSON response
and a network failure.

### M3: engine registry and real availability

**Modules:** `secrets.py`, `engines/definitions.py`, `engines/types.py`,
`engines/openai_compatible.py`, `engines/registry.py`, `api/*`,
`backend/engines.toml`, `backend/.env.example`, `desktop/src/app.js`.

**M3 note (2026-12-24):** secrets are no longer read with python-dotenv; the
strict `.env` parser in `backend/src/jarvis/secrets.py` replaced it (see
ADR-0013's dated note). The lifespan shutdown closes every engine's HTTP
client, and a failing close is logged without stopping the others.

**Acceptance**

- The page lists each engine with its availability.
- With Ollama running the local engine is `available`; with Ollama stopped it is
  `unreachable` with a detail.
- Without a key the cloud engine is `credential_missing`, and no network request
  is made for it.
- An invalid `engines.toml` stops the start with an `EngineConfigError`.

**Tests**

- Unit: definition validation and the registry with fake adapters.
- Unit: the adapter's probe with `MockTransport` (path, authorization header,
  each status, timeout).
- Integration: loading real files from `tmp_path`.

### M4: chat

**Modules:** the chat half of the adapter, `chat.py`, `api/*`.

**Acceptance**

- A chat returns the text and the identity of the engine that was selected.
- Each error in section 4 returns its status and code.
- Two concurrent requests to one engine run one at a time.
- A provider response with no text returns `provider_error`.

**Tests**

- Unit: the adapter's chat and `ChatService` with a fake adapter, including the
  queue and each error.
- Integration: the route through the test client, the error shape for 422, and
  one JSON log line per request.

### M5: conversation in the window

**Modules:** `desktop/src/app.js`, `desktop/src/index.html`,
`desktop/src/styles.css`.

**Acceptance**

- The selected engine is sent as `engine_id` on every request.
- Each turn sends the whole conversation, so the second turn carries the first.
- While waiting, the input is disabled and a loading state shows.
- An error shows its message and keeps the conversation.
- Each answer shows "Answered by" followed by `engine.provider` and
  `engine.model` from the response.

**Verification:** observed in the running window.

### M6: real end-to-end run

Acceptance, each observed and recorded with its output:

1. The backend started by the documented command answers the health call.
2. The engine list shows the local engine as available, and as unreachable once
   Ollama is stopped.
3. A chat through the local engine returns text and names `ollama` and
   `llama3.2:3b-instruct-q4_0`.
4. With the key in place, the cloud engine is available and answers with
   `gpt-oss:120b`. Without the key, the chat returns 503.
5. In the window: select an engine, send two messages, see the answer and the
   provider and model. Stop the backend and see "Not connected". Close the
   window.

The README then gains the start and stop instructions, and `AGENTS.md` gains
the `desktop/` row.

## Edge cases and failures

| Case | Behaviour | Test |
| --- | --- | --- |
| POST with a content type other than `application/json` | Rejected before processing | Integration |
| The key is valid but rejected (401 or 403) | `unauthorized` | Unit |
| The configured model is absent from the provider's list | `model_missing` | Unit |
| Provider timeout, or a 5xx answer | `engine_unavailable` or `provider_error` | Unit |
| `engines.toml` declares no engines, or a duplicate id | Startup fails | Unit, integration |
| `.env` is absent | No secrets; local engines still work | Integration |
| `.env` exists but cannot be parsed | Startup fails naming the line | Integration |
| Port 8000 in use | uvicorn fails; the page shows "Not connected" | Observed |

## 7. Risks and environment requirements

- **Log output is mixed.** uvicorn writes its own plain-text lines next to the
  backend's JSON log lines, so a consumer that parses every line as JSON would
  break. The documented start command will use uvicorn's `--no-access-log`
  from milestone M6 so that request lines appear only as JSON.
- **Toolchain.** The MSVC Build Tools need the "Desktop development with C++"
  workload (MSVC v14.x and a Windows 10 or 11 SDK); Rust must default to
  `stable-x86_64-pc-windows-msvc`. WebView2 is preinstalled on Windows 10 from
  1803. The first `npm run tauri dev` downloads many crates and takes minutes.
- **CORS origins.** A built application has origin `http://tauri.localhost` on
  Windows and `tauri://localhost` on macOS and Linux. Tauri's development
  server (CLI 2.13.1) binds `http://127.0.0.1:1430`; the older assumption of
  `http://localhost:1430` did not match what the CLI actually serves, and the
  wrong origin shows as "Failed to fetch". M2 confirmed this on this machine,
  and `settings.toml` lists both host forms of the development origin plus the
  built application's origin.
- **Address.** The page calls `http://127.0.0.1:8000`, never `localhost`, which
  may resolve to IPv6 on Windows.
- **Start and stop.** The user starts the backend by hand and stops it with
  Ctrl+C. It listens on `127.0.0.1` only.
- **Credentials.** The Orchestrator or the user puts the cloud key in
  `backend/.env` as `OLLAMA_CLOUD_API_KEY=...`. That file is Git-ignored; the
  committed `.env.example` carries placeholders. No one prints the file, tests
  use dummy values, and logs never record secrets or request headers.
- **No authentication.** Any local process can call the API while it runs.
- **Local model cold start.** Loading the model can take longer than an
  inference request; the default timeout is 120 seconds per engine.
- **Limits of this version.** Conversations and the engine selection are not
  saved between launches (except per window). The page's rendering has no
  automated tests. Memory checks for local models are not built; requests are
  only queued. The page re-checks the connection every 5 seconds, and the
  conversation stays in memory only. Enter sends a message, and Shift+Enter
  adds a newline.

## 8. New ADRs

**ADR-0012: FastAPI, uvicorn and `httpx2` for the backend API.** Pydantic v2
models define the contracts and validate configuration. `httpx2` is the only
HTTP client, used by the adapter and the tests. The backend remains unpackaged
(ADR-0004) and starts with `--app-dir src`. The interactive browser
documentation is disabled and `/openapi.json` is kept.

**ADR-0013: Configuration in validated TOML, secrets in `.env`.** `settings.toml`
and `engines.toml` are committed and validated when loaded. Secrets are read
with `python-dotenv` by the variable name given in the engine definition.
`pydantic-settings` is not used.

**ADR-0014: The first engines, adapter and routing rule.** One
OpenAI-compatible adapter serves local Ollama and Ollama Cloud; both are
configured in `engines.toml`. In this version the user's explicit selection is
the only routing, conversations are not stored on the server, and requests to
one engine run one at a time.

**ADR-0015: Tauri 2 with a static, framework-free page.** npm is a development
tool only. The page uses `fetch` and holds no credentials. The desktop
application does not start the backend.
