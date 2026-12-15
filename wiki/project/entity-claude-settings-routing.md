---
type: entity
scope: project
title: Claude Code settings routing (settings.json → proxy)
updated: 2026-12-15
---

# Claude Code settings routing

Claude Code merges the `env` block of every settings file it reads **over** the
process environment, so a settings file that names another provider silently
sends requests past the FCC proxy. Two FCC surfaces are affected, and they now
behave differently on purpose.

## The two surfaces

| Surface | Entry point | Behaviour |
| --- | --- | --- |
| CLI `fcc-claude` | `cli/launchers/claude.py::_configure` | **Hard fail** — `LaunchError` listing the offending files and keys. The operator is at a terminal and can fix it. |
| Messaging / Telegram | `cli/managed/claude.py::build_managed_claude_invocation` | **Neutralize** — writes a private `--settings` document that pins the session back to the proxy and logs loudly. A turn has no terminal to report to, so refusing would strand the conversation. |

## Shared module

`src/free_claude_code/harnesses/claude_settings.py` owns the policy both
surfaces use:

- `routes_requests(key)` — a key routes requests away when it starts with
  `ANTHROPIC_` or is a `CLAUDE_CODE_USE_*` provider switch.
- `bypassing_settings(base_env, project_root=None)` — the detection the CLI
  path turns into a hard fail. Scans the user settings file, the project
  settings file and the project-local one.
- `build_settings_override(...)` — the messaging path's neutralizer. Returns
  `None` when nothing routes away, so a clean session runs exactly as it would
  without FCC.
- `proxy_override_env(...)` — maps each offending key to a safe value.

## Override values

| Key | Value |
| --- | --- |
| `ANTHROPIC_BASE_URL` | the FCC proxy root URL |
| `ANTHROPIC_AUTH_TOKEN` | the FCC proxy token |
| `ANTHROPIC_MODEL`, `ANTHROPIC_SMALL_FAST_MODEL`, `ANTHROPIC_DEFAULT_*_MODEL` | the managed model tier (`fable`) |
| `ANTHROPIC_API_KEY`, `CLAUDE_CODE_USE_*` | `""` — an empty value reads as unset |

## Rules

- ⛔ **Never edit `/root/.claude/settings.json`.** Neutralization happens
  through `--settings`, which Claude Code merges over the files it reads on its
  own. Editing the platform's file would fight the platform.
- ⛔ **Never put the proxy token in `argv`.** It is visible in `ps` and in the
  `cli_argv` trace field. It goes only into the 0600 override document.
- The override document lives at
  `~/.fcc/tmp/managed/claude-session-<sha256(proxy url)[:16]>.json`
  (file 0600, directory 0700).
- The user's `hooks` and `mcpServers` from the global settings file are carried
  into the override document so the neutralization costs the user nothing.
- Logging names the **files and keys**, never their values.

## Claude Code 2.1.347 semantics (measured)

| Question | Answer |
| --- | --- |
| `--settings <file>` vs. the global `settings.json` | the file wins, `env` merged per key |
| `--settings` vs. global `hooks` | merged — the global hook still fires |
| The same hook in both files | one execution, no duplicate |
| `CLAUDE_CODE_USE_BEDROCK: ""` | switch off — an empty value reads as unset |
| `ANTHROPIC_API_KEY: ""` plus `ANTHROPIC_AUTH_TOKEN` | `Bearer <token>` only, no `x-api-key` |

Measured against Claude Code 2.1.347 with a local mock server, because the
merge behaviour is not documented and guessing it would break routing either
way.

## Verification

`~/.fcc/logs/server.log` is JSON-lines; the event payload lives in
`record.extra.trace_payload`. A request that reached the proxy carries
`provider.attempt.resolved` with `provider` and `model`. Absence of that event
in the request window means the request bypassed the proxy.

Verified 2026-12-15 end to end: the managed invocation with the platform's
`/root/.claude/settings.json` in place produced
`provider.attempt.resolved {"provider": "nvidia_nim", "outcome": "accepted"}`,
and the same invocation without `--settings` reached the foreign endpoint with
the foreign token while the proxy log grew by zero lines.

See `wiki/project/fcc-telegram-setup-runbook.md` for the runbook.
