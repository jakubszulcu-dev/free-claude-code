# Wiki index

Catalog of the pages in this wiki. Detail lives in `project/`, durable facts in
`memory/MEMORY.md`, the journal in `log.md`.

## Entities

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

- Routing `settings.json` obsługuje osobno dla każdej powierzchni FCC:
  CLI `fcc-claude` **odmawia** (jest terminal do zgłoszenia), ścieżka
  messaging **neutralizuje** (nie ma terminala) — wspólna polityka w
  `harnesses/claude_settings.py`.

## Open Questions

- Token bota Telegram z `/home/user/.env` jest odrzucany przez Bot API:
  `401 {"ok":false,"description":"Unauthorized"}` na każdej metodzie — w odróżnieniu
  od nieznanego tokenu (`"Unauthorized: invalid token specified"`). Telegram
  zna bota, ale odmawia dostępu, więc token musi zostać **wydany ponownie**
  przez właściciela w @BotFather (`/revoke`). To stan po stronie bota — nie
  routing i nie sieć.

## Assumptions

- None yet.

## Sessions

- None yet.
