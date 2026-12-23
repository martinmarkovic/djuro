# Architectural decisions

Each decision records what was decided, why, what it costs and how to undo it.
New decisions are appended; an existing decision is changed by adding a new
one that supersedes it, never by rewriting history.

Every decision below was made in Phase 1 and is in effect. Each one awaits the
user's confirmation; if one is rejected, its "How to reverse" section applies.

## Dependencies

Every significant dependency is listed here with its reason, as required by
`docs/development/ENGINEERING_STANDARDS.md`.

| Dependency | Kind | Reason | Decision |
| --- | --- | --- | --- |
| `pytest` | development | Runs the test suite. Established, maintained, and sufficient for unit and integration tests. | ADR-0003 |

The Python standard library needs no entry.

## ADR-0001: One repository, with the backend in `backend/`

- **Context.** Jarvis has an independent backend and a separate desktop client
  that must not be coupled to it. Phase 1 needed a home for the Python project.
- **Decision.** One repository at the project root. The Python project lives in
  `backend/` (package `backend/src/jarvis`, tests in `backend/tests`). Shared
  documents live in `docs/`, and project instructions in `AGENTS.md` at the
  root. A future desktop client gets its own directory beside `backend/`.
- **Consequences.** Test commands name the directory:
  `uv run --directory backend python -m pytest`. Agents' file permissions can
  tell backend code from other code by path. The client and the backend share
  a history, which suits one developer.
- **How to reverse.** Move `backend/` to its own repository, or move its
  contents up to the root, then update the commands in `AGENTS.md` and the path
  rules in `.opencode/agents/developer.md` and `reviewer.md`.

## ADR-0002: Python 3.14 in an isolated environment managed by uv

- **Context.** The machine's global Python installation is shared with
  unrelated projects, and three interpreter versions are installed.
- **Decision.** The backend requires Python 3.14, pinned in
  `backend/pyproject.toml` and `backend/.python-version`. Its dependencies are
  installed in `backend/.venv` by uv from the committed `backend/uv.lock`.
- **Consequences.** Tests do not see or disturb other projects. Setup is one
  command, `uv sync --directory backend`, and uv must stay installed. Python
  3.14 was chosen because it is the interpreter the existing backend-related
  packages on this machine are installed for.
- **How to reverse.** Change `requires-python` and `.python-version`, run
  `uv sync` again, and update the commands in the documentation.

## ADR-0003: pytest is the only test dependency

- **Context.** Phase 1 required unit tests, integration tests, fixtures,
  isolation from dependencies and a single command to run everything.
- **Decision.** pytest with fixtures, `monkeypatch` and parametrization covers
  all of it. No coverage, type-checking or linting tool is added in Phase 1.
- **Consequences.** Coverage is not measured and type hints are checked only by
  review. Each of those tools is a separate decision when the need is felt.
- **How to reverse.** Add the tool to the `dev` group in `backend/pyproject.toml`
  and record it here with its reason.

## ADR-0004: No packaging of the backend yet

- **Context.** The tests need to import `jarvis` from `backend/src/jarvis`.
- **Decision.** `backend/pyproject.toml` declares no build system. pytest finds
  the package through its `pythonpath` setting. The backend is not installed as
  a package.
- **Consequences.** One less tool and nothing to build. The backend cannot yet
  be installed or distributed, which is acceptable because there is nothing to
  distribute.
- **How to reverse.** Add a `[build-system]` table, run `uv sync`, and record
  the build backend here.

## ADR-0005: The workforce is project-scoped, with models in one file

- **Context.** The global OpenCode configuration already provides a working
  Tester, TDD commands and testing guidelines, and it is shared with other
  projects.
- **Decision.** The Jarvis agents (Orchestrator, Planner, Developer, Reviewer)
  are defined in `.opencode/agents/` in this repository. The global Tester is
  reused. `.opencode/opencode.jsonc` sets each agent's model, no agent prompt
  contains a model name, and for this repository only it raises the Tester's
  step limit from 12 to 40.
- **Consequences.** Other projects are unaffected. All five assignments are
  changed in one file. The repository must be the session's working directory
  for the agents to be available. The Tester's global limit of 12 steps was
  observed to cut off a test revision before it finished, which is why the
  limit is higher here; a higher limit also allows a longer, more expensive
  run.
- **How to reverse.** Move the agent files to `~/.config/opencode/agents/`.

## ADR-0006: Permission boundaries by role

- **Context.** The roles must stay independent: the Tester writes tests and
  nothing else, the Developer writes production code and not tests, and the
  Planner and Reviewer change nothing.
- **Decision.** Each agent's permissions enforce its boundary: the Planner
  and Reviewer cannot edit any file; the Reviewer may run only read-only Git
  commands and the test command; the Developer cannot edit `backend/tests`;
  and the Planner, Developer, Reviewer and Tester may not use MCP tools. The
  Tester's other limits come from its global definition.
- **Consequences.** A role cannot do another role's work even by mistake. When
  a test is wrong, the Developer must report it instead of editing it. The
  rules match file paths, so they assume sessions start at the repository
  root. MCP tools are denied because each has its own permission name, which
  the edit rules do not cover: in Phase 1 an agent with the Reviewer's rules
  had an MCP file operation accepted by OpenCode's permission layer.
- **How to reverse.** Edit the `permissions` block of the agent file.

## ADR-0007: Cloud models by default, one agent at a time

- **Context.** Agents need a model that can call tools reliably. The only
  local models installed are too small for that. The graphics cards could run
  larger local models, but installing one takes time and disk space.
- **Decision.** All workforce agents use cloud models through Ollama by
  default. The assignments and their alternatives are in
  `docs/development/MODEL_ASSIGNMENTS.md`. Subagents run one at a time.
- **Consequences.** Source code is sent to the model provider. Work depends
  on network access and on the provider's availability and quotas. Only the
  assigned models were exercised in Phase 1; quality differences between
  candidate models were not measured.
- **How to reverse.** Change a model in `.opencode/opencode.jsonc`.

**Amended by ADR-0009**, which states what this decision governs (the
development workforce only) and what it must not govern (Jarvis's own engines).

## ADR-0008: Numbered versions, published only with the user's yes

- **Context.** The project runs in phases, and the user wants each published
  state of `main` to carry a number, and to agree before anything is pushed.
- **Decision.** The phase gives the first number and each published, working
  state inside it gives the second: a publish during Phase 1 is `v1.0`, `v1.1`
  and so on, and from Phase 2 on the numbers start at `v2.0`. A third number
  is reserved for a correction. Phase 1 as it exists was preparation of the
  workshop only, so nothing has been published and no version number exists
  yet; while nothing is published, `backend/pyproject.toml` carries `0.1.0`,
  which marks work in development rather than a version. Each published
  version is a Git tag on `main`, and `pyproject.toml` then carries that
  number. Pushing is set to `ask` in the project configuration, so no agent
  pushes without a decision from the user. The `/release` command bundles
  checking, tagging and pushing behind the user's confirmation.
- **Consequences.** Nothing is published by accident and the preparation stays
  unnumbered until real work is published. Any published state can be found
  again by its number, in Git and on GitHub. Unpublished work stays on this
  machine until the user says yes. Pushes in a session that cannot ask (for
  example a scripted run) are refused, and that session reports it.
- **How to reverse.** Remove the permission rule and the `/release` command, and
  return `version` in `backend/pyproject.toml` to `0.0.0`.

**Amended by ADR-0011**: versions are carried by branch names, Git tags are
not used, and the third number counts tasks rather than corrections.

## ADR-0009: Local and cloud AI are equal choices for Jarvis (amends ADR-0007)

- **Context.** ADR-0007 chose cloud models for the development workforce.
  Read without that context, it could look like a permanent assumption about
  Jarvis itself.
- **Decision.** For Jarvis as an application: the user can select any available
  local or cloud engine by hand, change models at any time, assign different
  models to different tasks, and optionally turn on automatic routing with
  preferences they configure themselves. Local and cloud providers are
  interchangeable wherever their capabilities permit. Features that only one
  provider has stay reachable through that provider's adapter. Nothing in
  Jarvis may depend on a particular cloud provider, and nothing may depend on
  a particular local inference engine. How this works, and who decides what,
  is recorded in ADR-0010.
- **Consequences.** Jarvis needs its own engine registry, router and adapters,
  the user's preferences in Jarvis's own database with defaults from its
  configuration, and health and availability reporting for every engine.
  A model picked by hand always wins over automatic routing, and every answer
  names the engine that handled it. The development workforce keeps the model
  assignments from ADR-0007; those choices are tooling for development and say
  nothing about Jarvis's engines. They were not changed by this decision.
- **How to reverse.** Restore the cloud-first reading for Jarvis, which this
  decision supersedes. No application code exists yet, so nothing has to be
  rewritten.

## ADR-0010: The Engine Registry, the Jarvis Router, and the provider adapters

- **Context.** Jarvis will use AI engines of several kinds, not only text
  models, from several providers, local and cloud.
- **Decision.** Three responsibilities stay separate:
  - **The Engine Registry** knows which engines are available and what each one
    is: a unique identity, the provider, the engine type (LLM,
    speech-to-text, text-to-speech, OCR, embeddings, reranking, image, video
    and audio processing, or another kind as needed), the model identifier,
    capabilities, configuration, availability and health status, and resource
    requirements where relevant. Engines are independently replaceable, and
    adding a provider does not rewrite the application core.
  - **The Jarvis Router** picks an engine for each request. It may weigh: the
    user's preferences, the task type, the capabilities a task needs, the
    quality the task needs, a local or a cloud preference, the memory
    available, the engines' loading state, availability, latency, cost and
    privacy needs, and any explicit selection by the user, which wins.
  - **The Provider Adapters** connect Jarvis to real engines and services:
    Ollama, LM Studio, OpenAI-compatible APIs, other cloud providers,
    Whisper-compatible speech-to-text, dedicated text-to-speech and OCR
    engines. LiteLLM may be evaluated as one optional adapter or gateway. It
    owns none of Jarvis's preferences, application logic or routing.
- **Consequences.** The three parts touch only through explicit API contracts
  and can be tested separately. Automatic routing, when it is switched on, is
  transparent: an answer states which engine handled it. The user's
  preferences live in the application database; the configuration supplies
  sensible defaults. No hard-wired local-first or cloud-first preference
  exists.
- **Deferred.** Which engines to build first, which adapters to start with,
  and whether LiteLLM is used at all are decisions for later phases.
- **How to reverse.** Fold the responsibilities together or give them to an
  outside tool; no code exists yet to change.

## ADR-0011: Versions live in branch names; tags are not used (amends ADR-0008)

- **Context.** The user could not find the version on GitHub's front page,
  because Git tags sit apart from what a repository page shows, and asked that
  versions be carried by branch names instead, one branch per task.
- **Decision.** Every task gets its own version branch: the phase gives the
  first number, a branch is named `v<phase>.<step>.<task>`, and the third
  number counts the tasks, giving `v1.0.1`, `v1.0.2` and so on. The second
  number moves up only when the user calls a step complete, for example to
  `v1.1.1`, and Phase 2 starts at `v2.0.1`. Publishing a version means:
  re-run the checks, set `backend/pyproject.toml` to that number, merge the
  version branch into `main` with a merge commit that names it, and push
  `main` together with the version branch, so GitHub's Branches page lists
  it. No Git tags are created; the earlier `v1.0` tag was replaced by a
  branch with the same name pointing at the same published save point.
- **Consequences.** Versions are visible on GitHub's Branches page and stay
  listed after they are merged. Branch names carry no topic, so the save
  points' messages describe the work. A number is handed out when a branch is
  created, and a branch that is abandoned without publishing leaves a gap,
  which is accepted. `backend/pyproject.toml` carries the latest published
  version; `0.1.0` still meant "in development" before any publication.
- **How to reverse.** Return to tags as in ADR-0008, or to neither kind of
  marker: delete the version branches and tag the published save points
  instead.

## Decisions deliberately deferred

- Versions and roles of FastAPI, Pydantic, uvicorn and the database layer.
- Which engines to build first, the first provider adapters, and whether
  LiteLLM is used as an adapter.
- The vector store and document processing.
- Speech-to-text and text-to-speech engines.
- The structure of workers for background processing.
- The client technology and how the desktop, web and mobile clients are built.
- A coverage tool, a type checker and a linter.
- Rules for the GitHub repository (protection of `main`, required reviews) and
  a branching policy for more than one developer.

### Notes for the deferred decisions

- **Remote repository.** The user created the repository on GitHub during
  Phase 1 and it is public. The `main` branch is pushed there. Before the first
  upload, the save points were rewritten to carry GitHub's anonymous email
  address instead of a personal one, and that address is set for this
  repository only. The repository name (`djuro`) differs from the project name
  (Jarvis); the folder was named first.

- **Type checker.** An Orchestrator run in Phase 1 measured candidates on a
  copy of the backend; nothing was installed in the project. It reported that
  mypy 2.5.0 in strict mode passes on the production code as it is, adds six
  packages (about 38 MB installed), takes about 1.2 seconds on a first run and
  0.2 seconds with its cache, and requires a change to one line in a test. It
  rejected pyright because it needs a Node runtime, which the standards
  exclude for the backend. These figures come from that run and were not
  measured again independently. The full plan is in the OpenCode session titled
  "Phase 1 orchestrator check".
