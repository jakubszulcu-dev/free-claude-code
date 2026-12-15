---
type: codebase-wiki
scope: project
repo: jakubszulcu-dev/free-claude-code
branch: main
createdAt: 2026-12-15T06:36:57.226Z
updatedAt: 2026-12-15T06:36:57.226Z
tags: [codebase, diagrams]
---

---
type: codebase-wiki
title: Free Claude Code Architecture Diagrams
description: High-level architecture, data flow, and request lifecycle diagrams for the free-claude-code repository.
---

# Free Claude Code Architecture Diagrams

## System Overview

Free Claude Code (FCC) is a local proxy that connects coding-agent harnesses to AI providers. The package is exposed through CLI entry points such as `fcc-server`, `fcc-claude`, `fcc-codex`, and `fcc-desktop`, while the web/API layer is built on FastAPI and Uvicorn.

The system supports:

- 12 coding-agent harnesses, including Claude Code, Codex, Pi, OpenCode, Cline, Hermes, DeepSeek Harness, Grok Build, Muse Code, Aider, Antigravity CLI, and VS Code Chat.
- Four API styles:
  - Anthropic Messages: `/v1/messages`
  - OpenAI Chat Completions: `/v1/chat/completions`
  - OpenAI Responses: `/v1/responses`
  - Gemini: `generateContent`
- Provider routing, model selection, streaming, tool calls, retries, rate limits, concurrency controls, and model/provider/API-key fallback.

The diagrams below are intentionally limited to the repository-level boundaries visible from the provided tree, package metadata, and documentation. Exact internal module names are not available for every layer, so those nodes describe established responsibilities rather than asserting unverified function names.

## 1. High-Level Architecture

```mermaid
flowchart LR
    User[Developer]

    subgraph Clients[User-Facing Clients]
        Harness[CLI and IDE Harnesses]
        Browser[Browser Code Sessions]
        Messenger[Discord and Telegram]
        Admin[Admin UI]
    end

    subgraph FCC[Free Claude Code Local Proxy]
        Entry[CLI Entry Points]
        FastAPI[FastAPI and Uvicorn Server]
        API[API Compatibility Layer]
        Router[Model and Provider Router]
        Reliability[Retries and Fallback Engine]
        Session[Session and State Management]
        Config[Configuration and Provider Catalog]
    end

    subgraph Providers[AI Provider Backends]
        Anthropic[Anthropic Messages]
        OpenAI[OpenAI Chat and Responses]
        Gemini[Gemini generateContent]
        Compatible[OpenAI-compatible and Other Providers]
    end

    User --> Harness
    User --> Browser
    User --> Messenger
    User --> Admin

    Harness --> Entry
    Entry --> FastAPI
    Browser --> FastAPI
    Messenger --> FastAPI
    Admin --> FastAPI

    FastAPI --> API
    API --> Router
    Router --> Reliability
    Reliability --> Session
    Router --> Config

    Reliability --> Anthropic
    Reliability --> OpenAI
    Reliability --> Gemini
    Reliability --> Compatible

    Session -.-> Config
```

### Architectural Responsibilities

- **Client harnesses** send native agent payloads to FCC. Launchers are registered in `pyproject.toml`, including `free_claude_code.cli.launchers.claude:launch` and `free_claude_code.cli.launchers.codex:launch`.
- **FastAPI and Uvicorn** provide the local HTTP server. `fcc-server` maps to `free_claude_code.cli.entrypoints:serve`.
- **API compatibility layer** accepts provider-facing request shapes and maps them to FCC's internal routing flow.
- **Router** selects a provider and model based on configuration, requested model aliases, and provider capabilities.
- **Reliability engine** applies the behaviors documented in `README.md`: automatic retries, configurable rate limits, configurable concurrency, model/provider fallback, and multi-API-key fallback.
- **Configuration and provider catalog** supply provider metadata, credentials, model identifiers, and routing choices.
- **Provider backends** expose both proprietary APIs and OpenAI-compatible endpoints.

## 2. Data Flow

```mermaid
flowchart TD
    Action[User Action]
    Client[Harness, Browser, or Bot Client]
    Payload[Native Request Payload]
    Normalize[API and Payload Normalization]
    Auth[Authentication and Configuration]
    Select[Select Model and Provider]
    Transform[Provider-Specific Request]
    Send[Upstream Provider Request]
    Stream[Streaming or Non-streaming Response]
    Translate[Translate Provider Events]
    Result[Native Client Response]
    State[Session, Usage, and Runtime State]

    Action --> Client
    Client --> Payload
    Payload --> Normalize
    Normalize --> Auth
    Auth --> Select
    Select --> Transform
    Transform --> Send
    Send --> Stream
    Stream --> Translate
    Translate --> Result
    Translate --> State
    Result --> Client
    State --> Select
```

### Request and Response Data Flow

1. A user submits an action through a supported harness, browser Code session, or messenger.
2. The client sends its native protocol payload to the local FCC server.
3. FCC normalizes the request while retaining features required by the selected target, including streaming, tool use, and interleaved thinking.
4. Authentication and configuration are resolved before upstream routing.
5. The router resolves the requested model to a concrete provider model.
6. The provider-specific adapter transforms the normalized request into an Anthropic Messages, OpenAI Chat Completions, OpenAI Responses, or Gemini request.
7. FCC sends the request using an HTTP/provider SDK client.
8. Streaming events or a complete response are translated back into the native client protocol.
9. Session, usage, and runtime state are updated, enabling continuation and any subsequent fallback decision.

Configuration precedence is covered by the smoke-test target `config`; canonical bearer authentication and legacy/conflicting-header behavior are covered by the `auth` target.

## 3. Request Lifecycle

The sequence below represents a typical coding-agent request that uses streaming, a tool call, and a model response.

```mermaid
sequenceDiagram
    actor User
    participant Harness as Coding Harness
    participant Server as FCC FastAPI Server
    participant Router as Model and Provider Router
    participant Reliability as Retry and Fallback Engine
    participant Provider as AI Provider
    participant Session as Session State

    User->>Harness: Submit prompt and select model
    Harness->>Server: Native request with auth and streaming flag
    Server->>Server: Validate, normalize, and authenticate payload
    Server->>Router: Resolve requested model and provider

    alt Eligible provider and model
        Router->>Reliability: Prepared provider request
        Reliability->>Provider: Stream provider request
        Provider-->>Reliability: Text, thinking, and tool-call events
        Reliability-->>Server: Normalized response events
    else Provider failure
        Reliability->>Provider: Retry or switch provider/API key
        Provider-->>Reliability: Successful response events
        Reliability-->>Server: Normalized response events
    end

    Server->>Session: Persist turn, usage, and provider metadata
    Server-->>Harness: Native streaming response
    Harness->>User: Render answer and available tool call

    opt Harness executes tool
        Harness->>Server: Tool result or continuation request
        Server->>Session: Load conversation context
        Server->>Router: Resolve next provider request
        Router->>Reliability: Continue with selected provider
        Reliability->>Provider: Send continuation
        Provider-->>Server: Final native-compatible events
        Server-->>Harness: Continued response
        Harness->>User: Render final result
    end
```

### Lifecycle Details

1. **Submission:** The harness submits a prompt and model selection.
2. **Ingress:** The local server receives the native request, including authentication and streaming state.
3. **Validation and normalization:** The payload is checked and converted into the proxy's internal request representation.
4. **Routing:** The requested model is resolved against the configured provider catalog and available credentials.
5. **Upstream execution:** The provider adapter sends the request. Native streaming, tool use, and interleaved thinking are preserved where the source and target protocols support them.
6. **Failure handling:** Transient failures enter the retry/fallback path. Depending on policy, FCC can retry, switch API keys, select another provider, or fall back to another model.
7. **Translation:** Provider events are converted back to the harness-native protocol.
8. **State update:** The turn, usage, and provider metadata are recorded for later continuation.
9. **Tool continuation:** If the harness executes a tool, it sends the tool result back to FCC. Session state restores the conversation context, and the provider request continues.

## Verification and Test Boundaries

The architecture is exercised at several levels:

- `tests/` contains the regular unit, contract, API, application, configuration, CLI, and messaging tests.
- `e2e/` contains browser and server-level scenarios, including admin/provider/model behavior and VS Code Chat integration.
- `smoke/` contains local-only product, prerequisite, and installer checks.
- `smoke/features.py` is the source-of-truth feature map.
- `smoke/README.md` defines smoke targets including `api`, `auth`, `cli`, `clients`, and `config`.
- `src/free_claude_code/core/data/README.md` documents the locally packaged `cl100k_base` tokenizer data used by FCC.

The `smoke/` suite is opt-in for live execution and may call real providers, local model servers, or bot APIs, while regular CI collects `tests/` and `e2e/` according to `smoke/README.md`.