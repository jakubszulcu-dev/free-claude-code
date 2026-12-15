---
type: codebase-wiki
scope: project
repo: jakubszulcu-dev/free-claude-code
branch: main
createdAt: 2026-12-15T06:35:13.639Z
updatedAt: 2026-12-15T06:35:13.639Z
tags: [codebase, overview]
---

---
type: codebase-wiki
title: Free Claude Code Architecture Overview
description: Architecture, technology stack, runtime topology, project structure, entry points, and local development workflow for Free Claude Code.
---

# Free Claude Code Architecture Overview

## Overview

Free Claude Code (FCC) is a local proxy and integration layer that connects coding-agent harnesses to AI providers. It lets supported harnesses—including Claude Code, Codex, Pi, OpenCode, Cline, Hermes, DeepSeek Harness, Grok Build, Muse Code, Aider, Antigravity CLI, and VS Code Chat—use models exposed through Anthropic Messages, OpenAI Chat Completions, OpenAI Responses, or Gemini-compatible APIs. The project supports numerous free, paid, subscription, and local providers, with provider catalogs, model selection, routing, and fallback behavior managed locally.

FCC is also an interactive system rather than only an HTTP adapter. It provides a browser-based administration and coding-session interface, desktop support, Discord and Telegram integrations, voice-note handling, and launchers that configure each supported CLI harness to use FCC. Its runtime prioritizes native streaming, tool use, interleaved thinking, retries, rate limits, concurrency controls, model/provider fallback, and multi-key fallback so clients can continue working through transient provider failures.

The repository is primarily a Python backend with a server-rendered browser UI and native desktop shell. It is deployed as a single local application process, not as a distributed microservice system. Optional components such as Discord, Telegram, voice processing, provider SDK integrations, and local model servers are loaded as runtime capabilities but remain part of the same process or local environment.

## System Context

```mermaid
flowchart LR
    User[Developer]

    subgraph Clients[Client Harnesses and Integrations]
        Claude[Claude Code]
        Codex[Codex]
        OtherCLIs[Pi / OpenCode / Cline / Hermes / DSH / Grok / Muse / Aider / Antigravity]
        IDE[VS Code and JetBrains]
        Web[FCC Browser UI]
        Bots[Discord and Telegram]
    end

    subgraph FCC[Free Claude Code Local Process]
        API[FastAPI API and Compatibility Routes]
        Router[Provider and Model Router]
        Policy[Retries, Rate Limits, Concurrency, Fallback]
        Admin[Administration API and Web UI]
        Sessions[Code Session Management]
        Launchers[Harness Launcher Configuration]
    end

    subgraph Providers[AI Providers]
        Anthropic[Anthropic Messages]
        OpenAI[OpenAI Chat Completions]
        Responses[OpenAI Responses]
        Gemini[Gemini generateContent]
        Local[Local and Third-Party Providers]
    end

    User --> Clients
    Clients --> API
    Web --> Admin
    Bots --> API
    API --> Router
    Sessions --> Router
    Admin --> Policy
    Router --> Policy
    Policy --> Anthropic
    Policy --> OpenAI
    Policy --> Responses
    Policy --> Gemini
    Policy --> Local
```

The main architectural boundary is an API compatibility and translation layer. Clients can speak a harness-specific or provider-compatible protocol, while FCC normalizes requests, selects a provider/model, applies operational policies, and translates or forwards provider responses.

## Technology Stack

### Language and Packaging

- **Python 3.14.10** is the required runtime, pinned exactly in `pyproject.toml`.
- **Hatchling** with **hatch-vcs** builds the `free-claude-code` wheel and derives its version from Git tags.
- **uv** manages dependencies and environments.
  - `uv.lock` provides the locked dependency graph.
  - `pyproject.toml` requires `uv >= 0.13.7`.
- **Ruff** handles linting and formatting.
- **Pyrefly 1.5.0** is the static type checker.
- **pytest**, `pytest-asyncio`, `pytest-cov`, `pytest-xdist`, `pytest-playwright`, and `pytest-split` provide the test stack.

### Backend and API

- **FastAPI 0.141.1+** provides the HTTP API and ASGI application.
- **Uvicorn 0.54.0+** runs the ASGI server.
- **Pydantic 2.14.3+** provides runtime data validation and settings/schema models.
- **AnyIO 4.16.0+** supports asynchronous I/O and task coordination.
- **HTTPX**, **httpx2**, **aiohttp**, and **requests** are used for outbound HTTP and provider integration.
- **OpenAI 3.51.0+** supplies the official OpenAI client integration.
- **SQLAlchemy 2.1.8+** provides database access.
- **Loguru 0.8.0+** provides structured logging.
- **JSON Schema**, `jsonschema`, `json5`, and `ruamel.yaml` support structured configuration and validation.
- **tiktoken** and the packaged `cl100k_base` tokenizer data support token counting.
- **google-auth** supports Google-related authentication.
- **github-copilot-sdk** supports the GitHub Copilot integration.
- **grpcio** and `grpcio-tools** support gRPC-based integrations.
- **nvidia-riva-client** supports NVIDIA Riva-related functionality.
- **discord.py** and **python-telegram-bot** implement bot integrations.
- **tiktoken** and packaged tokenizer files support token accounting.

### Browser and Desktop UI

The repository includes a browser UI for administration and native Code sessions, but the supplied tree does not expose a JavaScript application root. This suggests the UI is served and packaged as part of the Python project rather than implemented as a separately built SPA. The screenshots and assets such as `assets/admin-page.png`, `assets/admin-messaging.png`, `assets/browser-code-session.png`, and `assets/codex-model-picker.png` demonstrate the browser-facing surfaces.

Desktop integration uses:

- **pystray** for system-tray behavior on Windows and macOS.
- **Pillow** for desktop image/UI resources.
- A `fcc-desktop` GUI entry point.
- Platform-specific macOS launcher resources built by `scripts/build_macos_launcher.py`.

The exact rendering technology of the browser interface cannot be established from the provided excerpts alone.

### Optional Media and Speech

The optional `voice_local` dependency group adds:

- **PyTorch**
- **Transformers**
- **Accelerate**
- **Librosa**

These support local speech recognition for Discord and Telegram voice notes. NVIDIA NIM speech support is provided through the NVIDIA integration dependency set.

### Databases and Persistence

**SQLAlchemy** is the repository’s ORM/database abstraction. The exact database engine and schema are not visible in the supplied excerpts. The project should therefore be described as SQLAlchemy-backed rather than definitively assigning a particular vendor such as SQLite or PostgreSQL.

Local persistence also includes packaged tokenizer data under:

- `src/free_claude_code/core/data/README.md`
- `src/free_claude_code/core/data/cl100k_base`

Other local configuration is handled through environment variables, `.env` files via `python-dotenv`, and structured configuration files parsed through `json5`, YAML, and TOML tooling.

## High-Level Architecture

### Deployment Model

FCC is a **single-process local application or monolith**, not a microservice deployment.

The FastAPI application owns the compatibility API, administration API, browser assets, session orchestration, provider routing, and integration endpoints. Background work may use asynchronous tasks, but the repository does not indicate separate deployable services or mandatory message brokers.

A typical local flow is:

1. The user starts `fcc-server` or `fcc-desktop`.
2. FCC starts Uvicorn and exposes its local HTTP API.
3. A harness launcher starts a supported coding client with environment variables or command-line configuration pointing at FCC.
4. The client sends Anthropic-, OpenAI-, Gemini-, or harness-compatible requests.
5. FCC validates and transforms the request, resolves provider/model routing, and applies retry, rate-limit, concurrency, and fallback policies.
6. FCC forwards the upstream request and relays streaming or non-streaming responses.
7. The same local server exposes browser administration and Code-session workflows.

```mermaid
sequenceDiagram
    participant C as Coding harness
    participant F as FCC FastAPI server
    participant R as Provider router
    participant P as Upstream provider

    C->>F: Native API request
    F->>F: Validate/authenticate/transform request
    F->>R: Resolve provider and model
    R->>R: Apply limits, retries, and fallback
    R->>P: Provider-native request
    P-->>R: Streaming or final response
    R-->>F: Normalized response
    F-->>C: Streaming or final response
```

### Frontend and Backend

The system combines:

- A **FastAPI backend** exposing provider compatibility routes, management routes, health and diagnostic endpoints, and browser resources.
- A **browser administration and Code-session UI** served by the same application.
- A **desktop launcher** that starts or manages the local server and exposes native desktop behavior.
- **CLI launcher wrappers** that prepare each external coding harness to use FCC.
- **Messaging adapters** for Discord and Telegram that convert remote interactions into backend commands and backend responses into messages.

The browser and backend share the local server, so there is no independently deployed frontend service or mandatory web API gateway.

### Compatibility and Translation Layer

FCC exposes compatibility with four principal upstream API styles:

- Anthropic Messages: `/v1/messages`
- OpenAI Chat Completions: `/v1/chat/completions`
- OpenAI Responses: `/v1/responses`
- Gemini `generateContent`

The project translates or adapts request and response formats while preserving capabilities such as:

- Streaming responses
- Tool definitions and tool calls
- Tool-result continuation
- Interleaved or adaptive thinking
- Conversation history
- Token counting
- Model overrides
- Provider-specific reasoning controls

The README also documents provider-specific features such as Gemini thought signatures, which require provider-aware handling rather than generic message translation.

### Reliability and Policy Layer

The architecture includes operational controls between routing and upstream providers:

- Automatic request retries
- Configurable rate limits
- Configurable concurrency limits
- Model and provider fallback
- Multiple API key fallback
- Provider health and catalog checks
- Token accounting using `tiktoken` and packaged `cl100k_base`

These are architectural cross-cutting concerns rather than isolated provider adapters.

### Integration Layer

FCC integrates with clients and platforms through several adapter categories:

1. **Harness launchers** for supported CLI tools.
2. **HTTP compatibility routes** for direct API access.
3. **VS Code and JetBrains protocol support** for IDE clients.
4. **Browser Code sessions** with model controls and repository exploration.
5. **Discord and Telegram bot handlers**, including optional voice-note transcription.
6. **Desktop application integration** using a system tray and platform launchers.

## Project Structure

### Root-Level Files

| Path | Purpose |
|---|---|
| `README.md` | Product overview, supported harnesses/providers, installation, usage, API, phone, and management documentation. |
| `pyproject.toml` | Python package metadata, dependencies, CLI/GUI entry points, Hatch build configuration, Ruff rules, and pytest defaults. |
| `uv.lock` | Locked uv dependency graph. |
| `CONTRIBUTING.md` | Contributor workflow and development guidance. |
| `MAINTAINERS.md` | Project maintenance information. |
| `LICENSE` | AGPL-3.0-only project license. |
| `.gitattributes` | Git path and line-ending behavior. |
| `.gitignore` | Repository ignore rules. |

### `src/`

The application source is stored under the `src` layout in:

- `src/free_claude_code/`

The package is included directly in the wheel through:

```toml
[tool.hatch.build.targets.wheel]
packages = ["src/free_claude_code"]
```

Based on the documented entry points and test organization, the source tree contains the following architectural areas:

- `cli/` — server, doctor, desktop, and harness launcher entry points.
- `core/` — shared domain services and data, including tokenizer data.
- Provider and model routing components.
- API/compatibility route implementations.
- Application/configuration services.
- Browser-facing static or template assets.
- Messaging and desktop integrations.
- Database models and persistence through SQLAlchemy.

The supplied excerpts do not include the complete `src/free_claude_code` tree, so exact subdirectory names beyond those referenced by entry points should not be inferred without additional repository data.

### `tests/`

`tests/` is the main unit, contract, and integration test suite. The visible test taxonomy includes:

- `tests/api/` — API behavior and compatibility coverage.
- `tests/application/` — application-service behavior.
- `tests/cli/` — CLI and launcher tests.
- `tests/config/` — configuration precedence and parsing.
- `tests/contracts/` — externally observable or cross-component contracts.
- `tests/core/` — core-domain behavior.
- `tests/harnesses/` — harness integration behavior.
- `tests/messaging/` — Discord and Telegram behavior.
- `tests/mock_calls.py` — provider/upstream-call mocking.
- `tests/assertions.py` — shared assertions.
- `tests/code_sessions_support.py` — Code-session test support.
- `tests/fixture_parameters.py` and `tests/fixture_types.py` — typed fixture infrastructure.
- `tests/conftest.py` — shared pytest fixtures.

The suite runs with `pythonpath = ["src", "."]`, so both the installed-style source directory and repository-root test helpers are importable.

### `e2e/`

`e2e/` contains repository-level end-to-end tests that run against the assembled application. Visible modules include:

- `e2e/conftest.py` — shared fixtures and lifecycle setup.
- `e2e/artifacts.py` — artifact collection.
- `e2e/code_support.py` — Code-session helpers.
- `e2e/form_support.py` — browser/form helpers.
- `e2e/layout.py` — UI layout assertions.
- `e2e/provider_support.py` — provider test support.
- `e2e/server_shutdown.py` — shutdown and process-lifecycle checks.
- `e2e/test_admin_apply.py`
- `e2e/test_admin_assets.py`
- `e2e/test_admin_integrations.py`
- `e2e/test_admin_models.py`
- `e2e/test_admin_providers.py`
- `e2e/test_admin_status_independence.py`
- `e2e/test_admin_vscode_chat.py`

Regular CI collects `tests/` and `e2e/`, while `smoke/` is intentionally local-only.

### `smoke/`

`smoke/` is an opt-in, potentially destructive live test suite. It can launch subprocesses, contact real providers, contact local model servers, and optionally send or delete bot messages.

Its main areas are:

- `smoke/installers/` — installer, uninstaller, and harness lifecycle checks using isolated files and simulated downloads.
- `smoke/prereq/` — liveness checks for the server, routes, authentication, CLI scripts, provider pings, local `/models`, and bot permissions.
- `smoke/product/` — end-to-end product scenarios.
- `smoke/desktop/` — desktop-specific checks.
- `smoke/assets/` — smoke-test assets.
- `smoke/lib/` — shared smoke-test helpers.
- `smoke/features.py` — source-of-truth feature map.
- `smoke/capabilities.py` — capability discovery and feature support.
- `smoke/conftest.py` — smoke fixtures and live-test gating.

Live tests are guarded by `FCC_LIVE_SMOKE=1`. Provider tests can be selected with `FCC_SMOKE_TARGETS` and `FCC_SMOKE_PROVIDER_MATRIX`.

### `scripts/`

`scripts/` contains operational and release tooling rather than runtime application code.

Visible scripts include:

- `scripts/ci.sh` and `scripts/ci.ps1` — cross-platform CI entry scripts.
- `scripts/ci_shards.py` — test sharding.
- `scripts/ci_timings.py` — CI timing collection and analysis.
- `scripts/check_version_policy.py` — validates version/release policy.
- `scripts/publish_release.py` — release publication automation.
- `scripts/build_macos_launcher.py` — packages the macOS desktop launcher.
- `scripts/install.sh`, `scripts/install.ps1` — installation entry scripts.
- `scripts/uninstall.sh`, `scripts/uninstall.ps1` — uninstall entry scripts.
- `scripts/install-muse.ps1` — Muse-specific installation helper.
- `scripts/uninstall-muse.ps1` — Muse-specific uninstall helper.
- `scripts/update/` — update tooling, including `fcc-update` and `fcc-update.cmd`.
- `scripts/macos/` — macOS-specific packaging/support files.

### `assets/`

`assets/` stores documentation and product imagery:

- `free-claude-code-wordmark-dark.svg`
- `free-claude-code-wordmark-light.svg`
- `package-manager-uv.svg`
- `how-it-works.mmd`
- `how-it-works.svg`
- Admin, messaging, browser Code-session, and model-picker screenshots.

`assets/how-it-works.mmd` is a Mermaid source that can be edited and rendered to maintain the architecture/process diagram used in documentation.

### `.github/`

The GitHub metadata and automation area contains:

- `.github/workflows/` — CI and release workflows.
- `.github/actions/` — reusable GitHub Actions.
- `.github/dependabot.yml` — dependency update configuration.
- `.github/ISSUE_TEMPLATE/` — structured issue forms.

## Key Entry Points

### Installed Commands

The following command-line entry points are defined in `pyproject.toml`:

| Command | Callable | Purpose |
|---|---|---|
| `fcc-server` | `free_claude_code.cli.entrypoints:serve` | Starts the local FCC server. |
| `fcc-doctor` | `free_claude_code.cli.entrypoints:doctor` | Runs diagnostics and checks installation/provider readiness. |
| `fcc-claude` | `free_claude_code.cli.launchers.claude:launch` | Launches Claude Code through FCC. |
| `fcc-codex` | `free_claude_code.cli.launchers.codex:launch` | Launches Codex through FCC. |
| `fcc-pi` | `free_claude_code.cli.launchers.pi:launch` | Launches Pi through FCC. |
| `fcc-opencode` | `free_claude_code.cli.launchers.opencode:launch` | Launches OpenCode through FCC. |
| `fcc-cline` | `free_claude_code.cli.launchers.cline:launch` | Launches Cline through FCC. |
| `fcc-hermes` | `free_claude_code.cli.launchers.hermes:launch` | Launches Hermes through FCC. |
| `fcc-dsh` | `free_claude_code.cli.launchers.dsh:launch` | Launches DeepSeek Harness through FCC. |
| `fcc-grok` | `free_claude_code.cli.launchers.grok:launch` | Launches Grok Build through FCC. |
| `fcc-muse` | `free_claude_code.cli.launchers.muse:launch` | Launches Muse Code through FCC. |
| `fcc-agy` | `free_claude_code.cli.launchers.agy:launch` | Launches Antigravity CLI through FCC. |
| `fcc-aider` | `free_claude_code.cli.launchers.aider:launch` |