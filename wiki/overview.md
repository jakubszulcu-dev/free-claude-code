# Overview

free-claude-code is the imported upstream Python project (a local proxy that
puts coding agents on OpenAI-compatible providers), wrapped in a ProductOS
develop-stage run. The run's scope is Telegram access control: `ALLOWED_TELEGRAM_USER_ID`
now accepts a comma-separated list of user IDs, mirroring the Discord channel
pattern (`ALLOWED_DISCORD_CHANNELS`), while unknown senders stay blocked
fail-closed and a single-ID configuration keeps working. The change touches
the messaging platform modules, settings, the Admin manifest and the `fcc-doctor`
diagnostics, and is covered by pytest, ruff and pyrefly.
