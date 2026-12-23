# Environment audit

Audit of the development environment on 2026-12-23, before any change was made
to the project folder. The project folder `F:\Python scripts\Djuro` contained
only `Phase 1.docx` and was not a Git repository.

The audit was read-only. Versions come from the tools themselves, and the
OpenCode configuration was checked against the server's own view of it
(`opencode api get /api/agent`, `/api/command`, `/api/model`, `/api/provider`)
and the OpenCode V2 documentation.

## Summary

| Area | State | Action taken in Phase 1 |
| --- | --- | --- |
| OpenCode | v2.2.6, working, with a global TDD workflow | None to global files; workforce added at project level |
| Python | 3.14.0 with pytest, but a shared global installation | Isolated project environment created |
| Git | 2.32.0, configured, no repository for the project | Repository initialized |
| Models | Several cloud providers available; no suitable local model | Cloud models assigned; local models documented |
| Operating system | Windows 10 Pro, not Windows 11 as the brief states | Reported |

## What already works

- **OpenCode v2.2.6** with its background service running. All four configured
  MCP servers report connected: `browse`, `filesystem`, `github`, `rea`.
- **Global instructions.** `~/.config/opencode/AGENTS.md` defines a mandatory
  test-driven workflow, and `TESTING_GUIDELINES.md` defines honesty rules,
  verdicts and the standard test report.
- **Global Tester agent.** `~/.config/opencode/agents/tester.md` is a subagent
  written in native V2 format. The server resolves it with its 12-step limit
  and its permission rules intact: it may edit only test files.
- **Global commands** `/tdd` (Build agent plus Tester) and `/test` (Tester).
- **Skills.** 64 skills under `~/.config/opencode/.opencode/skills` load for
  every project.
- **Credentials** are stored for Ollama Cloud, IteraCompute, Nvidia and OpenCode
  Console. `ollama-cloud/glm-5.4` is confirmed working: the Phase 1 session ran
  on it.
- **Python 3.14.0** with pytest 9.1.1, FastAPI 0.115.14, Pydantic 2.13.4,
  uvicorn and httpx already installed globally.
- **uv 0.10.12** and **Ollama 0.17.1** (running) are installed.
- **Git 2.32.0** with a user name and email configured.
- **Hardware.** 20 logical processors, 32 GB RAM, RTX 5060 Ti with 16 GB of
  memory and RTX 3060 with 12 GB.

## What was missing

- No repository, project instructions, project configuration or Python
  project for Jarvis.
- No Planner, Developer or Reviewer agents. OpenCode's built-in `build` and
  `plan` agents are general-purpose and carry no Jarvis responsibilities.
- No test organization, pytest configuration or project environment. The
  global Python installation is shared with unrelated work, including torch
  and numba, so tests there would not be isolated from other projects.
- No coverage tool, type checker or linter.

## What is worth knowing

- **Operating system.** The machine runs Windows 10 Pro build 19043. The Phase
  1 brief assumes Windows 11. This did not block Phase 1, but it should be kept
  in mind when choosing tools for the desktop client in a later phase.
- **Git version.** 2.32.0 dates from 2021 and is installed through Scoop. It
  was sufficient for Phase 1. Its system-wide setting `core.autocrlf=true` is
  overridden for this repository by `.gitattributes`.
- **Several Python interpreters** are installed: 3.9, 3.13 and 3.14. The `py`
  launcher defaults to 3.13 and `python` resolves to 3.14. The project pins 3.14.
- **Global `opencode.json`** works but mixes two configuration formats and has
  an uncommitted change in the Git repository at `~/.config/opencode`. It also
  holds an LM Studio entry with placeholder model names; no LM Studio server is
  running.
- **Local models are not usable for agents yet.** The only installed local
  models are Llama 3.2 3B and a 4B Qwen3 model, and the catalog reports no tool
  support for the 4B one. The graphics cards could run larger models, but none
  is installed.
- **A model listed in the catalog is not proof that it works.** Only
  `ollama-cloud/glm-5.4` was confirmed by running on it during the audit. The
  other providers and models were not exercised.
- **The global Tester's file rules** allow edits under `**/tests/**`. OpenCode
  matches whole paths, so a path must contain `/tests/` with something before
  it. A test folder at the very top of a session's directory would not match;
  `backend/tests/` does.
- **Shell exit codes are flattened.** When an OpenCode agent runs a failing
  command on its own, the shell tool reports exit code 1 whatever the real code
  was. Appending `; $LASTEXITCODE` or `; exit $LASTEXITCODE` gives the real
  code. This matters for tests, whose exit codes distinguish failure types.
- **The global Tester stops after 12 model steps.** That is its setting in the
  global definition. Writing two test files and reporting used 11 steps, and a
  revision of those tests was cut off before it finished.
- **Edit rules do not cover MCP tools.** The globally configured MCP servers
  (`filesystem` among them) are reachable by agents through permission names
  of their own. An agent whose edit rules deny every edit still had an MCP
  file operation accepted by OpenCode's permission layer. The global Tester's
  rules, which other projects also use, have the same gap; this project closes
  it for the Tester at project level only, and the global definition was left
  as it is.

## What was left untouched

Nothing in `~/.config/opencode` was modified, including its uncommitted
changes and these files: `AGENTS.md`, `TESTING_GUIDELINES.md`,
`agents/tester.md`, `commands/tdd.md`, `commands/test.md`, `opencode.json`,
`opencode.json.rea.backup`, `cli.json`, `service.json`, `.opencode/skills`, and
the configuration directory's own Git repository and history.

No global Git or Python setting was changed, and nothing was installed into
the global Python installation.

## Changes made as a result

All changes are inside the project folder and tracked in Git:

- Repository initialized on branch `main`, with `.gitignore` and
  `.gitattributes`.
- `backend/`: a uv-managed Python 3.14 project with an isolated environment.
  pytest is the only dependency.
- `.opencode/`: the workforce agents, their commands and their model
  assignments.
- `AGENTS.md` and the documents under `docs/`.
