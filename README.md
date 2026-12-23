# Jarvis

Jarvis is a desktop-first AI assistant with an independent, continuously
running backend. The repository is at the end of Phase 1: it contains the
development setup (workforce, testing, standards) and no application features
yet.

## Getting started

Run all commands from the repository root. Python 3.14 and
[uv](https://docs.astral.sh/uv/) are required.

```shell
uv sync --directory backend
uv run --directory backend python -m pytest
```

## Working with the agent workforce

| Command | What it does |
| --- | --- |
| `/orchestrate <request>` | Runs the full workforce: plan, tests first, implementation, verification, review |
| `/tdd <task>` | Runs a small change through the Build agent with the Tester |
| `/plan <request>` | Produces a plan without implementing |
| `/implement <task>` | Implements with test-driven development |
| `/test <scope>` | Writes or improves tests and runs them |
| `/code-review <scope>` | Independently reviews changes and returns a verdict |
| `/release <version>` | Publishes a version branch: re-checks, asks you, merges into `main` and pushes. No tags |

Model assignments for each agent are in `.opencode/opencode.jsonc`.

## Documentation

- `AGENTS.md`: instructions every agent follows
- `docs/development/`: environment audit, workforce, model assignments, TDD
  workflow, testing, engineering and Git standards
- `docs/architecture/`: architecture overview and decision record
