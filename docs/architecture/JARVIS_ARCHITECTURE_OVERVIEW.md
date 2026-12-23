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
| Local AI | Ollama |
| Model access | A provider abstraction, possibly LiteLLM |
| Knowledge | Qdrant with document processing |
| Voice | Local speech-to-text and text-to-speech |
| Background work | Python workers |
| Later clients | Web and mobile |

The backend is the core of Jarvis. It runs whether or not a desktop window is
open, and every client, desktop, web or mobile, uses the same API. No core
logic may depend on Tauri, on a browser API or on one client.

## Qualities required of every part

- **Modular.** Each subsystem can be understood, tested and replaced alone.
- **Testable.** Logic is separated from external services so it can be tested
  without them.
- **Maintainable.** Clear structure, few dependencies, documented decisions.
- **Ready to grow.** A design that works for years of change; nothing is built
  ahead of its need.

## Principles for later phases

These are requirements on future work. Phase 1 did not implement them.

### A. Model registry

Models come from a registry that does not depend on any one provider. Models
are configured, never hardcoded in application logic. The registry must
eventually support several local models, several cloud providers, model
profiles and capabilities, manual selection, automatic routing, a check that a
model is available, and a reliable answer to which model is active.

It rules out code that names a model or a provider as a constant, and any
guess about which model answered a request.

### B. Resource management

Running a local model must take account of the machine. Memory on the
graphics card and in system RAM is limited, so models must be loaded and
unloaded, context size must be budgeted, and concurrent requests must be
queued by priority. Unlimited concurrent inference must never be assumed.

It rules out starting a second model load without checking memory, and
running requests in parallel by default.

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

## What Phase 1 provides toward this

| Requirement from Phase 1 | Where it lives |
| --- | --- |
| A place for the independent backend | `backend/` |
| Automated tests for the backend | `backend/tests/` with pytest |
| Engineering and testing standards that encode the principles | `docs/development/` |
| Records of decisions | `ARCHITECTURAL_DECISIONS.md` |
| A workforce that verifies before it reports | `.opencode/agents/` |

## What is not decided yet

The versions and exact roles of FastAPI, Pydantic, SQLite access, the model
gateway, the vector store and the voice components, the internal module
structure of the backend, and how clients will be built are decisions for
later phases. Each must be recorded in `ARCHITECTURAL_DECISIONS.md` when it is
made.
