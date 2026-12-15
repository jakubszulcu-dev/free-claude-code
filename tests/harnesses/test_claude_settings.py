import json
import os
from pathlib import Path

import pytest

from free_claude_code.core.json_types import json_object
from free_claude_code.harnesses import claude_settings
from free_claude_code.harnesses.claude_settings import (
    build_settings_document,
    build_settings_override,
    bypassing_settings,
    proxy_override_env,
    read_settings,
    routes_requests,
    settings_sources,
    write_settings_document,
)
from tests.wire_payload import decode_object

GLOBAL_SETTINGS = {
    "env": {
        "ANTHROPIC_BASE_URL": "https://api.example.invalid/anthropic",
        "ANTHROPIC_AUTH_TOKEN": "foreign-token",
        "ANTHROPIC_MODEL": "ForeignModel",
        "CLAUDE_CODE_USE_BEDROCK": "1",
        "API_TIMEOUT_MS": "1000",
    },
    "hooks": {
        "UserPromptSubmit": [{"hooks": [{"type": "command", "command": "true"}]}]
    },
    "mcpServers": {"probe": {"command": "/bin/echo"}},
}


def _write_settings(path: Path, document: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document), encoding="utf-8")


def test_routes_requests_covers_provider_keys_only() -> None:
    assert routes_requests("ANTHROPIC_BASE_URL")
    assert routes_requests("anthropic_model")
    assert routes_requests("CLAUDE_CODE_USE_BEDROCK")
    assert routes_requests("CLAUDE_CODE_USE_VERTEX")
    assert not routes_requests("API_TIMEOUT_MS")
    assert not routes_requests("MAX_THINKING_TOKENS")
    assert not routes_requests("CLAUDE_CODE_MCP_AUTO_BACKGROUND_MS")


def test_bypassing_settings_reports_global_file_and_routing_keys(
    tmp_path: Path,
) -> None:
    config = tmp_path / "config"
    _write_settings(config / "settings.json", GLOBAL_SETTINGS)

    found = bypassing_settings({"CLAUDE_CONFIG_DIR": str(config)})

    assert found == [
        f"{config / 'settings.json'}: "
        "ANTHROPIC_BASE_URL, ANTHROPIC_AUTH_TOKEN, ANTHROPIC_MODEL, "
        "CLAUDE_CODE_USE_BEDROCK"
    ]


def test_bypassing_settings_ignores_non_routing_keys(tmp_path: Path) -> None:
    config = tmp_path / "config"
    _write_settings(
        config / "settings.json",
        {"env": {"API_TIMEOUT_MS": "1000", "CLAUDE_CODE_USE_POWERSHELL_TOOL": "1"}},
    )

    assert bypassing_settings({"CLAUDE_CONFIG_DIR": str(config)}) == []


def test_bypassing_settings_ignores_missing_and_invalid_files(tmp_path: Path) -> None:
    config = tmp_path / "config"
    config.mkdir(parents=True)
    (config / "settings.json").write_text("{", encoding="utf-8")

    assert bypassing_settings({"CLAUDE_CONFIG_DIR": str(config)}) == []


def test_bypassing_settings_scans_project_settings(tmp_path: Path) -> None:
    config = tmp_path / "config"
    project = tmp_path / "project"
    _write_settings(project / ".claude" / "settings.json", GLOBAL_SETTINGS)

    found = bypassing_settings({"CLAUDE_CONFIG_DIR": str(config)}, project_root=project)

    assert found == [
        f"{project / '.claude' / 'settings.json'}: "
        "ANTHROPIC_BASE_URL, ANTHROPIC_AUTH_TOKEN, ANTHROPIC_MODEL, "
        "CLAUDE_CODE_USE_BEDROCK"
    ]


def test_read_settings_returns_none_for_non_object_documents(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text('["not", "settings"]', encoding="utf-8")

    assert read_settings(path) is None


def test_proxy_override_env_pins_proxy_values_and_blanks_the_rest() -> None:
    overrides = proxy_override_env(
        [
            "ANTHROPIC_BASE_URL",
            "ANTHROPIC_AUTH_TOKEN",
            "ANTHROPIC_MODEL",
            "ANTHROPIC_API_KEY",
            "ANTHROPIC_SMALL_FAST_MODEL",
            "CLAUDE_CODE_USE_BEDROCK",
        ],
        proxy_root_url="http://127.0.0.1:8082",
        auth_token="fcc-token",
        model="fable",
    )

    assert overrides == {
        "ANTHROPIC_BASE_URL": "http://127.0.0.1:8082",
        "ANTHROPIC_AUTH_TOKEN": "fcc-token",
        "ANTHROPIC_MODEL": "fable",
        "ANTHROPIC_SMALL_FAST_MODEL": "fable",
        "ANTHROPIC_API_KEY": "",
        "CLAUDE_CODE_USE_BEDROCK": "",
    }


def test_build_settings_document_preserves_hooks_and_mcp_servers() -> None:
    document = build_settings_document(
        overrides={"ANTHROPIC_BASE_URL": "http://127.0.0.1:8082"},
        global_document=GLOBAL_SETTINGS,
    )

    assert document["env"] == {"ANTHROPIC_BASE_URL": "http://127.0.0.1:8082"}
    assert document["hooks"] == GLOBAL_SETTINGS["hooks"]
    assert document["mcpServers"] == GLOBAL_SETTINGS["mcpServers"]


def test_build_settings_document_omits_absent_sections() -> None:
    document = build_settings_document(
        overrides={"ANTHROPIC_BASE_URL": "http://127.0.0.1:8082"},
        global_document={"env": {}},
    )

    assert document == {"env": {"ANTHROPIC_BASE_URL": "http://127.0.0.1:8082"}}


def test_write_settings_document_is_private_to_its_owner(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "settings.json"

    written = write_settings_document(path, {"env": {"ANTHROPIC_AUTH_TOKEN": "secret"}})

    assert written == path
    assert json.loads(path.read_text(encoding="utf-8")) == {
        "env": {"ANTHROPIC_AUTH_TOKEN": "secret"}
    }
    if os.name != "nt":
        assert path.stat().st_mode & 0o777 == 0o600
        assert path.parent.stat().st_mode & 0o777 == 0o700


def test_build_settings_override_returns_none_without_routing_settings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = tmp_path / "config"
    _write_settings(config / "settings.json", {"env": {"API_TIMEOUT_MS": "1000"}})

    override = build_settings_override(
        base_env={"CLAUDE_CONFIG_DIR": str(config)},
        project_root=tmp_path / "project",
        proxy_root_url="http://127.0.0.1:8082",
        auth_token="fcc-token",
        model="fable",
    )

    assert override is None


def test_build_settings_override_pins_proxy_and_keeps_hooks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = tmp_path / "config"
    _write_settings(config / "settings.json", GLOBAL_SETTINGS)
    target = tmp_path / "written" / "settings.json"

    def settings_path(_proxy_root_url: str, _project_root: Path) -> Path:
        return target

    monkeypatch.setattr(
        claude_settings,
        "settings_document_path",
        settings_path,
    )

    override = build_settings_override(
        base_env={"CLAUDE_CONFIG_DIR": str(config)},
        project_root=tmp_path / "project",
        proxy_root_url="http://127.0.0.1:8082",
        auth_token="fcc-token",
        model="fable",
    )

    assert override is not None
    assert override.path == target
    assert override.keys == (
        "ANTHROPIC_BASE_URL",
        "ANTHROPIC_AUTH_TOKEN",
        "ANTHROPIC_MODEL",
        "CLAUDE_CODE_USE_BEDROCK",
    )
    document = decode_object(target.read_text(encoding="utf-8"))
    assert document["env"] == {
        "ANTHROPIC_BASE_URL": "http://127.0.0.1:8082",
        "ANTHROPIC_AUTH_TOKEN": "fcc-token",
        "ANTHROPIC_MODEL": "fable",
        "CLAUDE_CODE_USE_BEDROCK": "",
    }
    assert document["hooks"] == GLOBAL_SETTINGS["hooks"]
    assert document["mcpServers"] == GLOBAL_SETTINGS["mcpServers"]


def test_build_settings_override_never_edits_the_global_settings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = tmp_path / "config"
    path = config / "settings.json"
    _write_settings(path, GLOBAL_SETTINGS)
    before = path.read_bytes()

    def settings_path(_proxy_root_url: str, _project_root: Path) -> Path:
        return tmp_path / "written" / "settings.json"

    monkeypatch.setattr(
        claude_settings,
        "settings_document_path",
        settings_path,
    )

    build_settings_override(
        base_env={"CLAUDE_CONFIG_DIR": str(config)},
        project_root=tmp_path / "project",
        proxy_root_url="http://127.0.0.1:8082",
        auth_token="fcc-token",
        model="fable",
    )

    assert path.read_bytes() == before


def test_build_settings_override_covers_project_settings_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = tmp_path / "config"
    project = tmp_path / "project"
    _write_settings(project / ".claude" / "settings.local.json", GLOBAL_SETTINGS)

    def settings_path(_proxy_root_url: str, _project_root: Path) -> Path:
        return tmp_path / "written" / "settings.json"

    monkeypatch.setattr(
        claude_settings,
        "settings_document_path",
        settings_path,
    )

    override = build_settings_override(
        base_env={"CLAUDE_CONFIG_DIR": str(config)},
        project_root=project,
        proxy_root_url="http://127.0.0.1:8082",
        auth_token="fcc-token",
        model="fable",
    )

    assert override is not None
    assert override.sources == (
        f"{project / '.claude' / 'settings.local.json'}: "
        "ANTHROPIC_BASE_URL, ANTHROPIC_AUTH_TOKEN, ANTHROPIC_MODEL, "
        "CLAUDE_CODE_USE_BEDROCK",
    )
    document = decode_object(override.path.read_text(encoding="utf-8"))
    env = json_object(document["env"])
    assert env["ANTHROPIC_BASE_URL"] == "http://127.0.0.1:8082"


def test_settings_sources_keeps_readable_documents_only(tmp_path: Path) -> None:
    config = tmp_path / "config"
    config.mkdir(parents=True)
    (config / "settings.json").write_text("{", encoding="utf-8")
    project = tmp_path / "project"
    _write_settings(project / ".claude" / "settings.json", GLOBAL_SETTINGS)

    sources = settings_sources({"CLAUDE_CONFIG_DIR": str(config)}, project_root=project)

    assert [source.path for source in sources] == [
        project / ".claude" / "settings.json"
    ]
    assert sources[0].routing_keys == (
        "ANTHROPIC_BASE_URL",
        "ANTHROPIC_AUTH_TOKEN",
        "ANTHROPIC_MODEL",
        "CLAUDE_CODE_USE_BEDROCK",
    )


def test_settings_document_path_separates_workspaces(tmp_path: Path) -> None:
    first = claude_settings.settings_document_path(
        "http://127.0.0.1:8082", tmp_path / "workspace-a"
    )
    second = claude_settings.settings_document_path(
        "http://127.0.0.1:8082", tmp_path / "workspace-b"
    )
    other_proxy = claude_settings.settings_document_path(
        "http://127.0.0.1:9090", tmp_path / "workspace-a"
    )

    assert first != second
    assert first != other_proxy
    assert first.name.startswith("claude-session-")
    assert first.suffix == ".json"
