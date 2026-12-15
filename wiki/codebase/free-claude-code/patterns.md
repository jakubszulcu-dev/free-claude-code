---
type: codebase-wiki
scope: project
repo: jakubszulcu-dev/free-claude-code
branch: main
createdAt: 2026-12-15T06:36:29.658Z
updatedAt: 2026-12-15T06:36:29.658Z
tags: [codebase, patterns]
---

# Coding Patterns and Conventions

## Overview

`free-claude-code` is a Python 3.14 project organized as a local proxy that routes coding-agent harnesses to multiple AI providers through Anthropic Messages, OpenAI Chat Completions, OpenAI Responses, and Gemini APIs.

The repository combines:

- A FastAPI/ASGI server exposed by the `fcc-server` CLI.
- Provider and model adapters.
- Harness launchers and compatibility integrations.
- Configuration and persistence layers.
- Discord and Telegram integrations.
- A browser/admin interface.
- Unit, contract, API, CLI, end-to-end, and local-only smoke test suites.

The implementation uses:

- `src/` package layout with `free_claude_code` as the import root.
- `pytest` for automated tests.
- `pytest-asyncio` and `pytest-xdist` for asynchronous and parallel execution.
- `Pydantic` for data validation and settings.
- `Loguru` for logging.
- `httpx`, `httpx2`, `aiohttp`, and `requests` for outbound HTTP.
- `SQLAlchemy` for persistence.
- `ruff` for formatting and linting.
- `pyrefly` for static type checking.
- `uv` for dependency and environment management.

The visible repository tree shows the top-level structure but does not expose all implementation files under `src/free_claude_code`. Consequently, exact class and function names for internal provider adapters, persistence models, authentication middleware, and browser state management cannot be verified from the supplied contents.

---

## 1. Project Layout and File Organization

### Top-level directories

```text
.github/       GitHub workflows, actions, issue templates, and Dependabot
assets/        README and documentation images/vector assets
e2e/           Repository-level end-to-end browser and application tests
scripts/       Build, release, installation, update, and CI helper scripts
smoke/         Opt-in local smoke tests that may call real systems
src/           Installable application package
tests/         Primary automated test suite
```

The source package is declared in `pyproject.toml`:

```toml
[tool.hatch.build.targets.wheel]
packages = ["src/free_claude_code"]
```

This is a `src`-layout package. Imports should use the installed package name:

```python
from free_claude_code... import ...
```

rather than importing from the repository root.

### Source package responsibilities

The visible source root is:

```text
src/free_claude_code/
```

The repository also contains package-local architectural documentation at:

```text
src/free_claude_code/core/data/README.md
```

That directory holds packaged tokenizer data copied from `tiktoken` 0.14.0. The documented convention is to load the packaged `cl100k_base` encoding locally even when the external `tiktoken` cache is empty.

### Test organization

```text
tests/
├── api/
├── application/
├── cli/
├── config/
├── contracts/
├── core/
├── harnesses/
├── messaging/
├── ...
```

The visible test filenames follow a `test_<subject>.py` convention. Test directories are organized around architectural boundaries rather than only around technical test types.

```text
e2e/
├── test_admin_apply.py
├── test_admin_assets.py
├── test_admin_integrations.py
├── test_admin_models.py
├── test_admin_providers.py
├── test_admin_status_independence.py
├── test_admin_vscode_chat.py
├── ...
```

E2E files follow the same `test_<feature>.py` naming convention.

The local-only smoke suite is separate:

```text
smoke/
├── installers/
├── prereq/
├── product/
├── desktop/
├── lib/
├── capabilities.py
├── features.py
└── conftest.py
```

`smoke/README.md` explicitly distinguishes this suite from CI:

> `smoke/` is local-only. It can launch subprocesses, call real providers, touch local model servers, and optionally send/delete bot messages.

Regular CI collects only `tests/` and `e2e/`.

### File naming conventions

Observed conventions are:

- Python modules and packages use lowercase `snake_case`.
- Test modules use `test_<subject>.py`.
- Support modules use descriptive nouns such as:
  - `e2e/provider_support.py`
  - `e2e/form_support.py`
  - `e2e/code_support.py`
  - `e2e/server_shutdown.py`
  - `e2e/layout.py`
  - `e2e/artifacts.py`
- Cross-cutting test support lives directly under `tests/`, including:
  - `tests/assertions.py`
  - `tests/code_sessions_support.py`
  - `tests/fixture_parameters.py`
  - `tests/fixture_types.py`
  - `tests/mock_calls.py`
- Smoke support is grouped by purpose:
  - `smoke/capabilities.py`
  - `smoke/features.py`
  - `smoke/lib/`
- CLI launchers use domain-specific module names such as:
  - `free_claude_code.cli.launchers.claude`
  - `free_claude_code.cli.launchers.codex`
  - `free_claude_code.cli.launchers.pi`
  - `free_claude_code.cli.launchers.opencode`
  - `free_claude_code.cli.launchers.cline`
  - `free_claude_code.cli.launchers.hermes`
  - `free_claude_code.cli.launchers.dsh`
  - `free_claude_code.cli.launchers.grok`
  - `free_claude_code.cli.launchers.muse`
  - `free_claude_code.cli.launchers.agy`
  - `free_claude_code.cli.launchers.aider`

### Import ordering

Ruff enforces isort behavior with `free_claude_code` and `smoke` declared as first-party packages:

```toml
[tool.ruff.lint.isort]
known-first-party = ["free_claude_code", "smoke"]
```

The normal import order is therefore:

1. Standard library.
2. Third-party dependencies.
3. First-party `free_claude_code` imports.
4. Local/test imports as appropriate.

---

## 2. Formatting, Linting, and Typing

### Formatting

Ruff is the formatter:

```toml
[tool.ruff]
target-version = "py314"
line-length = 88

[tool.ruff.format]
quote-style = "double"
indent-style = "space"
line-ending = "auto"
skip-magic-trailing-comma = false
```

Conventions:

- Use double quotes.
- Use four-space indentation.
- Keep lines within 88 characters where practical; `E501` is delegated to the formatter.
- Preserve magic trailing commas rather than allowing them to be removed.

### Linting

Enabled Ruff rule families:

```toml
select = [
    "E", "W", "F", "I", "UP", "B", "C4", "SIM", "PERF", "RUF",
]
```

This indicates a preference for:

- Modern Python 3.14 syntax through `UP`.
- Idiomatic comprehensions through `C4`.
- Simplified control flow through `SIM`.
- Avoiding common bug patterns through `B`.
- Avoiding identified performance anti-patterns through `PERF`.
- Consistent imports through `I`.
- Explicitly addressing Ruff-specific issues through `RUF`.

Two intentional exceptions are declared:

```toml
ignore = [
    "E501",
    "B008",
    "RUF006",
]
```

Their meanings are important:

- `B008`: FastAPI `Depends(...)` in function argument defaults is accepted.
- `RUF006`: fire-and-forget tasks may intentionally not be awaited.

Therefore, a FastAPI dependency pattern such as the following is repository-consistent:

```python
from fastapi import Depends

def endpoint(service = Depends(get_service)):
    ...
```

### Typing

`pyrefly==1.5.0` is the configured static type checker. The project uses modern Python typing and Pydantic models. New code should use precise annotations rather than relying on untyped dictionaries where a structured model is appropriate.

Because the repository targets Python 3.14.10, code should use modern syntax supported by that target and avoid compatibility shims for older Python versions.

---

## 3. CLI and Application Entry-Point Patterns

Console scripts are declared in `pyproject.toml` and point into the CLI package:

```toml
[project.scripts]
fcc-server = "free_claude_code.cli.entrypoints:serve"
fcc-doctor = "free_claude_code.cli.entrypoints:doctor"
fcc-claude = "free_claude_code.cli.launchers.claude:launch"
fcc-codex = "free_claude_code.cli.launchers.codex:launch"
...
```

The GUI entry point is separate:

```toml
[project.gui-scripts]
fcc-desktop = "free_claude_code.cli.desktop_entrypoint:launch"
```

### Established conventions

- Thin entry-point functions live in dedicated modules.
- Launcher behavior is isolated per harness instead of being implemented in a single dispatcher.
- `fcc-server` and `fcc-doctor` share `cli.entrypoints`, while each harness has its own `cli.launchers.<harness>` module.
- Each launcher exposes a function named `launch`, matching its console-script target.
- The desktop application has a separate `desktop_entrypoint` module because GUI and console lifecycle requirements differ.

This pattern keeps process startup, environment preparation, and command construction out of the core proxy implementation.

---

## 4. API Patterns

### API technology

The server is based on FastAPI and Uvicorn:

```toml
dependencies = [
    "fastapi[standard]>=0.141.1",
    "uvicorn>=0.54.0",
]
```

The project exposes and translates several upstream API families:

| Upstream API | Endpoint |
|---|---|
| Anthropic Messages | `/v1/messages` |
| OpenAI Chat Completions | `/v1/chat/completions` |
| OpenAI Responses | `/v1/responses` |
| Gemini | `generateContent` |

The README also identifies the product as supporting native streaming, tool use, and interleaved thinking.

### Architectural API pattern

The system is a translation proxy rather than a single native API implementation:

```mermaid
flowchart LR
    H[Claude Code, Codex, Pi, OpenCode, Cline, IDEs, bots] --> F[FastAPI facade]
    F --> A[Anthropic-compatible route]
    F --> O1[OpenAI Chat Completions route]
    F --> O2[OpenAI Responses route]
    F --> G[Gemini route]
    A --> C[Request conversion and normalization]
    O1 --> C
    O2 --> C
    G --> C
    C --> P[Provider adapter]
    P --> R[Retries, rate limits, concurrency, fallback]
    R --> U[Provider upstream]
```

The same conceptual request can therefore pass through several representations:

1. Client-native request.
2. Canonical internal request.
3. Provider-native request.
4. Provider-native streaming response.
5. Canonical stream events.
6. Client-native response.

This pattern explains why the repository separates API, application, core, provider, contract, and harness concerns.

### FastAPI dependency-injection convention

The deliberate `B008` exception confirms that FastAPI dependencies are routinely used in endpoint signatures. Repository code should therefore prefer:

- A dependency function for shared request dependencies.
- A provider/service dependency for application services.
- Pydantic request and response models rather than ad hoc JSON dictionaries.
- Route handlers focused on validation, orchestration, and response conversion.

### Streaming

Streaming is a first-class behavior rather than an afterthought. Implementations should preserve:

- Server-sent or upstream-compatible streaming semantics.
- Incremental model output.
- Tool calls and tool results.
- Interleaved reasoning/thinking where supported.
- Provider disconnects and fallback behavior.

The smoke documentation identifies `provider_disconnect` as a provider product scenario, so disconnect handling is treated as a product-level concern rather than merely a transport exception.

### Admin and browser API

The E2E suite includes focused admin scenarios:

- `e2e/test_admin_apply.py`
- `e2e/test_admin_assets.py`
- `e2e/test_admin_integrations.py`
- `e2e/test_admin_models.py`
- `e2e/test_admin_providers.py`
- `e2e/test_admin_status_independence.py`
- `e2e/test_admin_vscode_chat.py`

This indicates a dedicated management surface rather than mixing administrative behavior into provider-serving routes.

---

## 5. Authentication and Authorization Patterns

### Authentication model

The smoke suite explicitly exercises:

- Canonical bearer authentication.
- Conflicting legacy headers.
- Invalid authentication.
- Missing authentication.

The canonical form is HTTP bearer authentication:

```http
Authorization: Bearer <token>
```

Legacy authentication headers are accepted or interpreted only as compatibility paths, and conflict behavior is tested explicitly.

### Authorization boundary

Authentication is distinct from authorization in this repository:

- **Authentication** verifies who is calling the server, normally through a bearer token.
- **Authorization** controls whether that caller may use a provider, model, integration, administrative operation, or local-only endpoint.

The admin E2E files and `smoke/prereq/` description show that server routes, auth, provider pings, local `/models`, and bot permissions are checked independently. This separation is deliberate.

### Provider-specific credentials

The dependency list includes multiple provider authentication technologies:

- `google-auth[requests]`
- `github-copilot-sdk`
- OpenAI-compatible SDKs
- Bot libraries for Discord and Telegram

Provider credentials are therefore expected to be treated as provider-specific configuration rather than collapsed into one global API key.

### Configuration-driven secrets

The `fcc-doctor` command and smoke authentication target imply that the server can be checked without exposing secret values. Configuration and diagnostics should:

- Validate required credentials.
- Report whether a credential is present.
- Avoid printing the secret itself.
- Distinguish missing configuration from invalid or unauthorized credentials.

### Repository conventions to preserve

When extending authentication:

1. Keep canonical bearer-token parsing in one reusable helper or dependency.
2. Normalize legacy header handling in that same layer.
3. Reject conflicting canonical and legacy credentials consistently.
4. Apply authorization after authentication.
5. Keep provider credential resolution separate from local server authentication.
6. Use isolated tokens in tests rather than relying on developer credentials.

The exact names of authentication helper functions are not visible in the supplied repository excerpts, so they should not be invented.

---

## 6. Error Handling Patterns

### Exception classification

The visible dependency set supports a layered error model:

- Pydantic validation errors for invalid external payloads.
- FastAPI/Starlette HTTP errors for HTTP boundary failures.
- HTTP client exceptions for upstream connectivity and status failures.
- Provider-specific exceptions for quota, authentication, unavailable-model, and request-rejection conditions.
- Domain exceptions for provider fallback and route conversion failures.

### Reliability behavior

The README explicitly lists:

- Automatic retries.
- Configurable rate limits.
- Configurable concurrency control.
- Automatic model/provider fallback.
- Automatic multi-API-key fallback.

This indicates that upstream errors are not simply converted into a single generic 500 response. The error-handling flow should preserve enough context to determine whether a request can be:

1. Retried.
2. Rate-limited locally.
3. Switched to another API key.
4. Switched to another model.
5. Switched to another provider.
6. Returned to the client.

A suitable conceptual flow is:

```mermaid
flowchart TD
    R[Provider request] --> E{Request succeeded?}
    E -- Yes --> S[Stream or normalize response]
    E -- No --> C{Classify error}
    C -- Transient --> T[Retry with backoff]
    C -- Credential-specific --> K[Try next API key]
    C -- Model-specific --> M[Try fallback model]
    C -- Provider-specific --> P[Try fallback provider]
    C -- Permanent --> X[Map to client error]
    T --> R
    K --> R
    M --> P
    P --> R
```

### Smoke failure taxonomy

The smoke suite has an explicit feature map:

```text
feature -> subfeature -> scenario -> env -> expected behavior -> failure class
```

Its documented failure classes include `missing_env` for required live configuration that is absent. This indicates that test failures should be categorized deliberately rather than collapsed into generic assertion errors.

### Logging

The project uses Loguru:

```toml
"loguru>=0.8.0"
```

Logging should be used for:

- Retry attempts.
- Provider/model fallback decisions.
- Rate-limit waits.
- Configuration diagnostics.
- Stream lifecycle events.
- Upstream disconnects.

Credentials, bearer tokens, and sensitive request content should not be logged.

### Fire-and-forget tasks

Ruff explicitly ignores `RUF006` because some tasks are intentionally not awaited. That is an exception, not a default. New background work should have an explicit owner and lifecycle, such as:

- A tracked task set.
- Explicit shutdown.
- Exception reporting.
- Cancellation during server shutdown.

The presence of `e2e/server_shutdown.py` confirms that clean shutdown is a tested behavior.

---

## 7. Retry, Rate-Limit, and Fallback Patterns

These are central application patterns rather than isolated provider details.

### Retry semantics

Retries should distinguish:

- Connection failures.
- Timeouts.
- HTTP 429 responses.
- HTTP 5xx responses.
- Invalid or unsupported requests.
- Authentication failures.

Only transient categories should be retried automatically.

### Rate limiting

Rate limiting is configurable and implemented before or around provider calls. It should preserve:

- Retry-after information when available.
- Configured limits per provider, credential, or model.
- Clear distinction between local throttling and upstream throttling.

### Concurrency control

Concurrency is configurable. Provider calls should run through a shared concurrency-limiting mechanism rather than each adapter creating uncontrolled background work.

### Fallback ordering

The README identifies model/provider fallback and multi-key fallback as distinct capabilities. A robust ordering is:

1. Retry the current request.
2. Try the next key for the same provider/model.
3. Try the configured model fallback.
4. Try the configured provider fallback.

The exact configuration keys and fallback implementation functions are not visible in the supplied excerpts.

---

## 8. Provider Integration Patterns

The provider catalog is central to the application and is exercised by tests such as:

- `e2e/test_admin_providers.py`
- `e2e/test_admin_models.py`
- `e2e/test_admin_integrations.py`

The README states that 61 providers are supported and that provider availability and limits are externally controlled.

### Common adapter contract

Although exact class names are not visible, provider integrations should implement a common conceptual contract:

```text
validate credentials
resolve model
convert canonical request to provider request
send request
normalize provider response
translate provider stream events
classify provider errors
release resources
```

Provider-specific behavior belongs in provider adapters. Cross-provider decisions—such as fallback, concurrency, shared retries, and routing—belong in the application/core layer.

### OpenAI-compatible providers

The project uses both `httpx` and the official `openai` package. OpenAI-compatible providers should be handled through a reusable compatibility layer rather than duplicated per provider. Provider catalogs should differ in endpoint, headers, credential shape, model IDs, and availability rules—not in transport mechanics.

### Gemini

Gemini support includes:

- `google-genai` in development dependencies.
- `google-auth[requests]` in runtime dependencies