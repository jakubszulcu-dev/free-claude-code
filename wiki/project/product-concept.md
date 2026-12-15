---
type: entity
scope: project
status: active
createdAt: 2026-12-15T10:47:00Z
updatedAt: 2026-12-15T10:47:00Z
tags: [product-concept, owner-only, telegram]
related: [entity-telegram-allow-list.md, entity-claude-settings-routing.md, fcc-telegram-setup-runbook.md]
---

# free-claude-code — product concept

The operating brief lives in `wiki/agents/ideation/output.md`. This page holds
the decisions that must survive a reboot.

## Identity

- **Name:** free-claude-code. Confirmed by the owner on 2026-12-15 — no rename.
- **Primary user:** one person. The owner, running the system on a local
  machine. Not teams, not hosted tenants, not unknown Telegram users.
- **Audience for this brief:** the owner's own working notes. Precise and
  honest beats promotional; repository breadth is not evidence that every path
  is equally mature.

## Core loop

1. The owner sends a request to the Telegram bot.
2. The Telegram adapter checks the sender against the configured allow-list.
3. An allowed request starts or continues a managed local coding-agent turn.
4. The managed invocation keeps model traffic on the local FCC proxy.
5. The proxy resolves the configured upstream provider and returns the result
   through Telegram.

The loop earns its keep when the owner wants to start or continue coding work
away from the local terminal without giving up control of the provider account
or the local execution environment.

## Boundaries

- **Local-first** — execution and provider credentials stay on the owner's machine.
- **Owner-operated** — Telegram is a remote control surface, not a shared
  collaboration product.
- **Provider-controlled** — the owner supplies and chooses the upstream provider.
- **Fail-closed access** — missing Telegram authorization must never degrade
  into open access.
- **Non-destructive routing** — platform-owned settings stay untouched.
- **Honest observability** — provider routing is confirmed from proxy events,
  never inferred from a displayed model name.

## Monetization

Out of scope. This is an owner-operated working tool, not a commercial offering.
Near-term value comes from control, recoverability and execution safety — not
from broader multi-user collaboration.

## Next three features to build

Ranked, and still recommendations rather than committed requirements.

1. **Repository and session control from Telegram** — list active sessions,
   show the current repository and working directory, start a session in an
   allowed repository, resume or stop one. Every response makes the active
   context visible, so a remote message cannot land in the wrong codebase.
2. **Remote approval and execution safety** — carry interactive approval
   requests back to Telegram with the proposed action, repository, risk
   category and timeout; default to deny when the owner does not respond; let
   the owner configure what may run unattended and what is never allowed.
3. **Telegram-native status and recovery** — one status command showing service
   health, active session, configured provider and model, whether the last
   request reached the proxy, and the last safe error; actionable recovery for
   an offline server, a rejected bot credential, a blocked sender, a provider
   failure and a detected routing conflict — without exposing tokens,
   allow-list IDs or sensitive paths.

The ordering is not arbitrary: transport and routing are already proven, so
the remaining risk is *wrong work in the wrong place* (1), *unattended
mutation* (2), and *undiagnosable failures* (3).

## Success signals

Operational, not growth-oriented:

- An authorized Telegram request reliably reaches the intended local session.
- Unauthorized or unconfigured senders never start work.
- The owner can identify the active repository and session before a mutating action.
- Approval-required actions default to denial when the owner does not respond.
- The proxy log confirms the selected upstream provider for completed turns.
- Common failures are diagnosable from Telegram without exposing secrets.

## Open questions

Seven were logged during ideation — repository selection without arbitrary
filesystem traversal, the unattended/approval/deny split for local actions,
new-session vs. continuation targeting, what a phone-sized approval message
must contain, in-flight turns when Telegram delivery fails after local work
started, which recovery actions the bot may take itself, and local retention
for session history and audit events. See
`wiki/agents/ideation/open-questions.md`.

## Related

- [Telegram allow-list](./entity-telegram-allow-list.md)
- [Claude Code settings routing](./entity-claude-settings-routing.md)
- [FCC setup runbook](./fcc-telegram-setup-runbook.md)
