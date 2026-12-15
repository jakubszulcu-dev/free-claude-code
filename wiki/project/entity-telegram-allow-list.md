---
type: entity
scope: project
title: Telegram allow-list
updated: 2026-12-15
---

# Telegram allow-list

`ALLOWED_TELEGRAM_USER_ID` is the only gate on who may drive the Telegram bot.
Since 2026-12-15 it holds a **comma-separated list** of numeric Telegram user
IDs (`"111,222"`); a single ID (`"111"`) keeps working unchanged. The env var
name did not change, so existing single-user deployments are unaffected.

## Shape of the implementation

| Layer | Artifact | Role |
| --- | --- | --- |
| Parsing | `messaging/platforms/telegram_inbound.py` → `parse_allowed_user_ids()` | Splits on commas, trims, drops empty parts, de-duplicates, **keeps configuration order** |
| Gate | `messaging/platforms/telegram_inbound.py` → `is_allowed_telegram_user()` | `bool(allowed_user_ids) and user_id in allowed_user_ids` — empty list means nobody |
| Runtime | `messaging/platforms/telegram.py` → `TelegramRuntime.allowed_user_ids` | Parsed tuple, used by text, voice and `/start` paths |
| Wiring | `messaging/platforms/factory.py`, `runtime/messaging_service.py` | `MessagingPlatformOptions.allowed_telegram_user_ids` |
| Settings | `config/settings.py` → `allowed_telegram_user_ids` | Env alias stays `ALLOWED_TELEGRAM_USER_ID` |
| Admin UI | `config/admin/manifest.py` | Label "Allowed Telegram User IDs", description explains the comma-separated list |
| Diagnostics | `runtime/diagnostics.py` → `telegram_user_summary()` | Reports `configured` + `allowed_count`, never the IDs |

## Invariants

- **Fail closed.** No configured users ⇒ every sender is ignored (text, voice
  and the `/start` greeting). This is the behavior the upstream commit
  `9f0697d` ("Ignore every Telegram user until one is allowed") introduced and
  it must not be weakened.
- **Order matters.** The parsed value is a tuple, not a set, because the
  Telegram startup notice greets the **first** listed user
  (`factory.py` → `MessagingStartupNotice.chat_id`).
- **IDs stay private.** The allow-list is in `diagnostics.EXCLUDED_FIELDS`;
  the doctor report exposes only a count.

## Coverage

`tests/messaging/test_telegram_access.py` (parsing, text gating, voice gating,
runtime behavior), `tests/config/test_admin_manifest.py` (Admin field),
`tests/cli/test_doctor.py` (doctor summary + `no_allowed_users` error),
`tests/messaging/test_messaging_factory.py` (startup notice uses the first ID).
