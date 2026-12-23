# Model assignments

Which model each workforce agent uses, why, and how to change it. Assignments
are configuration, not code: every value lives in `.opencode/opencode.jsonc`.

These assignments govern the development workforce only. Jarvis itself follows
ADR-0009 and ADR-0010 in `docs/architecture/`: it will support local and cloud
AI engines as equal choices, behind its own engine registry and router, with
preferences that belong to the user. Nothing here constrains Jarvis's engines.

## Criteria

An assignment considers coding ability, reasoning ability, context capacity,
testing and debugging ability, cost and speed, and whether the model runs
locally or in the cloud. The largest or most expensive model is not assumed to
be best. A role gets the cheapest model that does that role reliably.

## Current assignments

| Role | Agent | Model |
| --- | --- | --- |
| Orchestrator | `orchestrator` | `ollama-cloud/glm-5.4` |
| Planner | `planner` | `ollama-cloud/glm-5.4` |
| Developer | `developer` | `ollama-cloud/glm-5.4` |
| Tester | `tester` | `ollama/gpt-oss:120b-cloud` |
| Reviewer | `reviewer` | `ollama/gpt-oss:120b-cloud` |

All five run in the cloud. Source code and file contents are therefore sent to
the provider.

## Reasons

**Orchestrator, Planner and Developer: `ollama-cloud/glm-5.4`.** It is the only
model confirmed on this machine to sustain a long session with many tool calls:
the Phase 1 session itself ran on it. Its listed context is large enough for a
whole plan plus the related code. Orchestrator and Planner use it for
reasoning and judgment; Developer uses it because a coding specialist that is
known to work here has not yet been established (see Alternatives). The three
roles run at different times, so they do not compete for capacity.

**Tester and Reviewer: `ollama/gpt-oss:120b-cloud`.** This is the model already
assigned to the global Tester, so the Tester assignment preserves an existing
choice that works. The Reviewer uses a model from a different family than the
Developer, which reduces the chance that both miss the same problem. The same
model had the Reviewer role in the user's earlier setup. Both roles are narrow:
a checklist, a small amount of code and a fixed report format.

## Catalog facts

From OpenCode's model catalog on this machine (`opencode models`, and the
server's model list). Cost is in USD per million tokens as published by the
catalog's data source. A dash means the catalog lists no value.

| Model | Tool support | Context | Cost in | Cost out | Reasoning variants |
| --- | --- | --- | --- | --- | --- |
| `ollama-cloud/glm-5.4` | Yes | 1,048,576 | 1.40 | 4.40 | low, high, max |
| `ollama/gpt-oss:120b-cloud` | Yes | 131,072 | – | – | – |
| `ollama-cloud/gpt-oss:120b` | Yes | 131,072 | 0.15 | 0.60 | low, medium, high |
| `ollama-cloud/deepseek-v4.1-flash` | Yes | 1,048,576 | 0.15 | 0.60 | low, high, max |
| `ollama-cloud/deepseek-v4-pro` | Yes | 1,048,576 | 0.66 | 1.98 | low, high, max |
| `ollama-cloud/kimi-k2.7-code` | Yes | 262,144 | 0.95 | 4.00 | – |
| `ollama/qwen3-coder:480b-cloud` | Yes | 262,144 | – | – | – |
| `iteracompute/anthropic/claude-sonnet-5-5` | Yes | 1,000,000 | 1.00 | 5.00 | low to max |
| `iteracompute/openai/gpt-6.1-sol` | Yes | 1,050,000 | 1.60 | 8.00 | low to xhigh |
| `ollama/llama3.2:3b-instruct-q4_0` (local) | Yes | 131,072 | – | – | – |
| `ollama/my-model-name:latest` (local) | No | 262,144 | – | – | – |

A listed context or cost is catalog metadata, not a measurement on this
machine.

## Alternatives

None of these was tested in Phase 1. They are candidates, with the facts that
make them worth trying and the risk in doing so.

| Model | Suits | Why try it | Risk |
| --- | --- | --- | --- |
| `ollama-cloud/gpt-oss:120b` | Tester, Reviewer | The default model through a direct connection, so it does not depend on the local Ollama application running | Unverified route |
| `ollama-cloud/deepseek-v4.1-flash` | Tester, Developer when cost matters | Lowest listed cost with a large context | Unverified; quality unknown here |
| `ollama-cloud/deepseek-v4-pro` | Planner, Reviewer | Mid-priced, large context | Unverified |
| `ollama-cloud/kimi-k2.7-code` | Developer | A code-oriented model | Unverified; small output limit for its price |
| `ollama/qwen3-coder:480b-cloud` | Developer | A coding model already present in the user's Ollama | Unverified; tool reliability through the local server unknown |
| `iteracompute/anthropic/claude-sonnet-5-5` | Developer, Reviewer | A different vendor; credentials are stored | Unverified; higher cost |
| `iteracompute/openai/gpt-6.1-sol` | Developer, Reviewer | A different vendor; credentials are stored | Unverified; highest listed cost |
| `opencode/deepseek-v4.1-flash-free` | Low-stakes tasks | Free | Unverified; free offerings can change |

## Local models

Local models keep code on the machine and cost nothing per request, but no
installed local model is suitable for an agent today:

- The only local models are a 3B model and a 4B model. Both are too small for
  work that needs reliable tool calls and careful reasoning.
- The catalog lists no tool support for the 4B model, so agents cannot use it.

The machine this is being built on has an RTX 5060 Ti with 16 GB and an RTX
3060 with 12 GB of graphics memory, and 32 GB of system memory, with a planned
upgrade to 128 GB. The two cards are two separate machines from the engine's
point of view, not one combined pool of 28 GB: where a model runs, and whether
several run at once, depends on the engine, the cards, the model's
architecture and how memory is allocated. These are today's facts for this
development machine, not a requirement on Jarvis deployments.

To use a local model, install it, check that the catalog shows tool support,
run the role's task with it, and record the result here before making it the
default. Models that share one graphics card must not run at the same time.

## Changing an assignment

1. Confirm the ID with `opencode models`.
2. Change the value in `.opencode/opencode.jsonc`. Agent files never name a
   model.
3. Run a small real task with that agent and check that it followed its
   procedure and returned its report.
4. Record the outcome in this document.

A model that is listed is not thereby available: credentials, quotas and the
local server decide that.

## Running several agents

Run one subagent at a time and wait for its report. The Orchestrator and
Developer prompts say the same. Concurrent agents cost more, make results
harder to follow, and cannot share a graphics card.

## Verification record

The table is updated as each assignment is exercised on this machine.

| Agent | Exercised in Phase 1 | Result |
| --- | --- | --- |
| `orchestrator` | Yes | Ran as a main agent for one planning request on `ollama-cloud/glm-5.4`: delegated, verified the Planner's claims by experiment, kept the repository unchanged and reported what it had not verified. |
| `planner` | Yes | Completed a planning task in the Planner's format, on the assigned model. |
| `developer` | Yes, two runs | Implemented a module from failing tests and refactored it, on `ollama-cloud/glm-5.4`. Both runs reported the printed exit code (0) accurately, and both were confirmed by an independent run of the suite. |
| `tester` | Yes, three runs | Worked on `ollama/gpt-oss:120b-cloud`. Used 11 of its 12 steps to write two test files and report; a multi-part revision exceeded 12 steps and stopped without a report. It completed the revision with the limit raised to 40 and when told to rewrite each file in one call. Its reports were accurate except for an exit code it took from the shell tool. |
| `reviewer` | Yes, two runs | On `ollama/gpt-oss:120b-cloud`: approved a clean change and rejected a change with four planted defects, finding all four. One of its findings was not real, and one statement in its approving report was wrong, so its reports also need checking. |
