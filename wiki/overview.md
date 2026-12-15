---
type: overview
scope: project
status: active
createdAt: 2026-12-15T00:00:00Z
updatedAt: 2026-12-15T10:48:00Z
tags: [overview]
related: [product-concept.md, entity-telegram-allow-list.md, entity-claude-settings-routing.md]
---

# Overview

free-claude-code is a local proxy that puts coding agents on OpenAI-compatible
providers, run as an owner-operated tool rather than a product with an
audience. The confirmed concept: one person — the owner — sends work from
Telegram, the agent runs locally, and model traffic goes through the owner's
own provider and never through Claude's API. The concept brief
(`wiki/agents/ideation/output.md`) documents what works today — the
comma-separated Telegram allow-list (fail-closed) and the `settings.json`
routing fix, where the managed path neutralizes the platform's override via a
private `--settings` document while the CLI path hard-fails and the platform's
own file is never edited — and ranks the next three features: repository and
session control from Telegram, remote approval and execution safety, and
Telegram-native status and recovery.
