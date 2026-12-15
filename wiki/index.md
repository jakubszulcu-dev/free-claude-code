---
type: index
scope: project
status: active
createdAt: 2026-12-15T00:00:00Z
updatedAt: 2026-12-15T10:48:00Z
tags: [index]
related: [product-concept.md, entity-telegram-allow-list.md, entity-claude-settings-routing.md]
---

# Wiki index

Catalog of the pages in this wiki. Detail lives in `project/`, durable facts in
`memory/MEMORY.md`, the journal in `log.md`.

## Entities

- [free-claude-code — product concept](project/product-concept.md) — name,
  primary user, core loop, boundaries, and the next three features to build.
- [Telegram allow-list](project/entity-telegram-allow-list.md) — who may drive
  the Telegram bot; comma-separated `ALLOWED_TELEGRAM_USER_ID`, fail closed.
- [Claude Code settings routing](project/entity-claude-settings-routing.md) —
  how `settings.json` overrides FCC's env, and why the CLI path hard-fails
  while the messaging path neutralizes via a private `--settings` document.

## Concepts

- [Runbook — uruchomienie i weryfikacja serwera FCC](project/fcc-telegram-setup-runbook.md)
  — 8 kroków od venv po panel admina: bind `127.0.0.1:8082`, `fcc-doctor`,
  realne żądanie do NVIDIA NIM, stan integracji Telegram. Rozszerzony 2026-12-15
  o naprawę routingu: neutralizację nadpisania `settings.json` na ścieżce
  messaging, zmierzoną semantykę `--settings` i weryfikację A/B.

## Decisions

- Product identity locked: **free-claude-code** (no rename), owner-only
  audience, Telegram-to-local-agent core loop, no monetization — see
  [product concept](project/product-concept.md).
- Routing `settings.json` obsługuje osobno dla każdej powierzchni FCC:
  CLI `fcc-claude` **odmawia** (jest terminal do zgłoszenia), ścieżka
  messaging **neutralizuje** (nie ma terminala) — wspólna polityka w
  `harnesses/claude_settings.py`.

## Open Questions

- Seven logged in `wiki/agents/ideation/open-questions.md` — repository
  selection without traversal, unattended/approval/deny split for local
  actions, new-session vs. continuation, approval message content, in-flight
  turns on delivery failure, bot-initiated recovery, local retention.

## Assumptions

- Monetization is out of scope: owner-operated working tool, not a commercial
  offering.
- Near-term value comes from control, recoverability and execution safety
  rather than broader multi-user collaboration.

## Sessions

- None yet.

## Files available under /home/user/wiki/project/
- entity-claude-settings-routing.md
- entity-telegram-allow-list.md
- fcc-telegram-setup-runbook.md
- product-concept.md

## Files available under /home/user/wiki/agents/
- productos/output.md
- ideation/output.md
- ideation/open-questions.md

## Code Wiki (codebase context — generated from linked GitHub repos, read via read_file)
Structured documentation of the project's codebase. Read overview.md first, drill into modules/ for details:
- /home/user/wiki/codebase/free-claude-code/data-model.md
- /home/user/wiki/codebase/free-claude-code/diagrams.md
- /home/user/wiki/codebase/free-claude-code/overview.md
- /home/user/wiki/codebase/free-claude-code/patterns.md
