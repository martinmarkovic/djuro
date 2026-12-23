# Engineering standards

How code in Jarvis is written and reviewed. Every change is checked against
these standards. "Must" is a rule; "prefer" is the default unless there is a
stated reason to do otherwise.

## Code quality

- **Naming.** Names say what a thing is or does. Prefer `load_settings` to
  `process`, and `retry_delay_seconds` to `d`. Booleans read as questions:
  `is_ready`.
- **Small, focused functions.** A function does one thing. If a comment is
  needed to explain a block, the block usually wants to be a function.
- **Type hints.** Every function has type hints for its parameters and return
  type. Use precise types; prefer `str | None` over an untyped default.
- **Error handling.** Failures are raised or returned explicitly with a
  message that says what went wrong and with what. Never hide an error, return
  a placeholder that looks like success, or use an exception for control flow.
  Check for errors at the boundary.
- **Documentation.** Every public module and function has a short docstring
  that says what it does and anything the signature does not show. Comments
  explain why, not what.
- **No unnecessary abstraction.** Add a class, an interface or a parameter
  when a second use needs it, not in advance. A function is enough until it is
  not.

## Architecture

- **Separation of concerns.** Each module owns one kind of knowledge. Code
  that talks to the outside (files, HTTP, a database, a model provider) stays
  separate from the logic that decides what to do.
- **Dependency inversion.** Core logic must not import a concrete external
  service. It receives an interface it needs, and the outer layer supplies the
  implementation. This is what makes the logic testable in isolation.
- **Explicit interfaces.** Modules interact through a small, documented surface.
- **No circular dependencies.** Imports point in one direction. A cycle is a
  sign that a responsibility is in the wrong place.
- **No unnecessary coupling.** A change in one area must not require edits in
  unrelated areas.
- **Independent backend.** Nothing under `backend/` may depend on Tauri, a
  browser API or a specific client. Clients talk to the backend through its
  API.

## Security

- **No secrets in code or Git.** Never write a key, password or token in code,
  tests, documentation or commits. Read secrets from environment variables or
  from `.env` files, which Git ignores. Provide `.env.example` with names and
  placeholder values only.
- **Safe configuration.** Configuration is validated when it is loaded. An
  invalid value produces a clear error, never a silent fallback to a default
  that changes behavior.
- **Input validation.** Validate every value that comes from outside the
  process: API requests, files, user text, and responses from other services,
  including model output. Validate once, at the boundary.
- **Secure defaults.** Defaults are the safe choice: off, local, least
  privilege. Listening on the network, for example, must be an explicit opt-in.
- **Permission boundaries.** Each tool and agent gets the least access it needs
  for its role. The boundaries set for the workforce agents in Phase 1 are
  listed in `AGENT_WORKFORCE.md`; later tools and agents must declare their
  boundary the same way. A boundary must cover every way of changing a file:
  an edit rule does not cover MCP tools, which have their own permission
  names.

## Dependencies

Fewer dependencies mean fewer things that break, so each addition must pay for
itself.

- Minimize dependencies. Prefer the Python standard library when it is enough.
- Prefer established, maintained libraries over new or unmaintained ones.
- Record every significant dependency and the reason for it in
  `docs/architecture/ARCHITECTURAL_DECISIONS.md`. A significant dependency is
  one that an entire subsystem builds on, or that is hard to remove later.
- Do not add a library to avoid writing a few lines.
- Avoid frontend tooling. No Node or npm dependency may be required to build,
  test or run the backend.

Dependencies in Phase 1:

| Dependency | Kind | Why |
| --- | --- | --- |
| `pytest` | development | Runs the test suite. The only dependency. |

## Git

- One commit per logical change. A commit that passes its tests and can be
  reverted alone is right-sized.
- Commit only when the full test suite passes and the change is reviewed.
- Never commit secrets, local data, caches or build output.
- Never force-push or rewrite history that others may have.
- Workflow and rollback procedures: `GIT_WORKFLOW.md`.
