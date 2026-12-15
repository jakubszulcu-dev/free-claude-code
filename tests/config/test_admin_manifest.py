"""The Admin manifest exposes the Telegram allow-list as a multi-user field."""

from free_claude_code.config.admin.manifest import FIELD_BY_KEY
from free_claude_code.config.loader import settings_from_env
from free_claude_code.config.settings import settings_env_keys


def test_telegram_allow_list_field_describes_several_user_ids() -> None:
    field = FIELD_BY_KEY["ALLOWED_TELEGRAM_USER_ID"]

    assert field.label == "Allowed Telegram User IDs"
    assert field.section_id == "messaging"
    assert field.session_sensitive is True
    assert field.secret is False
    assert "comma-separated" in field.description.lower()
    assert "123456789,987654321" in field.description
    assert field.settings_backed is True
    assert "ALLOWED_TELEGRAM_USER_ID" in settings_env_keys()


def test_settings_read_one_env_key_holding_several_user_ids() -> None:
    settings = settings_from_env({"ALLOWED_TELEGRAM_USER_ID": "123456789,987654321"})

    assert settings.allowed_telegram_user_ids == "123456789,987654321"


def test_settings_keep_a_single_user_id_working() -> None:
    settings = settings_from_env({"ALLOWED_TELEGRAM_USER_ID": "123456789"})

    assert settings.allowed_telegram_user_ids == "123456789"


def test_unset_allow_list_stays_unset() -> None:
    settings = settings_from_env({})

    assert settings.allowed_telegram_user_ids is None
