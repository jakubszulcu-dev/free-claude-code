"""Claude Code settings-file policy shared by FCC client surfaces.

Claude Code merges the ``env`` block of every settings file it reads over the
process environment, so a settings file that names another provider sends
requests past the FCC proxy without touching the process environment.

The CLI launcher refuses to start when it finds such a file: the operator is
sitting at a terminal and can fix it. The messaging path has no terminal to
report to, so it neutralizes the override instead — it writes an explicit
``--settings`` document that Claude Code merges over the settings files it
reads on its own. That document pins the session back to the proxy and carries
the global hooks and MCP servers forward, and the global file itself is never
edited.
"""

import hashlib
import json
import os
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from free_claude_code.config.paths import managed_settings_dir_path
from free_claude_code.core.json_types import JsonObject, JsonValue
from free_claude_code.harnesses.config_file import atomic_write_text, decode_json

# Claude applies settings-file env over FCC's, so these send requests elsewhere.
PROVIDER_SWITCH_KEYS = frozenset(
    f"CLAUDE_CODE_USE_{name}"
    for name in (
        "BEDROCK",
        "VERTEX",
        "FOUNDRY",
        "ANTHROPIC_AWS",
        "ANTHROPIC_GOOGLE_CLOUD",
        "MANTLE",
        "GATEWAY",
    )
)

# Model pickers that would name a model the FCC proxy does not own.
MODEL_SELECTOR_KEYS = frozenset(
    {
        "ANTHROPIC_MODEL",
        "ANTHROPIC_SMALL_FAST_MODEL",
        "ANTHROPIC_DEFAULT_OPUS_MODEL",
        "ANTHROPIC_DEFAULT_SONNET_MODEL",
        "ANTHROPIC_DEFAULT_HAIKU_MODEL",
    }
)

# Sections of the global settings file that the user must not lose.
PRESERVED_SECTION_KEYS = ("hooks", "mcpServers")


@dataclass(frozen=True, slots=True)
class SettingsSource:
    """One settings file Claude Code reads for a session."""

    path: Path
    document: Mapping[str, JsonValue]
    routing_keys: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class SettingsOverride:
    """One private settings document that pins a session back to the proxy."""

    path: Path
    sources: tuple[str, ...]
    keys: tuple[str, ...]


def routes_requests(key: str) -> bool:
    """Report whether a settings-file env key sends requests away from FCC."""

    name = key.upper()
    return name.startswith("ANTHROPIC_") or name in PROVIDER_SWITCH_KEYS


def _config_dir(base_env: Mapping[str, str]) -> Path:
    """Return the directory Claude Code reads its user settings from."""

    return Path(base_env.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def global_settings_path(base_env: Mapping[str, str]) -> Path:
    """Return the user-scope settings file Claude Code merges first."""

    return _config_dir(base_env) / "settings.json"


def settings_paths(
    base_env: Mapping[str, str], *, project_root: Path | None = None
) -> tuple[Path, ...]:
    """Return the settings files Claude Code reads for one session."""

    project = project_root if project_root is not None else Path.cwd()
    return (
        global_settings_path(base_env),
        project / ".claude" / "settings.json",
        project / ".claude" / "settings.local.json",
    )


def read_settings(path: Path) -> Mapping[str, JsonValue] | None:
    """Read one settings document, ignoring a missing or invalid file."""

    try:
        document = decode_json(path.read_text(encoding="utf-8-sig"))
    except OSError, ValueError:
        return None  # Claude ignores a missing or invalid settings file too.
    if not isinstance(document, dict):
        return None
    return document


def routing_keys(document: Mapping[str, JsonValue]) -> list[str]:
    """Return the env keys of one settings document that route requests away."""

    env = document.get("env")
    if not isinstance(env, dict):
        return []
    return [key for key in env if routes_requests(key)]


def settings_sources(
    base_env: Mapping[str, str], *, project_root: Path | None = None
) -> tuple[SettingsSource, ...]:
    """Return the settings files Claude Code reads for one session."""

    sources: list[SettingsSource] = []
    for path in settings_paths(base_env, project_root=project_root):
        document = read_settings(path)
        if document is None:
            continue
        sources.append(
            SettingsSource(
                path=path, document=document, routing_keys=tuple(routing_keys(document))
            )
        )
    return tuple(sources)


def bypassing_settings(
    base_env: Mapping[str, str], *, project_root: Path | None = None
) -> list[str]:
    """List the settings files whose env block routes requests away from FCC."""

    return [
        f"{source.path}: {', '.join(source.routing_keys)}"
        for source in settings_sources(base_env, project_root=project_root)
        if source.routing_keys
    ]


def proxy_override_env(
    keys: Iterable[str],
    *,
    proxy_root_url: str,
    auth_token: str,
    model: str,
) -> dict[str, str]:
    """Build the env block that pulls an overridden session back to the proxy."""

    overrides: dict[str, str] = {}
    for key in keys:
        name = key.upper()
        if name == "ANTHROPIC_BASE_URL":
            overrides[key] = proxy_root_url
        elif name == "ANTHROPIC_AUTH_TOKEN":
            overrides[key] = auth_token
        elif name in MODEL_SELECTOR_KEYS:
            overrides[key] = model
        else:
            # An empty value reads as unset: no provider switch, no stale key.
            overrides[key] = ""
    return overrides


def build_settings_document(
    *,
    overrides: Mapping[str, str],
    global_document: Mapping[str, JsonValue] | None,
) -> JsonObject:
    """Build the session settings document Claude Code merges over its own."""

    document: JsonObject = {"env": dict(overrides)}
    if global_document is not None:
        for section in PRESERVED_SECTION_KEYS:
            value = global_document.get(section)
            if value is not None:
                document[section] = value
    return document


def settings_document_path(proxy_root_url: str, project_root: Path) -> Path:
    """Return the private path of one session's settings document.

    The document is per proxy *and* per project, because a project settings
    file adds its own keys to neutralize. One shared file would let a session
    in another workspace overwrite the neutralization a session still needs.
    """

    digest = hashlib.sha256(f"{proxy_root_url}\0{project_root}".encode()).hexdigest()[
        :16
    ]
    return managed_settings_dir_path() / f"claude-session-{digest}.json"


def write_settings_document(path: Path, document: Mapping[str, JsonValue]) -> Path:
    """Write one settings document that only its owner can read."""

    path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    if os.name != "nt":
        path.parent.chmod(0o700)
    payload = json.dumps(dict(document), ensure_ascii=True, indent=2)
    atomic_write_text(path, payload + "\n", private=True)
    return path


def build_settings_override(
    *,
    base_env: Mapping[str, str],
    project_root: Path,
    proxy_root_url: str,
    auth_token: str,
    model: str,
) -> SettingsOverride | None:
    """Pin a session back to the proxy when settings would route it elsewhere.

    Returns ``None`` when no settings file routes requests away, so a session
    that needs no override runs exactly as it would without FCC.
    """

    sources = settings_sources(base_env, project_root=project_root)
    keys = [key for source in sources for key in source.routing_keys]
    if not keys:
        return None
    global_path = global_settings_path(base_env)
    global_document = next(
        (source.document for source in sources if source.path == global_path), None
    )
    document = build_settings_document(
        overrides=proxy_override_env(
            keys,
            proxy_root_url=proxy_root_url,
            auth_token=auth_token,
            model=model,
        ),
        global_document=global_document,
    )
    path = write_settings_document(
        settings_document_path(proxy_root_url, project_root), document
    )
    return SettingsOverride(
        path=path,
        sources=tuple(
            f"{source.path}: {', '.join(source.routing_keys)}"
            for source in sources
            if source.routing_keys
        ),
        keys=tuple(dict.fromkeys(keys)),
    )
