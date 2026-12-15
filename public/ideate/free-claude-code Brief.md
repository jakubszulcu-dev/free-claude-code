---
type: agent-output
agent: ideation
status: active
createdAt: 2026-12-15T10:46:07.075Z
updatedAt: 2026-12-15T10:46:07.075Z
session: mcp_e8febgb6
tags: []
---

# free-claude-code

## Purpose

free-claude-code is a local proxy that lets coding agents use the owner's OpenAI-compatible providers. Its practical product loop is narrower than the repository's total feature set: the owner sends work to a coding agent from Telegram, the agent runs locally, and model traffic goes through the owner's configured provider.

This document is an operating brief for the owner. It describes what works today, where the safety boundaries are, and which capabilities are worth building next. It is not positioning copy and does not treat repository breadth as proof that every path is equally mature.

## Primary user

One person: the owner, running the system on a local machine.

The current product is not being shaped for teams, hosted tenants, or unknown Telegram users. Multi-user configuration exists as an access-control capability, but the intended deployment remains owner-only.

## Core loop

1. The owner sends a request to the Telegram bot.
2. The Telegram adapter checks the sender against the configured allow-list.
3. An allowed request starts or continues a managed local coding-agent turn.
4. The managed invocation keeps model traffic on the local free-claude-code proxy.
5. The proxy resolves the configured upstream provider and returns the result through Telegram.

The loop is useful when the owner wants to start or continue coding work away from the local terminal without giving up control of the provider account or local execution environment.

## Verified state

### Telegram access control

- `ALLOWED_TELEGRAM_USER_ID` accepts a comma-separated list of numeric Telegram user IDs. A single ID remains valid.
- Parsing trims entries, ignores empty parts, removes duplicates, and preserves configuration order.
- The gate fails closed: an empty parsed list allows nobody, and unknown senders are ignored across text, voice, and `/start` handling.
- Order is significant because the first configured ID receives the startup notice.
- Diagnostics expose only whether the list is configured and the number of allowed users; they do not disclose the IDs.
- The owner-only deployment currently uses one allowed ID even though the implementation supports several.

### Routing around `settings.json`

A user or project `settings.json` can override the process environment and silently route a coding-agent request away from the free-claude-code proxy. The two launch surfaces handle that risk differently:

- **Managed/Telegram path:** when routing keys would bypass the proxy, free-claude-code creates a private settings document and passes it with `--settings`. The document pins the proxy URL, authentication, and model, while neutralizing conflicting provider switches. It is stored with private permissions; the proxy credential is not placed in process arguments or logs.
- **Direct CLI path:** the launcher hard-fails and reports the offending settings files and keys. This is deliberate because the owner has a terminal in which to correct the conflict.
- **Platform configuration:** the existing platform `settings.json` is never edited. The managed path neutralizes its routing effect only for the launched session.
- **Clean configuration:** when no settings file would route around the proxy, no override document is needed.
- **Verification:** the managed path has been exercised end to end with a conflicting platform settings file present; the proxy recorded resolution through the configured provider. The control run without `--settings` bypassed the proxy.

## Product boundaries

- Local-first: execution and provider credentials stay on the owner's machine.
- Owner-operated: Telegram is a remote control surface, not a shared collaboration product.
- Provider-controlled: the owner supplies and chooses the upstream provider.
- Fail-closed access: missing Telegram authorization must never degrade into open access.
- Non-destructive routing: platform-owned settings remain untouched.
- Honest observability: provider routing is confirmed from proxy events, not inferred from a displayed model name.

## Candidate priorities

These are the next three features worth building; they are recommendations, not committed requirements.

### 1. Explicit repository and session control from Telegram

Add a small command surface to list active sessions, show the current repository and working directory, start a new session in an allowed repository, and resume or stop an existing session. Every response should make the active context visible so a remote message cannot accidentally land in the wrong codebase.

Why first: the current loop proves transport and routing, but remote coding is only dependable when the owner can see and control which local context will receive the next instruction.

### 2. Remote approval and execution safety

Carry interactive approval requests back to Telegram with enough context to allow or deny them: proposed command or action, repository, risk category, timeout, and a clear default-deny result. Add owner-configurable rules for actions that may run without prompting and actions that are never allowed remotely.

Why next: Telegram removes the owner from the terminal. Any local coding workflow that can mutate files or run commands needs an explicit approval path rather than hidden assumptions about unattended execution.

### 3. Telegram-native status and recovery

Add a concise status command showing local service health, active session, configured provider and model, whether the last request reached the proxy, and the last safe error. Include actionable recovery messages for an offline local server, rejected bot credential, blocked sender, provider failure, and detected routing conflict—without exposing tokens, allow-list IDs, or sensitive paths.

Why next: the verified system already has the necessary diagnostic signals, but the owner should not need local log access to distinguish transport, authorization, routing, and provider failures.

## Success signals

For the current owner-only concept, useful evidence is operational rather than growth-oriented:

- An authorized Telegram request reliably reaches the intended local session.
- Unauthorized or unconfigured senders never start work.
- The owner can identify the active repository and session before a mutating action.
- Approval-required actions default to denial when the owner does not respond.
- The proxy log confirms the selected upstream provider for completed turns.
- Common failures can be diagnosed from Telegram without exposing secrets.

## Assumptions

- Monetization is outside the current scope because this is an owner-operated working tool, not a commercial offering.
- Near-term value comes from control, recoverability, and execution safety rather than broader multi-user collaboration.

## Open questions

- What is the minimum safe way to select a repository remotely without allowing arbitrary filesystem traversal?
- Which local actions may run unattended, which require per-action approval, and which must always be denied from Telegram?
- How should the owner distinguish a new session from a continuation when natural-language messages arrive without an explicit command?
- What information is sufficient to approve a command remotely without leaking secrets or overwhelming a phone-sized message?
- What should happen to an in-flight turn when Telegram delivery fails after local work has already started?
- Which recovery actions may the bot perform itself, and which should remain instructions for the owner at the machine?
- How long should session history and operational audit events be retained locally?
