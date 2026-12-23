# Jarvis architecture overview

Jarvis is a desktop-first AI assistant with an independent, continuously
running backend. This document describes the target architecture and the
principles that later phases must follow. Nothing in it has been built: Phase 1
produced development infrastructure only.

## Target architecture

| Concern | Target |
| --- | --- |
| Desktop application | Tauri 2 |
| Frontend | Lightweight web technology |
| Backend | Python with FastAPI |
| API contracts | Pydantic |
| First database | SQLite |
| Later database | PostgreSQL |
| AI engines | One registry covering text, speech, vision and retrieval engines |
| Local AI engines | Ollama today, reached through an adapter; local is never mandatory |
| Cloud AI engines | Cloud providers of the user's choice, reached through adapters; cloud is never mandatory |
| Knowledge | Qdrant with document processing |
| Background work | Python workers |
| Later clients | Web and mobile |

The backend is the core of Jarvis. It runs whether or not a desktop window is
open, and every client, desktop, web or mobile, uses the same API. No core
logic may depend on Tauri, on a browser API or on one client.

## Working principles

These hold for every part of Jarvis:

- Modular architecture, with clear service boundaries.
- Loose coupling and no circular dependencies.
- Provider independence: no hidden provider-specific assumptions, and provider
  features exposed only through adapters.
- Replaceable engines: any engine can be exchanged without rewriting the
  application core.
- Centralized orchestration in the backend; no monolithic application logic,
  and no unnecessary microservices.
- Explicit API contracts between components.
- Independent testing of each component.

Together these mean one coherent Jarvis application built of independent,
extensible modules.

## Qualities required of every part

- **Modular.** Each subsystem can be understood, tested and replaced alone.
- **Testable.** Logic is separated from external services so it can be tested
  without them.
- **Maintainable.** Clear structure, few dependencies, documented decisions.
- **Ready to grow.** A design that works for years of change; nothing is built
  ahead of its need.

## Principles for later phases

These are requirements on future work. Phase 1 did not implement them.

### A. The AI Engine Registry, the router and the adapters

Jarvis uses AI engines of several kinds, not only text models. The registry
concept covers, at minimum: LLM, speech-to-text, text-to-speech, OCR,
embeddings, reranking, and image, video and audio processing.

Three responsibilities are kept apart:

1. **The Engine Registry** knows which engines are available and what each one
   is. For an engine it holds: a unique identity, its provider, its engine
   type, the model identifier, its capabilities, its configuration, its
   availability and health status, and its resource requirements where
   relevant.
2. **The Jarvis Router** chooses an engine for a request. It may weigh the
   user's preferences, the task type, the required capabilities, the quality
   the task needs, a local or a cloud preference, the memory available, the
   engines' loading state, availability, latency and cost, and privacy needs.
   Whatever the user selected by hand wins over any automatic choice, and the
   user can turn automatic routing off.
3. **The Provider Adapters** connect Jarvis to actual engines and services:
   Ollama, LM Studio, OpenAI-compatible APIs, other cloud providers,
   Whisper-compatible speech-to-text, dedicated text-to-speech and OCR engines.
   LiteLLM may be evaluated as one optional adapter or gateway. It is never the
   owner of Jarvis's preferences, logic or routing.

Local and cloud engines are equal choices. The user selects and changes models
at any time, assigns different models to different tasks, and configures their
own routing preferences. Nothing may force Jarvis onto a cloud provider, and
nothing may force it onto one local engine.

The engine registry is not tied to any one provider. Engines are configured,
never hardcoded in application logic. Every response says which engine handled
it, so a guess is impossible. The user's preferences, defaults and fallback
rules are Jarvis's own data, held in its application database; the
configuration supplies only sensible defaults.

It rules out code that names a model or a provider as a constant, a router that
cannot be overridden by the user, an adapter that owns preferences or routing,
and any guess about which engine answered a request.

### B. Resource management

Running a local model must take account of the machine. Memory on the
graphics card and in system RAM is limited, so models must be loaded and
unloaded, context size must be budgeted, and concurrent requests must be
queued by priority. Unlimited concurrent inference must never be assumed.

Two graphics cards are not one combined pool of memory. Where a model runs,
and whether several run at once, depends on the inference engine, the cards,
the model's architecture and how memory is allocated.

It rules out starting a second model load without checking memory, running
requests in parallel by default, and assuming that two cards pool their memory.

### C. Command routing

An explicit command is handled by deterministic application code wherever
possible. Examples: switch model, stop speaking, capture a memory, cancel an
operation, start a comparison. A command should not be sent to a language model
when code can handle it.

It rules out routing an exact command through a model and depending on the
model's wording to trigger it.

### D. Verified actions

Jarvis never reports that an operation succeeded unless the service that
performs the operation confirms it. Every action produces a result or a receipt
that can be checked. Text produced by a language model is not proof that
anything ran.

It rules out treating a model's "done" as success, and reporting success
before the confirmation arrives.

### E. Memory and knowledge are separate

Personal memory is information about the user: preferences, facts, decisions
and context. Knowledge is reference material: documents, notes, courses,
repositories. They are stored and searched differently, and both must be
searchable and traceable to where a piece of information came from. Markdown
remains a human-readable format where it fits.

It rules out one undifferentiated store, and any stored fact that cannot be
traced back to its source.

### F. Independent backend

The backend must not depend on its desktop frontend. It must eventually serve
desktop, web and mobile clients and run headless on a server. Core application
logic must not be coupled to Tauri or to browser-specific APIs.

It rules out importing client code from the backend, and business logic that
lives only in the desktop application.

### G. Verification and preflight

Every major subsystem must have automated tests, a health check, integration
tests, end-to-end verification and explicit failure reporting. A feature is
not complete because its interface renders or its configuration exists.

It rules out calling a subsystem done before it has been exercised and
observed to work.

## The machine it is being built on

This is the current development environment. A machine Jarvis is deployed on
later can differ; this is not a requirement of the architecture.

| Component | State |
| --- | --- |
| Graphics card 1 | NVIDIA RTX 5060 Ti with 16 GB of graphics memory |
| Graphics card 2 | NVIDIA RTX 3060 with 12 GB of graphics memory |
| System memory | 32 GB now; a planned upgrade to 128 GB |
| Operating system | Windows 10 Pro build 19043 |

The two graphics cards are two separate machines from the engine's point of
view. They are not one combined pool of 28 GB. Where a model runs, and whether
several run at the same time, depends on the engine, the cards, the model's
architecture and how memory is allocated.

## What Phase 1 provides toward this

| Requirement from Phase 1 | Where it lives |
| --- | --- |
| A place for the independent backend | `backend/` |
| Automated tests for the backend | `backend/tests/` with pytest |
| Engineering and testing standards that encode the principles | `docs/development/` |
| Records of decisions | `ARCHITECTURAL_DECISIONS.md` |
| A workforce that verifies before it reports | `.opencode/agents/` |

## What is not decided yet

The exact roles and versions of FastAPI, Pydantic, SQLite access and the vector
store, which AI engines to build first and which engines and providers to
connect through which adapters at the start, whether LiteLLM serves as an
adapter, the internal module structure of the backend, and how clients will be
built are decisions for later phases. Each must be recorded in
`ARCHITECTURAL_DECISIONS.md` when it is made.
