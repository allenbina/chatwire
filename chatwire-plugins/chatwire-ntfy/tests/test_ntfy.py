"""Tests for chatwire-ntfy integration.

Covers:
- Initialization with valid/empty config
- start() creates httpx client with/without auth token
- on_inbound: posts notification, skips is_from_me, whitelist filtering
- on_inbound: include_body on/off, attachment fallback
- on_inbound: missing topic warning
- Network error handling
- HTTP error handling
- stop() lifecycle
- SETTINGS_SCHEMA shape
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from chatwire_ntfy import NtfyIntegration


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _valid_config(**overrides):
    cfg = {
        "server_url": "https://ntfy.sh",
        "topic": "test-topic-abc",
        "auth_token": "",
        "notify_mode": "all",
        "include_body": True,
    }
    cfg.update(overrides)
    return cfg


def _make_msg(**kwargs):
    defaults = {
        "handle": "+15551234567",
        "text": "Hello!",
        "is_from_me": False,
        "attachments": [],
        "chat_guid": "iMessage;-;+15551234567",
    }
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


def _make_ctx(**kwargs):
    ctx = MagicMock()
    ctx.name_for.return_value = kwargs.get("display_name", "Alice")
    ctx.relay_scope.return_value = kwargs.get("scope", {"handles": set(), "groups": set()})
    return ctx


# ---------------------------------------------------------------------------
# TestInit
# ---------------------------------------------------------------------------

class TestInit:
    def test_valid_config(self):
        p = NtfyIntegration(_valid_config())
        assert p._server_url == "https://ntfy.sh"
        assert p._topic == "test-topic-abc"
        assert p._notify_mode == "all"
        assert p._include_body is True

    def test_trailing_slash_stripped(self):
        p = NtfyIntegration(_valid_config(server_url="https://ntfy.sh/"))
        assert p._server_url == "https://ntfy.sh"

    def test_default_server_url(self):
        p = NtfyIntegration({})
        assert p._server_url == "https://ntfy.sh"

    def test_include_body_false(self):
        p = NtfyIntegration(_valid_config(include_body=False))
        assert p._include_body is False


# ---------------------------------------------------------------------------
# TestStart
# ---------------------------------------------------------------------------

class TestStart:
    @pytest.mark.asyncio
    async def test_start_creates_client(self):
        p = NtfyIntegration(_valid_config())
        await p.start(MagicMock())
        assert p._client is not None
        await p.stop()

    @pytest.mark.asyncio
    async def test_start_with_auth_token(self):
        p = NtfyIntegration(_valid_config(auth_token="tk_test123"))
        await p.start(MagicMock())
        assert p._client is not None
        # Verify auth header was set
        assert "Authorization" in p._client.headers
        assert p._client.headers["Authorization"] == "Bearer tk_test123"
        await p.stop()


# ---------------------------------------------------------------------------
# TestOnInbound
# ---------------------------------------------------------------------------

class TestOnInbound:
    @pytest.mark.asyncio
    async def test_post_notification(self):
        p = NtfyIntegration(_valid_config())
        ctx = _make_ctx()
        p._ctx = ctx
        mock_client = AsyncMock()
        mock_client.post.return_value = MagicMock(status_code=200, text="OK")
        p._client = mock_client

        await p.on_inbound(_make_msg())

        mock_client.post.assert_called_once()
        url = mock_client.post.call_args[0][0]
        assert url == "https://ntfy.sh/test-topic-abc"
        headers = mock_client.post.call_args[1]["headers"]
        assert headers["Title"] == "Alice"

    @pytest.mark.asyncio
    async def test_skips_from_me(self):
        p = NtfyIntegration(_valid_config())
        p._ctx = _make_ctx()
        mock_client = AsyncMock()
        p._client = mock_client

        await p.on_inbound(_make_msg(is_from_me=True))

        mock_client.post.assert_not_called()

    @pytest.mark.asyncio
    async def test_include_body_true(self):
        p = NtfyIntegration(_valid_config(include_body=True))
        p._ctx = _make_ctx()
        mock_client = AsyncMock()
        mock_client.post.return_value = MagicMock(status_code=200, text="OK")
        p._client = mock_client

        await p.on_inbound(_make_msg(text="Test message"))

        content = mock_client.post.call_args[1]["content"]
        assert content == b"Test message"

    @pytest.mark.asyncio
    async def test_include_body_false(self):
        p = NtfyIntegration(_valid_config(include_body=False))
        p._ctx = _make_ctx()
        mock_client = AsyncMock()
        mock_client.post.return_value = MagicMock(status_code=200, text="OK")
        p._client = mock_client

        await p.on_inbound(_make_msg(text="Secret text"))

        content = mock_client.post.call_args[1]["content"]
        assert content == b"New message"

    @pytest.mark.asyncio
    async def test_attachment_fallback(self):
        p = NtfyIntegration(_valid_config(include_body=True))
        p._ctx = _make_ctx()
        mock_client = AsyncMock()
        mock_client.post.return_value = MagicMock(status_code=200, text="OK")
        p._client = mock_client

        att = SimpleNamespace(path="/tmp/photo.jpg")
        await p.on_inbound(_make_msg(text="", attachments=[att]))

        content = mock_client.post.call_args[1]["content"]
        assert b"attachment" in content

    @pytest.mark.asyncio
    async def test_whitelist_mode_blocks_unmatched(self):
        p = NtfyIntegration(_valid_config(notify_mode="whitelist_only"))
        ctx = _make_ctx(scope={"handles": {"+15559999999"}, "groups": set()})
        p._ctx = ctx
        mock_client = AsyncMock()
        p._client = mock_client

        await p.on_inbound(_make_msg(handle="+15551234567"))

        mock_client.post.assert_not_called()

    @pytest.mark.asyncio
    async def test_whitelist_mode_allows_matched(self):
        p = NtfyIntegration(_valid_config(notify_mode="whitelist_only"))
        ctx = _make_ctx(scope={"handles": {"+15551234567"}, "groups": set()})
        p._ctx = ctx
        mock_client = AsyncMock()
        mock_client.post.return_value = MagicMock(status_code=200, text="OK")
        p._client = mock_client

        await p.on_inbound(_make_msg(handle="+15551234567"))

        mock_client.post.assert_called_once()

    @pytest.mark.asyncio
    async def test_missing_topic_does_not_post(self):
        p = NtfyIntegration(_valid_config(topic=""))
        p._ctx = _make_ctx()
        mock_client = AsyncMock()
        p._client = mock_client

        await p.on_inbound(_make_msg())

        mock_client.post.assert_not_called()

    @pytest.mark.asyncio
    async def test_http_error_logged_not_raised(self):
        p = NtfyIntegration(_valid_config())
        p._ctx = _make_ctx()
        mock_client = AsyncMock()
        mock_client.post.return_value = MagicMock(status_code=500, text="Server Error")
        p._client = mock_client

        await p.on_inbound(_make_msg())  # should not raise

    @pytest.mark.asyncio
    async def test_network_error_logged_not_raised(self):
        import httpx
        p = NtfyIntegration(_valid_config())
        p._ctx = _make_ctx()
        mock_client = AsyncMock()
        mock_client.post.side_effect = httpx.ConnectError("refused")
        p._client = mock_client

        await p.on_inbound(_make_msg())  # should not raise

    @pytest.mark.asyncio
    async def test_noop_when_client_none(self):
        p = NtfyIntegration(_valid_config())
        p._client = None
        # _post_notification should exit early
        await p.on_inbound(_make_msg())


# ---------------------------------------------------------------------------
# TestStop
# ---------------------------------------------------------------------------

class TestStop:
    @pytest.mark.asyncio
    async def test_stop_closes_client(self):
        p = NtfyIntegration(_valid_config())
        mock_client = AsyncMock()
        p._client = mock_client
        await p.stop()
        mock_client.aclose.assert_awaited_once()
        assert p._client is None

    @pytest.mark.asyncio
    async def test_stop_when_none(self):
        p = NtfyIntegration(_valid_config())
        p._client = None
        await p.stop()


# ---------------------------------------------------------------------------
# TestSettingsSchema
# ---------------------------------------------------------------------------

class TestSettingsSchema:
    def test_properties(self):
        props = NtfyIntegration.SETTINGS_SCHEMA["properties"]
        for key in ("enabled", "server_url", "topic", "auth_token",
                     "notify_mode", "include_body"):
            assert key in props, f"missing {key}"

    def test_notify_mode_enum(self):
        prop = NtfyIntegration.SETTINGS_SCHEMA["properties"]["notify_mode"]
        assert prop["enum"] == ["all", "whitelist_only"]
