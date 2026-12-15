---
type: concept
scope: project
title: Runbook — uruchomienie i weryfikacja serwera FCC (Telegram + NVIDIA NIM)
updated: 2026-12-15
---

# Runbook — serwer FCC: Telegram + NVIDIA NIM

Procedura startu i weryfikacji lokalnego proxy `free-claude-code` (FCC) na tym
repo. Wszystkie komendy wykonuje się z `/home/user`.

> **Proweniencja.** Plik `wiki/project/fcc-telegram-setup-runbook.md` nie istniał
> w drzewie roboczym ani w historii git (`git log --all --name-only` — brak
> takiego pliku). Runbook został odtworzony z faktycznego kodu repo
> (`src/free_claude_code/`, `pyproject.toml`) i z wymagań podanych w zgłoszeniu.
> Poniżej: krok, polecenie, oczekiwany wynik.

## Założenia

| Element | Wartość |
| --- | --- |
| Repo | `/home/user` |
| Venv | `/tmp/fcc-venv` (CPython 3.14.10 — `pyproject.toml` pinuje `requires-python = "==3.14.10"`) |
| Instalacja | `uv pip install --python /tmp/fcc-venv/bin/python -e .` |
| Konfiguracja | `/home/user/.env` (legacy dotenv → konsolidowany do `~/.fcc/.env`) |
| Entry pointy | `fcc-server` (FastAPI/uvicorn), `fcc-doctor` (raport diagnostyczny JSON) |
| Domyślny model | `nvidia_nim/nvidia/nemotron-3-ultra-550b-a55b` (`config/constants.py`) |
| Baza NIM | `https://integrate.api.nvidia.com/v1` (`config/provider_catalog.py`) |

## Krok 1 — Środowisko i venv

```bash
/tmp/fcc-venv/bin/python --version        # musi być 3.14.10
ls /tmp/fcc-venv/bin | grep -E '^fcc-(server|doctor)$'
```

**Oczekiwany wynik:** `Python 3.14.10` + oba entry pointy. Kod używa PEP 695
(`def f[T]`, `type X = ...`), więc Python < 3.12 nie parsuje modułów.

## Krok 2 — Konfiguracja w `/home/user/.env`

Sprawdzenie **obecności kluczy bez drukowania wartości**:

```bash
cut -d= -f1 /home/user/.env
```

Wymagane: `NVIDIA_NIM_API_KEY`, `TELEGRAM_BOT_TOKEN`, `ALLOWED_TELEGRAM_USER_ID`,
`MESSAGING_PLATFORM=telegram`, `MODEL` (domyślnie `nvidia_nim/...`).

## Krok 3 — Bind panelu admina (nie publiczny) i port

`Settings.host` (`HOST`, domyślnie `0.0.0.0`) i `Settings.port` (`PORT`,
domyślnie 8082) decydują, gdzie nasłuchuje serwer
(`cli/commands.py::ServerSupervisor._run_once` → `ServerSockets.reserve`).

Panel admina dodatkowo pilnuje pętli zwrotnej w warstwie HTTP
(`api/admin_security.py::require_loopback_admin` → 403 dla nie-loopback).

- `HOST=127.0.0.1` — obowiązkowe, inaczej proxy nasłuchuje publicznie.
- `PORT` — **musi nie być 3000**: port 3000 zajmuje preview ProductOS
  (`serve -l 3000 /home/user`). Używamy 8082 (domyślnie upstream, wolny).

## Krok 4 — Start serwera

```bash
cd /home/user
nohup /tmp/fcc-venv/bin/fcc-server --auto-started > /tmp/fcc-server.log 2>&1 &
echo $! > /tmp/fcc-server.pid
```

Log: `~/.fcc/logs/server.log` (oraz `/tmp/fcc-server.log`).

## Krok 5 — Nasłuch i bind

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8082/admin
```

Potwierdzenie, że **nasłuch jest wyłącznie na 127.0.0.1** (nie `0.0.0.0`).

## Krok 6 — `fcc-doctor`

```bash
/tmp/fcc-venv/bin/fcc-doctor
```

Raport JSON (`runtime/diagnostics.py::collect_report`). Zawiera `providers`
(`configured`/`referenced` per provider), `model_routing`, `integrations` oraz
`runtime`. Sekrety są wyłączone (`diagnostics.EXCLUDED_FIELDS`), raport podaje
tylko `configured` + `allowed_count` dla listy Telegram.

## Krok 7 — Prawdziwe żądanie do NVIDIA NIM

Dwa realne wywołania, oba z realną odpowiedzią:

1. **Przez proxy (Anthropic-style)** — `POST http://127.0.0.1:8082/v1/messages`
   (`api/routes.py`), z modelem NIM w nagłówku.
2. **Bezpośrednio na NIM** — `POST https://integrate.api.nvidia.com/v1/messages`
   z `Authorization: Bearer $NVIDIA_NIM_API_KEY`.

## Krok 8 — Telegram + panel admina

- Stan integracji Telegram w logu serwera (`messaging/platforms/...`):
  start platformy, handshake `getMe`, dopuszczenie nadawcy.
- Panel admina **nie jest publiczny**: bind `127.0.0.1` + 403 dla żądania
  spoza pętli zwrotnej.
