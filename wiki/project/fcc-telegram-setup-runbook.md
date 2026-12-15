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
env -u HOST -u PORT nohup /tmp/fcc-venv/bin/fcc-server --auto-started \
  > /tmp/fcc-server.log 2>&1 &
echo $! > /tmp/fcc-server.pid
```

Log: `~/.fcc/logs/server.log` (oraz `/tmp/fcc-server.log`).

> ⚠️ **Pułapka: ambient env hosta nadpisuje konfigurację.** Ten sandbox eksportuje
> `HOST=::` i `PORT=80` w środowisku procesu, a `compose_settings_snapshot`
> (`config/loader.py`) daje **priorytet env procesu nad `~/.fcc/.env`**. Bez
> `env -u HOST -u PORT` serwer wystartuje na `:::80` — czyli publicznie.
> Sprawdzone: pierwsze uruchomienie faktycznie nasłuchało na `:::80`; po
> poprawce — wyłącznie `127.0.0.1:8082`. Równoważne i jednoznaczne jest
> jawne podanie wartości: `env HOST=127.0.0.1 PORT=8082 fcc-server`.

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

## Wynik z 2026-12-15 (przebieg rzeczywisty)

| # | Krok | Wynik rzeczywisty |
| --- | --- | --- |
| 1 | Środowisko | `Python 3.14.10` w `/tmp/fcc-venv` (CPython pobrany przez `uv`; systemowy Python to 3.11 — za stary dla składni PEP 695). Entry pointy `fcc-server`, `fcc-doctor` obecne. |
| 2 | Konfiguracja | `/home/user/.env` → 9 kluczy: `ALLOWED_DIR`, `ALLOWED_TELEGRAM_USER_ID`, `FCC_OPEN_BROWSER`, `HOST`, `MESSAGING_PLATFORM`, `NVIDIA_NIM_API_KEY`, `PORT`, `TELEGRAM_BOT_TOKEN`, `VOICE_NOTE_ENABLED`. Dodano `HOST=127.0.0.1`, `PORT=8082`, `FCC_OPEN_BROWSER=false`; `PORT=3000` → `8082` (3000 zajmuje preview ProductOS). |
| 3 | Bind | `HOST=127.0.0.1` + `PORT=8082` w `/home/user/.env` i w skonsolidowanym `~/.fcc/.env`. |
| 4 | Start | `fcc-server` działa (PID z `/tmp/fcc-server.pid`), log `~/.fcc/logs/server.log` (JSON-lines). |
| 5 | Nasłuch | `/proc/net/tcp`: **tylko** `127.0.0.1:8082` (`0100007F:1F92`). Brak `:::8082`, brak `0.0.0.0:8082`. `GET /admin` → **200**. |
| 6 | `fcc-doctor` | JSON bez błędów (`errors: []`); `runtime.host=127.0.0.1`, `runtime.port=8082`, `messaging_platform=telegram`, `telegram_users={configured: true, allowed_count: 1}` (bez ID); `nvidia_nim` `configured: true, referenced: true`; `model_routing.model = nvidia_nim/nvidia/nemotron-3-ultra-550b-a55b`; `model_discovery.providers.nvidia_nim.state = ready`. |
| 7 | NVIDIA NIM | `POST http://127.0.0.1:8082/v1/messages` (`model=claude-sonnet-4-5`) → **HTTP 200**, treść `FCC-NIM-OK`. Log: `MODEL MAPPING: 'claude-sonnet-4-5' -> 'nvidia/nemotron-3-ultra-550b-a55b'` + `POST https://integrate.api.nvidia.com/v1/chat/completions "HTTP/1.1 200 OK"`. |
| 8 | Telegram + admin | Log: `Telegram platform started (Bot API)`; powiadomienie startowe dostarczone (`messaging_managed_messages`: `out/startup`, message_id=5); wiadomość wchodząca (`in/prompt`) obsłużona do `completed`; 52 edycje statusu w UI. Panel admina: `403 "Admin UI is local-only"` dla nie-lokalnego `Host`/`Origin`, `ConnectionRefusedError` z adresu nie-pętlowego. |

### Wynik z 2026-12-15 (przebieg po restarcie sandboxa + naprawa routingu)

| # | Krok | Wynik rzeczywisty |
| --- | --- | --- |
| 1 | Środowisko | Sandbox po restarcie: `/tmp/fcc-venv` i `~/.fcc` **nie istniały** → przebudowano oba (`uv python install 3.14.10`, `uv sync --locked` do `/tmp/fcc-venv`, `ManagedConfigStore.initialize()` + `commit()` dla `~/.fcc/.env`). |
| 2 | Konfiguracja | `~/.fcc/.env` odtworzony z `/home/user/.env` (9 kluczy) + `HOST=127.0.0.1`, `PORT=8082`, `FCC_OPEN_BROWSER=false`. **`/home/user/.env` nietknięty** — jego `PORT=3000` należy do preview ProductOS. |
| 3 | Bind | `env HOST=127.0.0.1 PORT=8082 fcc-server --auto-started`. `/proc/net/tcp`: FCC tylko na `127.0.0.1:8082`; `0.0.0.0:3000` to preview, nie FCC. |
| 4 | Admin | `GET /admin` → **200**; `Host: evil.example.com` → **403**; `Origin: http://evil.example.com` → **403**. |
| 5 | `fcc-doctor` | `errors: []`; `runtime.host=127.0.0.1`, `runtime.port=8082`, `messaging_platform=telegram`; `nvidia_nim` `configured: true, referenced: true`; `model_routing.model = nvidia_nim/nvidia/nemotron-3-ultra-550b-a55b`. |
| 6 | Proxy → NIM | `POST http://127.0.0.1:8082/v1/messages` (`model=fable`) → **HTTP 200**, treść `PROXY-ROUTE-OK`. Log: `provider.attempt.resolved {"provider": "nvidia_nim", "outcome": "accepted"}`. |
| 7 | **Messaging → proxy** | Realny `build_managed_claude_invocation()` + realny `claude` → **HTTP 200**, `result: MANAGED-ROUTE-OK`; log proxy: `provider.attempt.resolved provider=nvidia_nim`, `request.completed provider_id=nvidia_nim status_code=200 outcome=success`. |
| 8 | Kontrola A/B | Bez `--settings` to samo żądanie poszło na obcy endpoint (`Bearer foreign-token`), a log proxy **delta 0**. |
| 9 | Telegram | **Działa.** Token bota musiał zostać wydany ponownie (@BotFather `/revoke`) — stary zwracał `401 "Unauthorized"` na każdej metodzie Bot API. Po podmianie: `Telegram platform started (Bot API)`, 3 realne wiadomości (`message_id` 9–11) → `settings override neutralized` przy każdej → `provider.attempt.resolved provider=nvidia_nim` → HTTP 200 → `turn.completed`. |

### Ustalenia dodatkowe (warte zapamiętania)

- **NVIDIA NIM nie udostępnia `/v1/messages`.** Hostowany katalog NIM (`GET /v1/models`,
  34 pozycje) nie ma modelu obsługiwanego przez `/v1/messages` — wszystkie 19
  przetestowanych modeli chatowych zwracają `404 {"error":{"message":"model not found"}}`.
  FCC radzi sobie, tłumacząc `/v1/messages` na `/v1/chat/completions`
  (`providers/nvidia_nim` + `providers/openai_chat`). Bezpośredni
  `POST .../v1/chat/completions` działa (HTTP 200).
- **Telegram: `Bad Request: chat not found`** przy pierwszym starcie — bot nie może
  napisać do czatu, dopóki użytkownik nie wyśle do niego `/start`. Po tym zdarzeniu
  powiadomienie startowe idzie normalnie.
- **Pętla admina (`api/admin_security.py::require_loopback_admin`) działa na trzech
  warstwach**: adres klienta (peer), nagłówek `Host`, nagłówek `Origin` — każdy
  nie-lokalny odrzuca 403. Bind `127.0.0.1` zamyka sprawę na poziomie gniazda.
- `fcc-doctor` odczytuje konfigurację z `~/.fcc/.env` **i z env procesu** — uruchomiony
  z ambient `PORT=80/HOST=::` raportuje `runtime.port=80`, `runtime.host="::"`,
  mimo że serwer nasłuchuje na 8082. Uruchamiaj `fcc-doctor` z tym samym env co serwer.
- **Token bota Telegram może być nieaktualny albo unieważniony.** Po restarcie
  sandboxa token z `/home/user/.env` zwraca `401` z `getMe` → platforma nie
  startuje (`InvalidToken`). Rozróżnij dwa warianty: `"Unauthorized: invalid
  token specified"` = token nieznany, `"Unauthorized"` = token znany, ale dostęp
  zablokowany (trzeba wydać nowy w @BotFather). Odróżnij to od problemu
  routingu: `401` od Bot API to credential, brak `provider.attempt.resolved` w
  logu proxy to routing.

## Pułapka routingu: `settings.json` bije env FCC (2026-12-15)

**Objaw:** serwer FCC jest skonfigurowany na NVIDIA NIM (`fcc-doctor` →
`model_routing.model = nvidia_nim/nvidia/nemotron-3-ultra-550b-a55b`, proxy na
`127.0.0.1:8082`), a mimo to zapytania z Telegram odpowiada **MiniMax**
(`MiniMax-M3.1-Flash` w transkryptach sesji).

**Przyczyna:** Claude Code nakłada blok `env` z plików `settings.json` **na**
`env` procesu. `/root/.claude/settings.json` (env platformy ProductOS) zawiera
`ANTHROPIC_BASE_URL=https://api.minimax.io/anthropic` + `ANTHROPIC_MODEL=MiniMax-M3`,
więc nadpisuje `ANTHROPIC_BASE_URL=http://127.0.0.1:8082`, który FCC wstrzykuje
do procesu Claude Code. Ruch modelu omija proxy.

**Potwierdzenie (test A/B):** proces z `ANTHROPIC_BASE_URL=http://127.0.0.1:8082`
i `--settings` wskazującym na mock `:8098` → mock zobaczył request, proxy FCC
**nie**. Zatem `--settings` bije `~/.claude/settings.json`.

**Metoda weryfikacji (nie ufaj nazwie modelu):** `~/.fcc/logs/server.log` —
zdarzenia `provider.attempt.started` / `provider.attempt.resolved` z polami
`provider` i `model`. Brak takiego zdarzenia w oknie zapytania = zapytanie
ominęło proxy.

**Obejścia (przetestowane, wszystkie kończą się `provider: nvidia_nim`):**

1. `--settings` z podanym `env` — jawnie podany dokument bije
   `~/.claude/settings.json`. Przyjmuje **plik** albo **JSON-a w linii**;
   implementacja używa pliku, bo JSON w `argv` upublicznia token w `ps`.
2. `CLAUDE_CONFIG_DIR=<katalog bez settings.json>` — izolacja od ustawień globalnych.
3. Wrapper `claude` w `PATH`, doklejający `--settings` do argv.

**Luka w zabezpieczeniach (naprawiona 2026-12-15, patrz niżej):**
`_bypassing_settings()` blokowała uruchomienie, gdy plik settings ustawia
`ANTHROPIC_*` — ale **tylko** dla CLI `fcc-claude`. Ścieżka messaging
(`src/free_claude_code/cli/managed/claude.py`) tego strażnika nie wywoływała,
więc sesje z Telegrama omijały proxy i trafiały do providera z
`settings.json`.

## Naprawa: neutralizacja nadpisania na ścieżce messaging (2026-12-15)

**Mechanizm.** Claude Code nakłada blok `env` z plików `settings.json` na
`env` procesu, a `--settings <plik>` ma wyższy priorytet niż pliki, które czyta
sam. Sprawdzone empirycznie na Claude Code 2.1.347 (patrz tabela semantyki
poniżej). Dlatego ścieżka messaging **nie może** odmówić obsługi tury (nie ma
terminala do zgłoszenia błędu) — musi nadpisanie zneutralizować.

**Implementacja.**

| Element | Gdzie |
| --- | --- |
| Moduł współdzielony | `src/free_claude_code/harnesses/claude_settings.py` |
| Wykrywanie nadpisania | `bypassing_settings()`, `routes_requests()` |
| Neutralizacja | `build_settings_override()`, `proxy_override_env()` |
| Ścieżka CLI | `src/free_claude_code/cli/launchers/claude.py` — **nadal twarde odmówienie** (`LaunchError`) |
| Ścieżka messaging | `src/free_claude_code/cli/managed/claude.py::build_managed_claude_invocation` — neutralizuje i loguje |
| Plik override | `~/.fcc/tmp/managed/claude-session-<sha256(url)[:16]>.json` (0600, katalog 0700) |

**Co robi neutralizacja.** Dla każdego klucza `env`, który kieruje ruch poza
proxy, `--settings` ustawia wartość bezpieczną:

| Klucz | Wartość w dokumencie override |
| --- | --- |
| `ANTHROPIC_BASE_URL` | URL proxy (`http://127.0.0.1:8082`) |
| `ANTHROPIC_AUTH_TOKEN` | token proxy |
| `ANTHROPIC_MODEL`, `ANTHROPIC_SMALL_FAST_MODEL`, `ANTHROPIC_DEFAULT_*_MODEL` | tier modelu (`fable`) |
| `ANTHROPIC_API_KEY`, `CLAUDE_CODE_USE_*` (przełączniki providera) | `""` (pusta = „nieustawione") |

**Bezpieczeństwo.** Token proxy trafia **wyłącznie** do pliku override (0600),
nigdy do `argv` (widoczny w `ps`) ani do logów. Plik `/root/.claude/settings.json`
**nigdy nie jest zapisywany** — neutralizacja działa wyłącznie przez `--settings`.
Sekcje `hooks` i `mcpServers` z pliku globalnego są przenoszone do dokumentu
override, więc użytkownik nie traci hooków ani serwerów MCP.

**Logowanie (głośne, bez sekretów).** `WARNING` w
`free_claude_code.cli.managed.claude` — lista plików źródłowych, lista kluczy
i ścieżka dokumentu override; **bez wartości**. Równolegle zdarzenie śledzące
`claude_cli.settings.override` (stage `claude_cli`).

**Semantyka Claude Code 2.1.347 (zmierzone, nie zgadywane).**

| Zachowanie | Wynik |
| --- | --- |
| `--settings <plik>` vs. globalny `settings.json` | plik wygrywa (`env` per klucz) |
| `--settings` a `hooks` z pliku globalnego | **merge** — hook globalny nadal działa |
| Ten sam `hooks`/`mcpServers` w obu plikach | **jedno** wykonanie (brak duplikatu) |
| `CLAUDE_CODE_USE_BEDROCK: ""` | przełącznik wyłączony (pusta wartość = „nieustawione") |
| `ANTHROPIC_API_KEY: ""` + `ANTHROPIC_AUTH_TOKEN` | nagłówek `Bearer <token proxy>`, bez `x-api-key` |

**Weryfikacja e2e (2026-12-15, sandbox po restarcie).**

1. Przebudowano `/tmp/fcc-venv` (CPython 3.14.10 przez `uv`) i `~/.fcc/.env`
   (`HOST=127.0.0.1`, `PORT=8082`); `/home/user/.env` **nie był zmieniany**
   (port 3000 zajmuje preview ProductOS).
2. Serwer: `env HOST=127.0.0.1 PORT=8082 fcc-server --auto-started` → nasłuch
   wyłącznie na `127.0.0.1:8082`; `/admin` → 200, a `Host`/`Origin` spoza
   pętli zwrotnej → 403.
3. `fcc-doctor` → `errors: []`, `model_routing.model =
   nvidia_nim/nvidia/nemotron-3-ultra-550b-a55b`, `nvidia_nim` configured.
4. **Ścieżka messaging (prawdziwy kod produkcyjny):** wywołanie
   `build_managed_claude_invocation()` z realnym `os.environ` (globalny
   `/root/.claude/settings.json` kieruje do MiniMax) → argv zawiera
   `--settings /root/.fcc/tmp/managed/claude-session-….json`, token **nie**
   jest w argv, hook `PreToolUse` z pliku globalnego jest przeniesiony do
   override. Uruchomienie realnym `claude` → odpowiedź `MANAGED-ROUTE-OK`.
5. **Log proxy (`~/.fcc/logs/server.log`):**
   `provider.attempt.resolved {"provider": "nvidia_nim", "model":
   "nvidia/nemotron-3-ultra-550b-a55b", "outcome": "accepted"}` oraz
   `request.completed {"provider_id": "nvidia_nim", "status_code": 200,
   "outcome": "success"}`.
6. **Kontrola negatywna (A/B):** ten sam managed invocation **bez** `--settings`
   (tymczasowy `CLAUDE_CONFIG_DIR` wskazujący na lokalny mock) → żądanie poszło
   na obcy endpoint z `Authorization: Bearer foreign-token`, a **log proxy nie
   urosł ani o jedną linię** (delta 0). To dowodzi, że samo `--settings`
   zamyka lukę, a nie przypadek.

> **Struktura logu proxy.** Plik `~/.fcc/logs/server.log` to JSON-lines, ale
> ładunek zdarzenia siedzi w `record.extra.trace_payload` (nie w rekordzie
> głównym). Zdarzenie `request.completed` ma z kolei `provider_id`/`model`
> bezpośrednio w `record.extra`.
>
> ⚠️ **Log jest rotowany przy każdym starcie serwera.** `server.log` jest
> obcinany, a poprzednia wersja zostaje jako
> `server.<YYYY-MM-DD>_<HH-MM-SS>_<pid>.log` w `~/.fcc/logs/`. Dowód z okresu
> sprzed ostatniego restartu leży w pliku zrotowanym — przy weryfikacji
> sprawdź oba.

**Uwaga o pierwszym żądaniu.** Pierwsze żądanie Claude Code bywa odrzucane
przez FCC kodem `mid_conversation_system_not_supported` (HTTP 400,
`failure_reason: invalid_request`) — to **celowe** zachowanie FCC
(`api/inline_system_turns.py`), na które Claude Code reaguje ponowieniem bez
sekwencji `system` w `messages`. Drugie żądanie przechodzi. To nie jest
regresja routingu: w logu widać wtedy `provider.attempt.resolved` z
`nvidia_nim`.

**Platforma Telegram — token i pełny przebieg e2e (2026-12-15).** Bot token
z `/home/user/.env` wymagał **ponownego wydania** przez właściciela bota
(@BotFather `/revoke`): stary token zwracał `401 {"ok":false,"description":
"Unauthorized"}` z **każdej** metody API Botów, a egress był zdrowy
(`GET https://api.telegram.org/` zwraca stronę dokumentacji).

Rozróżnienie dwóch rodzajów 401 (ważne przy diagnozie):

| Opis z API Botów | Znaczenie |
| --- | --- |
| `Unauthorized: invalid token specified` | token nie istnieje — Bot API nie zna go wcale |
| `Unauthorized` | token jest rozpoznany, ale dostęp jest **zablokowany** → trzeba wydać nowy w @BotFather |

Po podmianie tokenu (`getMe` → `ok: true`, bot `@Jakub0rionAI_bot`) platforma
wstała i obsłużyła **realne wiadomości** z Telegrama. Oś czasu z
`~/.fcc/logs/server.log`:

```
10:31:50  PLATFORM    Telegram platform started (Bot API)
10:31:51  TG-IN       chat_id=5007505869 message_id=9
10:31:52  OVERRIDE    settings override neutralized
10:31:52  TG-IN       chat_id=5007505869 message_id=10
10:31:53  OVERRIDE    settings override neutralized
10:31:53  TG-IN       chat_id=5007505869 message_id=11
10:31:54  OVERRIDE    settings override neutralized
10:32:04  RESOLVED    provider=nvidia_nim
10:32:11  PROXY-200   provider=nvidia_nim
10:32:19  RESOLVED    provider=nvidia_nim
10:32:21  PROXY-200   provider=nvidia_nim
```

Każda wiadomość z Telegrama → nadpisanie zneutralizowane → żądanie przez proxy
FCC → `provider.attempt.resolved provider=nvidia_nim` → HTTP 200 → `turn.completed`
(odpowiedź dostarczona). To jest pełna weryfikacja e2e: **Telegram → Claude
Code → FCC proxy → NVIDIA NIM**.

## Koszt kredytów ProductOS (2026-12-15)

Zapytania modelowe **nie** kosztują kredytów. Pomiar: pojedynczy bezpośredni
request do NIM oraz pojedynczy przebieg CLI — saldo bez zmian (131 dostępnych /
69 użytych). Wzrost kredytów pochodzi z kategorii `Sandbox time` (czas pracy
sandboxu) i `Agent runs` (przebiegi agenta ProductOS). Naliczanie jest
**asynchroniczne** — stan pojawia się z opóźnieniem rzędu minut, więc nie
wnioskuj o koszcie zapytania z salda od razu po nim.

## Przebieg weryfikacji live (2026-12-15, 11:14–11:25 UTC)

Stan środowiska: `/tmp/fcc-venv` i `~/.fcc` **obecne** → przebudowa nie była
potrzebna. Serwer zatrzymany i uruchomiony ponownie w formie
`env HOST=127.0.0.1 PORT=8082 fcc-server --auto-started` (ambient `HOST=::`,
`PORT=80` obecne — forma jawna jest obowiązkowa).

| # | Polecenie | Oczekiwany | Wynik |
| --- | --- | --- | --- |
| 1 | `curl -s -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8082/admin` | 200 | **200** |
| 2 | `curl … -H 'Host: evil.example.com' http://127.0.0.1:8082/admin` | 403 | **403** |
| 3 | `curl … -H 'Origin: http://evil.example.com' http://127.0.0.1:8082/admin` | 403 | **403** |
| 4 | `/proc/net/tcp` + mapa inode→PID | tylko `127.0.0.1:8082` | **127.0.0.1:8082** (pid FCC); `0.0.0.0:3000` = preview, `:8080` = `sandbox-api`, `:9223`/`:53183` = przeglądarka |
| 5 | `env HOST=127.0.0.1 PORT=8082 fcc-doctor` | `errors: []` | **`errors: []`**, `host=127.0.0.1`, `port=8082`, `telegram_users={configured: true, allowed_count: 1}`, `nvidia_nim` configured+referenced |
| 6 | `POST http://127.0.0.1:8082/v1/messages` (`model=fable`) | 200 | **200** |
| 7 | log proxy | `provider.attempt.resolved` → `nvidia_nim` | **potwierdzone** (patrz niżej) |
| 8 | platforma Telegram | started | **started** 11:14:52 (`Telegram platform started (Bot API)`) |
| 9 | tura messaging | nadpisanie zneutralizowane | **potwierdzone** 10:47:27–10:47:28 (tura `message_id=23`) |

**Dowód routingu z logu proxy** (okno 11:15:28, `server.log`):

```
11:15:28.147  MODEL MAPPING: 'fable' -> 'nvidia/nemotron-3-ultra-550b-a55b'
11:15:28.152  provider.attempt.started    provider=nvidia_nim model=nvidia/nemotron-3-ultra-550b-a55b
11:15:28.177  connect_tcp.started          host='integrate.api.nvidia.com' port=443
11:15:28.462  HTTP Request: POST https://integrate.api.nvidia.com/v1/chat/completions "HTTP/1.1 200 OK"
11:15:28.644  provider.attempt.resolved    provider=nvidia_nim outcome=accepted
11:15:29.272  request.completed            provider_id=nvidia_nim status=200 outcome=success
```

**Tura messaging (realne wiadomości Telegram, `server.log`):**

```
10:47:27.580  TELEGRAM_MSG: chat_id=5007505869 message_id=23
10:47:28.122  WARNING  Managed Claude session: … would send requests past the FCC proxy;
              overriding them for this session. sources=/root/.claude/settings.json:
              ANTHROPIC_BASE_URL, ANTHROPIC_MODEL, ANTHROPIC_AUTH_TOKEN
10:47:37.088  provider.attempt.resolved    provider=nvidia_nim model=nvidia/nemotron-3-ultra-550b-a55b
10:47:47.052  request.completed            provider_id=nvidia_nim status=200 outcome=success
              (kolejne provider.attempt.resolved / request.completed = kolejne kroki zadania, każdy na nvidia_nim)
```

Wcześniejsze tury (`message_id` 9, 10, 11, 19, 21) leżą w pliku zrotowanym
`server.2026-12-15_10-40-58_404450.log`.

**Testy.** `ruff format --check` → `994 files already formatted`; `ruff check` →
`All checks passed!`; `pyrefly check --python-interpreter-path
/tmp/fcc-venv/bin/python` → `0 diagnostics`; `pytest` → **11922 passed, 6 failed,
18 skipped**.

Sześć porażek to **pre-existing** — identyczne na czystym upstreamie `2c16a8b`
sprawdzonym w odseparowanym worktree: `test_admin.py`
(`test_admin_ignores_retired_request_settings_and_preserves_saved_values` ×2,
`test_pending_restart_survives_later_apply` ×2),
`tests/runtime/test_configuration.py::test_reads_are_fresh_read_only_snapshots`,
`tests/config/test_admin_api_keys.py::test_commit_rejects_other_prepared_write_and_preserves_newer_settings`.
Nie naprawiane — zgodnie z ustaleniem.

**Siódmy porażek, który się pojawił i został naprawiony (2026-12-15).**
`tests/scripts/test_ci_scripts.py::test_ci_sh_suppression_only_does_not_require_uv`
padł, bo `scripts/ci.sh --only suppressions` przeszukuje **cały working tree**,
a w katalogu repozytorium leżał cache obcego narzędzia:
`.codex/plugins/cache/openai-curated-remote/**` (utworzony o 10:46 przez sesję
Codex CLI uruchomioną w `/home/user`; wykluczony z gita przez
`.git/info/exclude`, ale nie z grepa). Skrypt CI skanował cudzy kod
vendored i zgłaszał fałszywe naruszenie. Naprawa: wykluczenie `.codex`,
`node_modules` i `.next` ze skanu w `scripts/ci.sh` i `scripts/ci.ps1`
(gitowna część repozytorium — `src/`, `tests/`, `scripts/`, `e2e/`, `smoke/` —
miała 0 trafień przed i po zmianie). Weryfikacja, że strażnik nadal działa:
posadzony `# type: ignore` w źródle repo daje `exit=1` i wypisuje linię, po
usunięciu `exit=0`.
