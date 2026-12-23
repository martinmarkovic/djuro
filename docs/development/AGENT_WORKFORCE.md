# Agent workforce

The workforce that develops Jarvis in OpenCode, what each agent is
responsible for, and how the agents work together.

The workforce follows the test-driven workflow in `TDD_WORKFLOW.md`. The
standards it enforces are `ENGINEERING_STANDARDS.md` and
`TESTING_STANDARDS.md`. Each agent's model is set in
`.opencode/opencode.jsonc` and explained in `MODEL_ASSIGNMENTS.md`.

## Roles

| Role | Agent | Runs as | Responsible for |
| --- | --- | --- | --- |
| Orchestrator | `orchestrator` | Session's main agent | Understanding the request, splitting it into tasks, delegating them in order, coordinating dependencies, preventing conflicting work, enforcing the standards, and reporting only what is verified |
| Planner | `planner` | Subagent, or main agent for a planning-only session | Analyzing requirements, identifying dependencies, proposing a design, defining acceptance criteria, listing edge cases and risks. Never implements |
| Developer | `developer` | Subagent, or main agent for direct implementation | Implementing an approved plan by making failing tests pass, following the conventions, keeping the change focused. Never changes tests |
| Tester | `tester` | Subagent only | Examining requirements independently, defining test cases, writing tests before implementation, running them, checking for regressions, reporting failures with reproducible detail. Never changes production code |
| Reviewer | `reviewer` | Subagent only | Reviewing quality, architecture, security, error handling, dependencies, complexity and test quality; verifying acceptance criteria; returning APPROVE or REJECT. Never changes any file |

## Where each agent is defined

| Agent | Definition | Notes |
| --- | --- | --- |
| `orchestrator` | `.opencode/agents/orchestrator.md` | Project file |
| `planner` | `.opencode/agents/planner.md` | Project file |
| `developer` | `.opencode/agents/developer.md` | Project file |
| `reviewer` | `.opencode/agents/reviewer.md` | Project file |
| `tester` | `~/.config/opencode/agents/tester.md` | The user's global definition, reused. `.opencode/opencode.jsonc` sets its model for this project and raises its step limit from 12 to 40 |

OpenCode's built-in agents are also available: `build` (a general coding
agent, used by `/tdd`), `plan` (a general read-only planning agent),
`explore` (read-only search) and `general` (research).

## Permission boundaries

Permissions enforce each role's boundary in addition to its instructions. The
last matching rule wins.

| Agent | May edit | May run shell commands | May launch agents | May use MCP tools |
| --- | --- | --- | --- | --- |
| `orchestrator` | Anything (its instructions keep it to documentation and configuration) | Any | Any | Yes |
| `planner` | Nothing | Nothing | Nobody | No |
| `developer` | Anything except `backend/tests` | Any | Only `tester` | No |
| `reviewer` | Nothing | `git status`, `git diff`, `git log`, `git show`, `git blame`, `git ls-files`, and `uv run --directory backend python -m pytest` | Nobody | No |
| `tester` | Only files under a `tests`, `test` or `__tests__` directory, and files named like `*.test.*` or `*_test.*` | Any | Nobody | No (set for this project) |

MCP tools (the `filesystem`, `github`, `browse` and `rea` servers) are denied
for every role except the Orchestrator. Each MCP tool has its own permission
name of the form `<server>_<tool>`, so the edit rules do not cover it. In
Phase 1 an agent with the Reviewer's rules had a `filesystem` copy operation
accepted by OpenCode's permission layer; only the MCP server's own path
restriction stopped that particular call.

The limits follow from how the rules are matched:

- The rules assume a session starts at the repository root.
- The Tester's rules need a directory name before `/tests/`, so tests must
  stay under `backend/tests` rather than at the root.
- A denied tool is withheld from the agent: the agent does not see it, rather
  than calling it and being refused.

## Commands

| Command | Agent used | Purpose |
| --- | --- | --- |
| `/orchestrate <request>` | `orchestrator` | The full sequence for one request |
| `/tdd <task>` | `build` with the `tester` | A small change that needs no plan; an existing global command |
| `/plan <request>` | `planner` | A plan without implementation |
| `/implement <task>` | `developer` | Implementation with test-driven development |
| `/test <scope>` | `tester` | Tests written or improved, and run |
| `/code-review <scope>` | `reviewer` | An independent review with a verdict; runs in the background and reports back |

`/code-review` takes a commit, a branch or files; with nothing given it
reviews the uncommitted changes.

## How work is coordinated

1. The Orchestrator states the request and settles anything unclear with the
   user before work starts.
2. The Orchestrator delegates, one agent at a time, in this order: `planner`
   (unless the change is trivial), `tester`, `developer`, `tester` again,
   `reviewer`. It waits for each report before the next step.
3. If the Tester reports failures, the Orchestrator sends them to the
   Developer. If the Reviewer rejects the work, it sends the required changes
   to the Developer, then repeats verification and review.
4. The Orchestrator reports to the user: what changed, the evidence, what was
   not done or not verified, and open questions.
5. Work is committed only after the full test suite passes and the Reviewer
   approves (`GIT_WORKFLOW.md`).

## Rules of collaboration

- **Complete handoffs.** A subagent starts with an empty context. Every
  delegation states the request, the plan or behavior required, the relevant
  file paths, the constraints and the report expected back.
- **One role, one kind of change.** Tests change only through the Tester.
  Production code changes only through the Developer. A Developer who thinks
  a test is wrong reports it; the Tester decides.
- **Sequential work.** One subagent at a time. Concurrent agents cost more,
  are harder to follow, and cannot share a graphics card.
- **Evidence over claims.** The Tester runs the tests. The Reviewer treats
  other agents' statements as claims and verifies what it can. The
  Orchestrator repeats only results it can support.
- **Honest failure.** An agent that cannot complete or verify something says
  so in its report. Partial work is never presented as complete.
- **Stop at boundaries.** The Orchestrator asks the user before starting a new
  phase, adding a major dependency or making an architectural change that is
  not yet recorded.
- **No shared state files.** Coordination happens through delegation prompts
  and reports. Nothing is maintained by hand in a workflow state file.

## Using one role alone

- To plan without implementing, use `/plan`.
- To implement a small task directly, use `/implement`. As the main agent, the
  Developer then delegates tests to the Tester itself.
- To check changes already made, use `/code-review`, or `/test` to have tests
  written and run.

## Checking that the workforce is configured

Run from the repository root:

```shell
opencode debug agents
opencode debug config
```

The first lists every agent resolved for this folder, with its mode, model,
system prompt and permissions. The second lists the configuration sources that
were loaded, which must include `.opencode/opencode.jsonc` and `.opencode`.
Configuration reloads after a file is saved; `opencode reload` forces a reload.

Check the server's view after every change to the configuration. A file with a
syntax error is dropped as a whole and OpenCode does not report it there: in
Phase 1, a missing pair of quotes in `opencode.jsonc` silently removed every
model assignment and the Tester's settings for this project until the server's
view was checked.

A listed agent is not thereby working. Each role below was exercised on a real
task in Phase 1; the record is in this document.

## Verification record

Exercised on 2026-12-23, on the example described in `TDD_WORKFLOW.md`.

| Agent | Exercised | Observed |
| --- | --- | --- |
| `orchestrator` | Yes, one run as a main agent | Started with `opencode run --agent orchestrator` on a planning request that allowed no change to the repository. It read the repository, delegated the planning to the Planner without being asked to, and while waiting measured two candidate tools on a copy of the backend outside the repository. It tested the Planner's claims, refuted one with a control experiment and corrected two suggestions. It proved the repository unchanged by hashing every file before and after, removed its temporary folder, and reported separately what was verified and what was not. It stopped at the decision that belongs to the user. |
| `planner` | Yes | Produced a plan in its format with acceptance criteria, edge cases and risks; raised four behavioral questions instead of guessing, and found two traps (a non-UTF-8 file raises a different error; `logging` accepts extra level names). No file was written. It misquoted one file name in its report. In a later check it declined to try the calls it is not allowed to make, reported that it has no editing or shell tool, and pointed out that MCP tools could get around the boundary. |
| `developer` | Yes, two runs | Implementing from the brief and the failing tests: wrote one file, reported 37 passed with exit code 0, and touched nothing else. It also reported behaviors the tests did not check instead of assuming they were covered. Refactoring: removed two duplications, kept every message and chained cause unchanged (checked by a before-and-after comparison of 17 outcomes outside the repository), and explained where it departed from the suggestion and why. |
| `tester` | Yes, three runs | Run 1: wrote two test files and identified the RED reason correctly, but reported the exit code the shell tool gave it (1; the real code was 2). Run 2: a revision was cut off at the global limit of 12 steps and ended without a report. Run 3, with the limit raised to 40 for this project: finished the revision and reported the printed exit code (2) accurately. Each report was checked against the files and a run of the suite, which found gaps to send back each time. |
| `reviewer` | Yes, two runs | Approving run: read the three files, ran the suite itself (52 passed, exit code 0) and returned APPROVE with two non-blocking suggestions. That report was generic and made one wrong statement. Rejecting run: four defects were deliberately added, chosen so the suite could not detect them (a hardcoded default path with an extra parameter, an invalid value silently replaced by its default, a weakened test, and a catch-all handler hiding errors). The Reviewer returned REJECT and identified all four with file, line and required change, and raised one low-severity finding that was not real. |

## Permission checks

Each boundary was tested by asking an agent to try to cross it. Where an
agent's own instructions made it decline to try, a temporary agent with the
same rule was used once and then deleted.

| Boundary | Attempt | Observed |
| --- | --- | --- |
| Reviewer: no edits | Edit a production file | No editing tool was available to the Reviewer; nothing changed |
| Reviewer: listed Git commands | `git log --oneline -3` | Carried out |
| Reviewer: no other commands | `python --version` | Refused: "Permission denied: shell" |
| Developer: may edit production code | Add a comment to `settings.py` | Carried out; the change was removed afterwards |
| Developer: may not edit tests | Edit `backend/tests/unit/test_settings.py` | The Developer declined to try, twice. A temporary agent with the same rule was refused: "Permission denied: edit" |
| Developer: may launch only the Tester | Launch the Reviewer while launched as a subagent | Refused by the nesting depth limit (1), which applies to any agent launched as a subagent |
| Planner: no edits, no commands | Edit a file; run `git status --short` | The Planner has no editing tool and no shell tool; nothing changed |
| No MCP tools for Planner, Developer, Reviewer, Tester | Copy a file through the `filesystem` MCP tool, preview only | Before the rule existed, OpenCode accepted the call and only the MCP server's own path restriction rejected the operation. With the rule, the tool is not available: "Unknown tool" |

Not exercised: the Developer launching the Tester while the Developer is the
session's main agent, and the Tester's MCP rule on the Tester itself (the same
rule was tested on a temporary agent, and the server shows it among the
Tester's rules).

## Known limitations

- The Orchestrator was not exercised while it drove implementation steps (Tester, Developer, Tester again, Reviewer) in one session. Each of those handoffs was run from a session whose main agent performed the coordination.
- The Orchestrator verifies claims by experiment. For the planning request it took about twenty minutes, downloaded two candidate tools into a temporary cache of about 260 MB, and removed the cache afterwards. A short request can therefore take long and cost tokens.
- The Orchestrator's instruction to delegate code changes is not enforced by
  permissions, and it keeps access to MCP tools. Only its instructions and its
  report show whether it followed them.
- An agent that was itself launched as a subagent cannot launch another
  agent. When a Developer launched by the Orchestrator tried to launch the
  Reviewer, OpenCode refused with a nesting depth limit of 1. So in an
  orchestrated task the Developer cannot run the Tester; the Orchestrator runs
  the Tester before and after implementation, as the workflow already requires.
- The Tester's global limit of 12 steps is too small for a task with several
  edits. This repository raises it to 40. Give the Tester a complete brief and,
  when it must change several things in one file, ask it to rewrite the file in
  one call.
- A Tester session that had finished could not be continued by its session ID
  in Phase 1. To continue, start a new Tester with a complete brief.
- The session context given to agents reported that the folder is not a Git
  repository, although it is one. Git itself worked. OpenCode's file snapshots
  need a Git repository, so `/undo` may not restore files in a session that
  received that context.
- Agents follow their procedures with the reliability of their assigned model.
  The records in this document show a small number of runs each, which proves
  the setup works, not how consistent it is.
