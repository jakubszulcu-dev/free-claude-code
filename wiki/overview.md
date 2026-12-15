---
type: overview
status: active
updatedAt: 2026-12-15T00:00:00Z
tags: [free-claude-code, telegram, routing, owner-only]
scope: project
related: [project/entity-telegram-allow-list.md, project/entity-claude-settings-routing.md, agents/ideation/output.md]
---

# Overview

free-claude-code is a local proxy that lets coding agents use the owner's
OpenAI-compatible providers. The product concept is intentionally narrow: one
owner talks to a locally running coding agent from Telegram, while execution,
provider credentials and routing remain on the owner's machine.

The verified Telegram gate accepts a comma-separated list of numeric user IDs
but fails closed; the current owner-only deployment uses one ID. When a
`settings.json` would route managed traffic around the proxy, the Telegram path
uses a private `--settings` document to neutralize the override for that session,
the direct CLI path hard-fails, and the platform settings file is never edited.

The next candidate priorities are explicit repository/session control,
default-deny remote approvals, and Telegram-native status and recovery. The
canonical concept is in [the ideation brief](agents/ideation/output.md); verified
implementation detail lives in the [Telegram allow-list](project/entity-telegram-allow-list.md)
and [settings-routing](project/entity-claude-settings-routing.md) pages.
