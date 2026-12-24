# Jarvis: project instructions

These instructions apply to every agent working in this repository. They add
to the global instructions in `~/.config/opencode/AGENTS.md`, whose mandatory
test-driven development workflow applies here in full.

## What this repository is

Jarvis is a desktop-first AI assistant with an independent backend. Phase 1
established the development infrastructure (workforce, testing, standards).
Phase 2 is building the first working application now: the backend
(`backend/`) and the desktop window (`desktop/`), one tested milestone at a
time, following the plan in `docs/plans/2026-12-24-phase2-first-application.md`.
No phase beyond Phase 2 may be started, and no feature outside that plan may
be added, without the user asking for it and the plan or an ADR recording it.

## Layout

| Path | Contents |
| --- | --- |
| `backend/src/jarvis/` | Python package for the backend |
| `backend/tests/unit/` | Unit tests |
| `backend/tests/integration/` | Integration tests |
| `backend/pyproject.toml` | Project metadata, dependencies, pytest settings |
| `desktop/src/` | The desktop page (static HTML, CSS and JavaScript, no build step) |
| `desktop/src-tauri/` | The Tauri 2 desktop shell (identifier `dev.jarvis.desktop`) |
| `desktop/tests/` | Node tests for the desktop API client |
| `docs/development/` | Workflow, testing, engineering and Git standards |
| `docs/architecture/` | Architecture overview and decision record |
| `.opencode/agents/` | Workforce agents |
| `.opencode/commands/` | Workforce commands |
| `.opencode/opencode.jsonc` | Model assignment for each agent |

The backend must stay independent of any desktop, web or mobile client. Do not
put client code, Tauri code or browser-specific code under `backend/`.

## Commands

Run every command from the repository root.

| Task | Command |
| --- | --- |
| Install or update the environment | `uv sync --directory backend` |
| Run all tests | `uv run --directory backend python -m pytest` |
| Run unit tests only | `uv run --directory backend python -m pytest tests/unit` |
| Run integration tests only | `uv run --directory backend python -m pytest tests/integration` |
| Desktop tests | `npm --prefix desktop test` |
| Open the desktop window | `npm --prefix desktop run tauri dev` (with the backend running; see `README.md`) |

- Use this test command exactly, and report it with its result. Do not use the
  global Python installation, and do not install packages outside the project
  environment.
- Run the test command with `; $LASTEXITCODE` appended and report the number
  it prints. On this machine, a command run on its own is reported with exit
  code 1 whatever its real code was.
- pytest exits with code 5 when it collects no tests. That is not a test
  failure, but it is never a passing result.

## Choosing how to work

- For a feature, a change that touches several files, or anything that needs a
  plan: use the Orchestrator (`/orchestrate`). It delegates in order to the
  Planner, the Tester, the Developer and the Reviewer.
- For a small change that needs no plan: use `/tdd`, which runs the Build agent
  with the Tester.
- To use one role alone: `/plan`, `/implement`, `/test`, `/code-review`.
- Start sessions at the repository root. The agents' file permissions are
  written relative to it.

Rules that always apply:

- The Tester writes the tests and is the only role that changes them. The
  Developer writes the production code and is the only role that changes it.
- Launch one subagent at a time and wait for its report.
- Model assignments live in `.opencode/opencode.jsonc`. Do not put model names
  anywhere else.
- Details and the reasons for these rules: `docs/development/AGENT_WORKFORCE.md`.

## When a test fails

The global testing guidelines, at `~/.config/opencode/TESTING_GUIDELINES.md`,
apply in full: the honesty rules, the verdicts (PASS, PASS WITH WARNINGS, FAIL,
BLOCKED) and the standard test report.

Find the cause before changing anything, and say which of these it is:

1. **Wrong implementation.** The test is right. The Developer fixes the code.
2. **Wrong test.** The test does not match the agreed behavior. The Tester
   corrects the test. This is never done to make a failing implementation pass.
3. **Environment or configuration.** The interpreter, paths, settings or
   permissions are wrong. Fix the environment, not the code or the tests.
4. **Missing dependency.** Something is not installed or the version is wrong.
   Install or declare it, and record why if it is new.

## Code conventions

- Write small functions that do one thing, with names that say what they do.
- Add type hints to every function.
- Make errors explicit: raise or return a clear error. Never hide a failure or
  return a placeholder result.
- Validate input at the boundary, where data enters the backend.
- Keep a module's dependencies pointing in one direction. No circular imports.
- Do not add an abstraction, a parameter or a feature that nothing needs yet.
- Keep secrets out of the code and the repository. Read configuration from the
  environment or from ignored local files.
- Document why each dependency is added, in
  `docs/architecture/ARCHITECTURAL_DECISIONS.md`.
- Full standards: `docs/development/ENGINEERING_STANDARDS.md`.

## Commits

Commit only after the full test suite passes and the Reviewer approves. Make
one commit per logical change and describe what and why.

Publishing is separate from committing. Never push unless the user agreed, and
never force-push. Before a push, propose the next version number and wait for
the user's yes: a push publishes a numbered version together with the new save
points. Details, versions and rollback: `docs/development/GIT_WORKFLOW.md`.

## Architectural requirements for later phases

These are requirements on future work, not work for today. The details are in
`docs/architecture/JARVIS_ARCHITECTURE_OVERVIEW.md`.

- AI engines of many kinds, for text, speech, vision and retrieval, come from
  one provider-independent registry and are configured, never hardcoded.
  Local and cloud engines are equal choices: the user can pick any model by
  hand, at any time, for any task, and a hand-picked model always beats
  automatic routing. Whatever handled a request is stated in the answer.
- Local model use must respect available memory, load models one at a time and
  queue requests. Never assume unlimited concurrent inference, and never
  assume that two graphics cards pool their memory.
- Explicit user commands are handled by deterministic application code, not
  sent to a language model.
- An action counts as successful only when the service that performs it
  confirms it. A statement generated by a model is not proof.
- Personal memory and knowledge documents are separate kinds of information,
  and both can be searched and traced to their source.
- Every major subsystem has automated tests, a health check and clear failure
  reporting. A subsystem is not complete because its interface renders or its
  configuration exists.
