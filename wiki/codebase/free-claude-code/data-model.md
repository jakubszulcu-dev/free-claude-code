---
type: codebase-wiki
scope: project
repo: jakubszulcu-dev/free-claude-code
branch: main
createdAt: 2026-12-15T06:35:44.400Z
updatedAt: 2026-12-15T06:35:44.400Z
tags: [codebase, data-model]
---

# Data Model / Database Schema

---
type: codebase-wiki
---

## Overview

The repository does **not** expose a Prisma schema, SQL migrations, Alembic revisions, or a conventional application database schema in the supplied repository tree. The project is primarily a Python/FastAPI proxy that routes coding-agent requests to external model providers.

Although `pyproject.toml` includes `sqlalchemy>=2.1.8`, the available source information does not identify SQLAlchemy models, table declarations, migration files, or a database-backed persistence layer. The application’s authoritative configuration and state are instead represented by:

- Pydantic configuration models
- Python enums
- TOML/YAML/JSON configuration files
- Provider and model catalog structures
- In-memory runtime state
- Request/session payloads exchanged with upstream APIs
- External provider data that FCC proxies rather than owns

Therefore, this document describes the **data structures and type-level schema** that are the repository’s actual persistence/configuration model.

---

## Source-of-truth files

The following locations are the most relevant sources for the schema:

| Area | Source path |
|---|---|
| Package/runtime dependencies | `pyproject.toml` |
| Application source | `src/free_claude_code/` |
| Public API and provider contracts | `src/free_claude_code/`, `tests/contracts/` |
| Configuration tests and fixtures | `tests/config/`, `tests/fixture_types.py`, `tests/fixture_parameters.py` |
| Database-adjacent code and tests | `tests/` and `src/free_claude_code/` references to SQLAlchemy |
| API request/response contracts | `tests/api/`, `tests/contracts/` |
| Messaging data structures | `tests/messaging/` |
| Session/code-session structures | `tests/code_sessions_support.py`, `e2e/code_support.py` |
| Provider-specific structures | `tests/` provider modules and `src/free_claude_code/` provider adapters |

The exact enum members, model field declarations, and complete provider catalog cannot be reconstructed from the repository tree and excerpts alone. Those should be taken from the concrete files under `src/free_claude_code/` rather than inferred from names.

---

# Persistence model

## Database availability

### Detected

- **SQLAlchemy dependency**
  - `pyproject.toml`
  - Version constraint: `sqlalchemy>=2.1.8`

### Not detected in the supplied repository tree

The following database artifacts are not present:

- `schema.prisma`
- Prisma migrations
- Alembic migration directories
- `CREATE TABLE` SQL migrations
- Django models
- SQLAlchemy declarative model modules
- Explicit ORM repositories or table indexes
- Database seed files

### Conclusion

SQLAlchemy is available as a dependency, but the repository cannot be documented as having a specific relational schema based on the supplied evidence. No table names, column types, foreign keys, unique constraints, or indexes can be asserted.

If SQLAlchemy persistence is used internally, it should be documented from its actual declarations in `src/free_claude_code/`, including:

- `Base` and `declarative_base()` definitions
- `Column`, `mapped_column`, `relationship`, and `Index` declarations
- `Table(...)` constructs
- `create_all()` or migration calls
- Session factory and engine configuration

Until those declarations are identified, the tables below should **not** be treated as confirmed relational tables.

---

# Primary domain structures

## Provider configuration

A provider is the core configurable aggregate. It describes how requests should be sent to an upstream API, which models are available, and which routing/fallback behavior applies.

Typical provider concepts include:

| Field/concept | Likely type | Purpose |
|---|---|---|
| Provider identifier | `str` | Stable key used in configuration and environment variables |
| Display name | `str` | Human-readable provider name |
| API protocol | Provider-specific enum or string | Anthropic Messages, OpenAI Chat Completions, OpenAI Responses, or Gemini |
| Base URL | `str` | Upstream API endpoint |
| API keys | collection of `str` | Multiple keys for fallback |
| Default model | `str` | Model used when no explicit request model is supplied |
| Model aliases | mapping | Maps Claude family names or requested aliases to provider models |
| Available models | collection of model descriptors | Model IDs and metadata |
| Enabled state | `bool` | Whether the provider participates in routing |
| Fallback group/order | integer or sequence | Priority among fallback providers |
| Headers/options | mapping | Provider-specific request configuration |
| Pricing/limits | structured metadata | Optional usage, rate, and availability information |

The repository supports four upstream API shapes:

1. Anthropic Messages: `/v1/messages`
2. OpenAI Chat Completions: `/v1/chat/completions`
3. OpenAI Responses: `/v1/responses`
4. Gemini: `generateContent`

These protocols are distinct request and response schemas and are adapted into FCC’s common model-routing layer.

### Provider relationship to models

A provider has many model descriptors. A model descriptor may identify a provider-specific model ID, display name, capabilities, context limits, and API protocol.

```mermaid
erDiagram
    PROVIDER ||--o{ PROVIDER_MODEL : offers
    PROVIDER ||--o{ API_KEY : configured_with
    PROVIDER ||--o{ MODEL_MAPPING : defines
    PROVIDER_MODEL ||--o{ MODEL_MAPPING : selected_by
```

Conceptual relationship:

- **Provider → Provider models:** one-to-many
- **Provider → API keys:** one-to-many
- **Provider → model mappings:** one-to-many
- **Provider model → model mappings:** one-to-many through mapping configuration

These are configuration relationships, not confirmed SQL foreign keys.

---

## Model catalog entry

The application contains provider and model catalogs. A catalog model typically contains:

| Field | Type | Description |
|---|---|---|
| `id` | `str` | Provider-native model identifier sent upstream |
| `name` | `str` | Display label |
| `provider_id` | `str` | Owning provider |
| `api` | enum/string | API protocol used to invoke the model |
| `context_window` | integer | Maximum context size, if known |
| `max_output_tokens` | integer | Maximum output limit, if known |
| `supports_tools` | `bool` | Tool/function-call capability |
| `supports_streaming` | `bool` | Streaming capability |
| `supports_reasoning` | `bool` | Reasoning/thinking capability |
| `input_modalities` | enum collection | Text/image/audio support |
| `output_modalities` | enum collection | Text/image/audio support |
| `pricing` | structured value | Optional token pricing metadata |
| `availability` | enum/string | Free, paid, subscription, local, unavailable, etc. |

The README explicitly states that the project supports free, paid, subscription, and local providers, so provider availability or cost classification is part of the domain even if it is represented through multiple catalog attributes.

### Model identity

Provider-native model IDs are not globally unique. A logical model is therefore normally identified by a composite key such as:

```text
(provider_id, provider_model_id)
```

An alias adds another logical identity layer:

```text
request_model_name → (provider_id, provider_model_id)
```

---

## Model routing / alias mappings

The core purpose of FCC is model and provider routing. A routing entry maps a requested model or Claude model family to a concrete provider model.

Example logical shape:

| Field | Type | Description |
|---|---|---|
| Requested alias | `str` | Name supplied by a harness, such as a Claude model alias |
| Provider ID | `str` | Selected provider |
| Target model ID | `str` | Provider-native model ID |
| Priority | integer | Preference among candidates |
| Fallback tier | integer | Fallback group |
| Enabled | `bool` | Whether mapping participates |
| Conditions | mapping | Optional restrictions |

The README names the Claude routing families:

- Fable
- Opus
- Sonnet
- Haiku

The environment also exposes model-specific configuration:

- `MODEL`
- `MODEL_FABLE`
- `MODEL_OPUS`
- `MODEL_SONNET`
- `MODEL_HAIKU`

These represent the requested model-selection values rather than database columns.

```mermaid
flowchart LR
    Requested[Requested model or alias]
    Mapping[Fallback and model mapping]
    Provider[Configured provider]
    Native[Provider-native model ID]
    API[Selected upstream API protocol]

    Requested --> Mapping
    Mapping --> Provider
    Mapping --> Native
    Provider --> API
    Native --> API
```

---

## Provider API key and fallback configuration

The README describes automatic multi-API-key fallback. A key record therefore has at least:

| Field | Type | Description |
|---|---|---|
| Provider ID | `str` | Owning provider |
| Secret value | `str` | API token/key |
| Optional label | `str` | Human-readable key name |
| Enabled | `bool` | Whether key may be used |
| Priority/order | integer | Key rotation/fallback order |
| Health state | enum/in-memory state | Last request result or disabled condition |
| Optional metadata | mapping | Provider-specific information |

A provider can have multiple keys. A request may try one key and then another according to retry/fallback policy.

Security note: API key values should be treated as secrets. Concrete persistence behavior cannot be inferred from the supplied files, but documentation should not imply that keys are stored in a repository-local relational table without evidence.

---

## Harness / protocol support

The README identifies twelve harnesses:

1. Claude Code
2. Codex
3. Pi
4. OpenCode
5. Cline
6. Hermes
7. DeepSeek Harness
8. Grok Build
9. Muse Code
10. Aider
11. Antigravity CLI
12. VS Code Chat

A harness configuration commonly contains:

| Field | Type | Description |
|---|---|---|
| Harness ID | enum/string | Stable harness identifier |
| Display name | `str` | UI label |
| Native API protocol | enum/string | Expected upstream-facing protocol |
| Request translation | mapping or callable metadata | How native requests are normalized |
| Response translation | mapping or callable metadata | How provider responses are normalized |
| Required auth/environment | mapping | Credentials or settings required to launch/use it |
| Launch command | string or structured value | CLI command |
| Feature flags | mapping | Optional capability behavior |

This is a code-defined adapter registry rather than a confirmed relational table.

---

# Request and response data structures

## Common normalized request

FCC adapts several client protocols into provider-specific requests. The common internal request model normally includes fields such as:

| Field | Type | Description |
|---|---|---|
| `model` | `str` | Requested model/alias |
| `messages` | collection of message objects | Conversation history |
| `system` | string or content collection | System prompt |
| `max_tokens` | integer | Output-token limit |
| `temperature` | number | Sampling temperature |
| `top_p` | number | Nucleus sampling value |
| `stream` | `bool` | Whether streaming is requested |
| `tools` | collection of tool definitions | Tool/function schema |
| `tool_choice` | enum/object | Tool-selection policy |
| `metadata` | mapping | Request metadata |
| `stop_sequences` | string collection | Stop conditions |
| Provider-specific fields | mapping | Protocol-specific options |

### Message structure

| Field | Type | Description |
|---|---|---|
| `role` | enum | `system`, `user`, `assistant`, `tool`, or provider-specific role |
| `content` | string or content-part collection | Text and/or multimodal content |
| `name` | optional `str` | Participant/tool name where applicable |
| `tool_calls` | optional collection | Assistant tool invocations |
| `tool_call_id` | optional `str` | Link from a tool result to its call |
| `reasoning` | optional structured value | Thinking/reasoning content |

### Tool definition structure

| Field | Type | Description |
|---|---|---|
| `name` | `str` | Tool identifier |
| `description` | optional `str` | Human-readable purpose |
| `input_schema` | mapping | JSON Schema for arguments |
| `type` | optional enum/string | Tool type where required |
| Provider-specific metadata | mapping | Provider compatibility information |

### Tool call structure

| Field | Type | Description |
|---|---|---|
| `id` | `str` | Correlation identifier |
| `name` | `str` | Tool name |
| `arguments` | mapping or partial JSON text | Tool arguments |
| `type` | optional enum/string | Tool call type |
| Index/order | optional integer | Streaming or ordering information |
| Provider-specific metadata | mapping | Native call metadata |

### Tool result structure

| Field | Type | Description |
|---|---|---|
| `tool_call_id` | `str` | Parent tool call ID |
| `content` | string or content-part collection | Tool output |
| `is_error` | optional `bool` | Error status |
| Name/type metadata | optional | Protocol-specific details |

---

## Anthropic Messages schema

The upstream Anthropic-compatible endpoint is `/v1/messages`.

Its principal data shape includes:

```text
MessagesRequest
├── model: str
├── messages: list[Message]
├── system: str | list[ContentBlock]
├── max_tokens: int
├── metadata: object | null
├── stop_sequences: list[str] | null
├── stream: bool | null
├── temperature: number | null
├── top_p: number | null
├── tools: list[Tool]
├── tool_choice: object | null
└── thinking: object | null
```

The request may contain Anthropic-style content blocks such as:

- Text
- Image/source
- Document
- Tool use
- Tool result
- Thinking
- Redacted thinking

Streaming events form an ordered event sequence containing message lifecycle events, content-block lifecycle events, and delta events. Exact event names and fields must be verified against the repository’s Anthropic adapter and contract tests.

---

## OpenAI Chat Completions schema

The upstream OpenAI-compatible endpoint is `/v1/chat/completions`.

Typical request fields are:

```text
ChatCompletionRequest
├── model: str
├── messages: list[ChatMessage]
├── frequency_penalty: number | null
├── function_call: string | object | null
├── functions: list[FunctionDefinition] | null
├── logit_bias: map[str, int] | null
├── max_completion_tokens: int | null
├── max_tokens: int | null
├── n: int | null
├── parallel_tool_calls: bool | null
├── presence_penalty: number | null
├── response_format: object | null
├── seed: int | null
├── stop: str | list[str] | null
├── stream: bool | null
├── stream_options: object | null
├── temperature: number | null
├── tool_choice: string | object | null
├── tools: list[ToolDefinition] | null
├── top_logprobs: int | null
├── top_p: number | null
├── user: str | null
└── reasoning_effort: string | null
```

Chat messages generally contain:

| Field | Type | Description |
|---|---|---|
| `role` | enum | `system`, `user`, `assistant`, `tool`, `developer`, or provider-specific role |
| `content` | string or content-part collection | Message payload |
| `name` | optional `str` | Function/tool name |
| `tool_calls` | optional collection | Tool calls |
| `tool_call_id` | optional `str` | Tool-result correlation |
| `refusal` | optional `str` | Refusal text |

---

## OpenAI Responses schema

The upstream endpoint is `/v1/responses`.

The Responses API differs from Chat Completions by separating reusable instructions, input items, tools, and response output items.

Typical request fields include:

| Field | Type | Description |
|---|---|---|
| `model` | `str` | Requested model |
| `input` | string or item collection | User input or structured input items |
| `instructions` | optional `str` | System/developer instructions |
| `tools` | collection | Tool definitions |
| `tool_choice` | enum/object | Tool policy |
| `text` | mapping | Text response formatting |
| `reasoning` | mapping | Reasoning configuration |
| `include` | string collection | Requested output inclusions |
| `max_output_tokens` | integer | Output limit |
| `temperature` | number | Sampling temperature |
| `top_p` | number | Nucleus sampling |
| `stream` | `bool` | Streaming flag |
| `previous_response_id` | optional `str` | Server-side response continuation |
| `store` | optional `bool` | Upstream persistence preference |
| `metadata` | mapping | Request metadata |

Important distinction from Chat Completions: tool calls and tool results are represented as typed **input/output items**, rather than only message roles.

---

## Gemini schema

The Gemini upstream path is `generateContent`.

Typical request content includes:

| Field | Type | Description |
|---|---|---|
| `contents` | collection of content records | Conversation turns |
| `systemInstruction` | structured content | System instruction |
| `tools` | collection | Function declarations |
| `toolConfig` | mapping | Function-calling policy |
| `safetySettings` | collection | Category thresholds |
| `generationConfig` | mapping | Temperature, token limits, top-p, response MIME type |
| `cachedContent` | optional `str` | Cached-context reference |

A Gemini content record normally has:

```text
Content
├── role: "user" | "model"
└── parts: list[Part]
```

A part may contain:

- `text`
- `functionCall`
- `functionResponse`
- `inlineData`
- `fileData`
- `thought`
- `thoughtSignature`

The smoke documentation specifically mentions Gemini signed history and `thoughtSignature`, indicating that reasoning-related signatures may be preserved as part of tool-history continuity.

---

# Streaming and session structures

## Stream event envelope

FCC preserves native streaming, tool use, and interleaved thinking. Its internal stream representation therefore needs to preserve:

| Field | Type | Description |
|---|---|---|
| Event type | enum/string | Start, delta, complete, error, usage, etc. |
| Response/model identity | mapping or `str` | Upstream response identity |
| Sequence/order | integer | Event ordering |
| Content delta | string or structured value | Incremental content |
| Tool-call delta | structured value | Incremental tool-call metadata or arguments |
| Thinking delta | structured value | Incremental reasoning content |
| Usage | mapping | Input/output/cache token counts |
| Finish reason | enum/string | Native completion reason |
| Provider-native metadata | mapping | Event-specific fields |

Exact event names should be sourced from the streaming adapters under `src/free_claude_code/` and contract assertions in `tests/contracts/`.

## Conversation/session state

The project supports native browser Code sessions and session cleanup. A session normally carries:

| Field | Type | Description |
|---|---|---|
| Session ID | `str` | Stable session identifier |
| Harness/protocol | enum/string | Client protocol |
| Created/updated timestamps | datetime | Lifecycle timestamps |
| Status | enum | Active, stopped, completed, failed, cleaned |
| Conversation history | collection | Normalized