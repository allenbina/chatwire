"""Tests for chatwire-telegram integration.

Covers:
- Initialization with valid and invalid config
- _chunk_text helper
- on_inbound relay (with/without prefix)
- on_inbound with group messages
- on_inbound when app is None (no-op)
- start() validation (missing token, missing user IDs, missing dep)
- stop() lifecycle
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

# Add the plugin source dir to sys.path so chatwire_telegram is importable.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Stub telegram modules so the import succeeds without python-telegram-bot
_tg_mod = MagicMock()
_tg_ext_mod = MagicMock()
sys.modules.setdefault("telegram", _tg_mod)
sys.modules.setdefault("telegram.ext", _tg_ext_mod)

# Also stub integrations.base
_base_mod = MagicMock()
sys.modules.setdefault("integrations", MagicMock())
sys.modules.setdefault("integrations.base", _base_mod)

import pytest

from chatwire_telegram import TelegramIntegration, _chunk_text


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _valid_config(**overrides):
    cfg = {
        "bot_token": "123456:ABC-DEF",
        "allowed_user_ids": [111, 222],
        "relay_prefix": True,
    }
    cfg.update(overrides)
    return cfg


def _make_msg(**kwargs):
    defaults = {
        "handle": "+15551234567",
        "sender_name": "Alice",
        "text": "Hello!",
        "is_group": False,
        "chat_guid": "",
        "has_attachments": False,
    }
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


# ---------------------------------------------------------------------------
# TestInit
# ---------------------------------------------------------------------------

class TestInit:
    def test_valid_config(self):
        plugin = TelegramIntegration(_valid_config())
        assert plugin._token == "123456:ABC-DEF"
        assert plugin._allowed == [111, 222]
        assert plugin._relay_prefix is True

    def test_missing_token(self):
        plugin = TelegramIntegration(_valid_config(bot_token=""))
        assert plugin._token == ""

    def test_missing_user_ids(self):
        plugin = TelegramIntegration(_valid_config(allowed_user_ids=[]))
        assert plugin._allowed == []

    def test_relay_prefix_default_true(self):
        cfg = {"bot_token": "tok", "allowed_user_ids": [1]}
        plugin = TelegramIntegration(cfg)
        assert plugin._relay_prefix is True

    def test_relay_prefix_false(self):
        plugin = TelegramIntegration(_valid_config(relay_prefix=False))
        assert plugin._relay_prefix is False

    def test_delivery_chat(self):
        plugin = TelegramIntegration(_valid_config())
        assert plugin._delivery_chat() == 111

    def test_delivery_chat_empty(self):
        plugin = TelegramIntegration(_valid_config(allowed_user_ids=[]))
        assert plugin._delivery_chat() is None


# ---------------------------------------------------------------------------
# TestChunkText
# ---------------------------------------------------------------------------

class TestChunkText:
    def test_empty(self):
        assert _chunk_text("") == ["(empty)"]

    def test_short(self):
        assert _chunk_text("hello") == ["hello"]

    def test_long_splits(self):
        # 4096 * 2 + 10 chars
        text = "a" * 8202
        chunks = _chunk_text(text)
        assert len(chunks) >= 2
        rejoined = "".join(chunks)
        assert len(rejoined) == 8202

    def test_split_on_newline(self):
        # Build text with a newline near the 4096 boundary
        text = "x" * 3000 + "\n" + "y" * 3000
        chunks = _chunk_text(text)
        assert len(chunks) == 2
        assert chunks[0] == "x" * 3000


# ---------------------------------------------------------------------------
# TestOnInbound
# ---------------------------------------------------------------------------

class TestOnInbound:
    @pytest.mark.asyncio
    async def test_relay_with_prefix(self):
        plugin = TelegramIntegration(_valid_config())
        bot = AsyncMock()
        plugin._app = MagicMock()
        plugin._app.bot = bot

        msg = _make_msg()
        await plugin.on_inbound(msg)

        bot.send_message.assert_called_once()
        call_kwargs = bot.send_message.call_args
        assert call_kwargs[1]["chat_id"] == 111
        assert "From Alice:" in call_kwargs[1]["text"]

    @pytest.mark.asyncio
    async def test_relay_without_prefix(self):
        plugin = TelegramIntegration(_valid_config(relay_prefix=False))
        bot = AsyncMock()
        plugin._app = MagicMock()
        plugin._app.bot = bot

        msg = _make_msg(text="Hi there")
        await plugin.on_inbound(msg)

        text_sent = bot.send_message.call_args[1]["text"]
        assert "From" not in text_sent
        assert text_sent == "Hi there"

    @pytest.mark.asyncio
    async def test_relay_attachment_only(self):
        plugin = TelegramIntegration(_valid_config())
        bot = AsyncMock()
        plugin._app = MagicMock()
        plugin._app.bot = bot

        msg = _make_msg(text="", has_attachments=True)
        await plugin.on_inbound(msg)

        text_sent = bot.send_message.call_args[1]["text"]
        assert "[attachment]" in text_sent

    @pytest.mark.asyncio
    async def test_no_op_when_app_none(self):
        plugin = TelegramIntegration(_valid_config())
        plugin._app = None
        msg = _make_msg()
        # Should not raise
        await plugin.on_inbound(msg)

    @pytest.mark.asyncio
    async def test_no_op_when_no_delivery_chat(self):
        plugin = TelegramIntegration(_valid_config(allowed_user_ids=[]))
        plugin._app = MagicMock()
        plugin._app.bot = AsyncMock()
        msg = _make_msg()
        await plugin.on_inbound(msg)
        plugin._app.bot.send_message.assert_not_called()

    @pytest.mark.asyncio
    async def test_group_message_tracks_guid(self):
        plugin = TelegramIntegration(_valid_config())
        bot = AsyncMock()
        plugin._app = MagicMock()
        plugin._app.bot = bot

        msg = _make_msg(is_group=True, chat_guid="iMessage;+;chat123")
        await plugin.on_inbound(msg)

        assert plugin._last_group_guid == "iMessage;+;chat123"
        assert plugin._last_handle == ""

    @pytest.mark.asyncio
    async def test_direct_message_tracks_handle(self):
        plugin = TelegramIntegration(_valid_config())
        bot = AsyncMock()
        plugin._app = MagicMock()
        plugin._app.bot = bot

        msg = _make_msg(handle="+15559999999")
        await plugin.on_inbound(msg)

        assert plugin._last_handle == "+15559999999"
        assert plugin._last_group_guid == ""

    @pytest.mark.asyncio
    async def test_send_failure_logged(self):
        plugin = TelegramIntegration(_valid_config())
        bot = AsyncMock()
        bot.send_message.side_effect = Exception("network error")
        plugin._app = MagicMock()
        plugin._app.bot = bot

        msg = _make_msg()
        # Should not propagate
        await plugin.on_inbound(msg)


# ---------------------------------------------------------------------------
# TestStartValidation
# ---------------------------------------------------------------------------

class TestStartValidation:
    @pytest.mark.asyncio
    async def test_start_missing_token(self):
        plugin = TelegramIntegration(_valid_config(bot_token=""))
        with patch("chatwire_telegram._TELEGRAM_AVAILABLE", True):
            with pytest.raises(ValueError, match="bot_token"):
                await plugin.start(MagicMock())

    @pytest.mark.asyncio
    async def test_start_missing_users(self):
        plugin = TelegramIntegration(_valid_config(allowed_user_ids=[]))
        with patch("chatwire_telegram._TELEGRAM_AVAILABLE", True):
            with pytest.raises(ValueError, match="allowed_user_ids"):
                await plugin.start(MagicMock())

    @pytest.mark.asyncio
    async def test_start_no_telegram_dep(self):
        plugin = TelegramIntegration(_valid_config())
        with patch("chatwire_telegram._TELEGRAM_AVAILABLE", False):
            with pytest.raises(RuntimeError, match="not installed"):
                await plugin.start(MagicMock())


# ---------------------------------------------------------------------------
# TestStop
# ---------------------------------------------------------------------------

class TestStop:
    @pytest.mark.asyncio
    async def test_stop_when_app_none(self):
        plugin = TelegramIntegration(_valid_config())
        plugin._app = None
        await plugin.stop()  # should not raise

    @pytest.mark.asyncio
    async def test_stop_cleans_up(self):
        plugin = TelegramIntegration(_valid_config())
        app = AsyncMock()
        plugin._app = app
        await plugin.stop()
        assert plugin._app is None
        app.updater.stop.assert_awaited_once()
        app.stop.assert_awaited_once()
        app.shutdown.assert_awaited_once()


# ---------------------------------------------------------------------------
# TestSettingsSchema
# ---------------------------------------------------------------------------

class TestSettingsSchema:
    def test_schema_has_required_fields(self):
        schema = TelegramIntegration.SETTINGS_SCHEMA
        assert "bot_token" in schema["required"]
        assert "allowed_user_ids" in schema["required"]

    def test_schema_properties(self):
        props = TelegramIntegration.SETTINGS_SCHEMA["properties"]
        assert "enabled" in props
        assert "bot_token" in props
        assert "allowed_user_ids" in props
        assert "relay_prefix" in props
