"""Telegram allow-list parsing and inbound gating."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from free_claude_code.messaging.models import IncomingMessage
from free_claude_code.messaging.platforms.telegram import TelegramRuntime
from free_claude_code.messaging.platforms.telegram_inbound import (
    is_allowed_telegram_user,
    parse_allowed_user_ids,
    telegram_text_message_from_update,
    telegram_voice_request_from_update,
)


def _limiter_mock() -> MagicMock:
    limiter = MagicMock()
    limiter.start = MagicMock()
    limiter.shutdown = AsyncMock()
    return limiter


def _telegram_runtime(allowed_user_ids: str | None) -> TelegramRuntime:
    with patch(
        "free_claude_code.messaging.platforms.telegram.TELEGRAM_AVAILABLE", True
    ):
        return TelegramRuntime(
            "test_token",
            allowed_user_ids,
            limiter=_limiter_mock(),
            transcriber=None,
        )


def _text_update(user_id: int) -> MagicMock:
    update = MagicMock()
    update.message.text = "hello"
    update.message.message_id = 7
    update.message.reply_to_message = None
    update.effective_user.id = user_id
    update.effective_chat.id = 4242
    return update


def _voice_update(user_id: int) -> MagicMock:
    update = MagicMock()
    update.message.voice.mime_type = "audio/ogg"
    update.message.voice.file_id = "voice-file"
    update.message.message_id = 8
    update.message.reply_to_message = None
    update.effective_user.id = user_id
    update.effective_chat.id = 4242
    return update


class TestParseAllowedUserIds:
    """The env value is a comma-separated list of user IDs."""

    @pytest.mark.parametrize("raw", [None, "", "   "])
    def test_blank_configuration_allows_nobody(self, raw: str | None) -> None:
        assert parse_allowed_user_ids(raw) == ()

    def test_single_id_still_works(self) -> None:
        assert parse_allowed_user_ids("12345") == ("12345",)

    def test_comma_separated_ids(self) -> None:
        assert parse_allowed_user_ids("111,222,333") == ("111", "222", "333")

    def test_strips_whitespace_around_ids(self) -> None:
        assert parse_allowed_user_ids(" 111 , 222 ") == ("111", "222")

    def test_ignores_empty_parts(self) -> None:
        assert parse_allowed_user_ids("111,,222,") == ("111", "222")

    def test_keeps_configuration_order_and_drops_duplicates(self) -> None:
        assert parse_allowed_user_ids("222,111,222") == ("222", "111")


class TestIsAllowedTelegramUser:
    """Unknown senders stay blocked."""

    def test_empty_allow_list_blocks_everyone(self) -> None:
        assert is_allowed_telegram_user("111", ()) is False

    def test_listed_user_is_allowed(self) -> None:
        assert is_allowed_telegram_user("222", ("111", "222")) is True

    def test_unlisted_user_is_blocked(self) -> None:
        assert is_allowed_telegram_user("999", ("111", "222")) is False


class TestTextGating:
    """Text updates are gated on the configured users."""

    def test_listed_user_reaches_the_agent(self) -> None:
        incoming = telegram_text_message_from_update(
            _text_update(222),
            allowed_user_ids=("111", "222"),
            log_raw_messaging_content=False,
        )

        assert incoming is not None
        assert incoming.user_id == "222"
        assert incoming.text == "hello"

    def test_unlisted_user_is_blocked(self) -> None:
        incoming = telegram_text_message_from_update(
            _text_update(999),
            allowed_user_ids=("111", "222"),
            log_raw_messaging_content=False,
        )

        assert incoming is None

    def test_no_allow_list_blocks_everyone(self) -> None:
        incoming = telegram_text_message_from_update(
            _text_update(111),
            allowed_user_ids=(),
            log_raw_messaging_content=False,
        )

        assert incoming is None


class TestVoiceGating:
    """Voice updates are gated on the configured users."""

    def test_listed_user_gets_a_voice_request(self) -> None:
        request = telegram_voice_request_from_update(
            _voice_update(222),
            MagicMock(),
            allowed_user_ids=("111", "222"),
        )

        assert request is not None
        assert request.user_id == "222"

    def test_unlisted_user_gets_no_voice_request(self) -> None:
        request = telegram_voice_request_from_update(
            _voice_update(999),
            MagicMock(),
            allowed_user_ids=("111", "222"),
        )

        assert request is None

    def test_no_allow_list_blocks_everyone(self) -> None:
        request = telegram_voice_request_from_update(
            _voice_update(111),
            MagicMock(),
            allowed_user_ids=(),
        )

        assert request is None


class TestRuntimeAllowList:
    """The runtime holds the parsed list and gates every inbound path."""

    def test_runtime_parses_the_configured_list(self) -> None:
        runtime = _telegram_runtime("111,222")

        assert runtime.allowed_user_ids == ("111", "222")

    @pytest.mark.parametrize("raw", [None, "", "   "])
    def test_runtime_without_users_allows_nobody(self, raw: str | None) -> None:
        runtime = _telegram_runtime(raw)

        assert runtime.allowed_user_ids == ()

    @pytest.mark.asyncio
    async def test_listed_user_reaches_the_message_handler(self) -> None:
        runtime = _telegram_runtime("111,222")
        handler = AsyncMock()
        runtime.on_message(handler)

        await runtime._on_telegram_message(_text_update(222), MagicMock())

        handler.assert_awaited_once()
        assert handler.await_args is not None
        incoming: object = handler.await_args.args[0]
        assert isinstance(incoming, IncomingMessage)
        assert incoming.user_id == "222"

    @pytest.mark.asyncio
    async def test_unlisted_user_never_reaches_the_message_handler(self) -> None:
        runtime = _telegram_runtime("111,222")
        handler = AsyncMock()
        runtime.on_message(handler)

        await runtime._on_telegram_message(_text_update(999), MagicMock())

        handler.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_unlisted_user_gets_no_voice_transcription(self) -> None:
        runtime = _telegram_runtime("111,222")
        handler = AsyncMock()
        runtime.on_message(handler)
        update = _voice_update(999)

        with patch.object(
            runtime._voice_flow, "handle", new_callable=AsyncMock
        ) as handle_voice:
            await runtime._on_telegram_voice(update, MagicMock())

        handle_voice.assert_not_awaited()
        handler.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_start_command_greets_only_listed_users(self) -> None:
        runtime = _telegram_runtime("111,222")
        update = _text_update(222)
        update.message.text = "/start"
        update.message.reply_text = AsyncMock()

        await runtime._on_start_command(update, MagicMock())

        update.message.reply_text.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_start_command_stays_silent_for_unlisted_users(self) -> None:
        runtime = _telegram_runtime("111,222")
        update = _text_update(999)
        update.message.text = "/start"
        update.message.reply_text = AsyncMock()

        await runtime._on_start_command(update, MagicMock())

        update.message.reply_text.assert_not_awaited()
