"""Tests for chatwire-webhook integration.

Covers:
- Initialization with valid/invalid config
- start() validation (missing URL)
- on_inbound POST with and without HMAC signature
- on_inbound with HTTP errors and network failures
- _payload_for static method (v=1 shape, attachments, parent, chat)
- stop() lifecycle
- SETTINGS_SCHEMA validation
"""
from __future__ import annotations

import hashlib
import hmac
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from chatwire_webhook import WebhookIntegration


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _valid_config(**overrides):
    cfg = {
        "url": "https://example.com/hook",
        "secret": "",
        "timeout_s": 10,
    }
    cfg.update(overrides)
    return cfg


def _make_msg(**kwargs):
    defaults = {
        "rowid": 42,
        "handle": "+15551234567",
        "text": "Hello!",
        "is_from_me": False,
        "attachments": [],
        "parent_handle": None,
        "parent_text": None,
        "parent_is_from_me": None,
        "chat_guid": "iMessage;-;+15551234567",
        "chat_identifier": "+15551234567",
        "chat_name": None,
        "is_group": False,
    }
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


# ---------------------------------------------------------------------------
# TestInit
# ---------------------------------------------------------------------------

class TestInit:
    def test_valid_config(self):
        p = WebhookIntegration(_valid_config())
        assert p._url == "https://example.com/hook"
        assert p._secret == ""
        assert p._timeout_s == 10.0

    def test_missing_url(self):
        p = WebhookIntegration({"url": ""})
        assert p._url == ""

    def test_custom_timeout(self):
        p = WebhookIntegration(_valid_config(timeout_s=30))
        assert p._timeout_s == 30.0

    def test_secret_set(self):
        p = WebhookIntegration(_valid_config(secret="my-secret"))
        assert p._secret == "my-secret"


# ---------------------------------------------------------------------------
# TestStart
# ---------------------------------------------------------------------------

class TestStart:
    @pytest.mark.asyncio
    async def test_start_missing_url_raises(self):
        p = WebhookIntegration({"url": ""})
        with pytest.raises(ValueError, match="url"):
            await p.start(MagicMock())

    @pytest.mark.asyncio
    async def test_start_creates_client(self):
        p = WebhookIntegration(_valid_config())
        await p.start(MagicMock())
        assert p._client is not None
        await p.stop()


# ---------------------------------------------------------------------------
# TestOnInbound
# ---------------------------------------------------------------------------

class TestOnInbound:
    @pytest.mark.asyncio
    async def test_post_called(self):
        p = WebhookIntegration(_valid_config())
        mock_client = AsyncMock()
        mock_client.post.return_value = MagicMock(status_code=200, text="OK")
        p._client = mock_client

        msg = _make_msg()
        await p.on_inbound(msg)

        mock_client.post.assert_called_once()
        call_args = mock_client.post.call_args
        assert call_args[0][0] == "https://example.com/hook"

    @pytest.mark.asyncio
    async def test_no_signature_without_secret(self):
        p = WebhookIntegration(_valid_config(secret=""))
        mock_client = AsyncMock()
        mock_client.post.return_value = MagicMock(status_code=200, text="OK")
        p._client = mock_client

        await p.on_inbound(_make_msg())

        headers = mock_client.post.call_args[1]["headers"]
        assert "X-Chatwire-Signature" not in headers

    @pytest.mark.asyncio
    async def test_signature_with_secret(self):
        secret = "test-secret-123"
        p = WebhookIntegration(_valid_config(secret=secret))
        mock_client = AsyncMock()
        mock_client.post.return_value = MagicMock(status_code=200, text="OK")
        p._client = mock_client

        await p.on_inbound(_make_msg())

        headers = mock_client.post.call_args[1]["headers"]
        assert "X-Chatwire-Signature" in headers
        sig_header = headers["X-Chatwire-Signature"]
        assert sig_header.startswith("sha256=")

        # Verify the signature is correct
        body = mock_client.post.call_args[1]["content"]
        expected_sig = hmac.new(
            secret.encode("utf-8"), body, hashlib.sha256
        ).hexdigest()
        assert sig_header == f"sha256={expected_sig}"

    @pytest.mark.asyncio
    async def test_http_error_logged_not_raised(self):
        p = WebhookIntegration(_valid_config())
        mock_client = AsyncMock()
        mock_client.post.return_value = MagicMock(status_code=500, text="Internal Server Error")
        p._client = mock_client

        # Should not raise
        await p.on_inbound(_make_msg())

    @pytest.mark.asyncio
    async def test_network_error_logged_not_raised(self):
        import httpx
        p = WebhookIntegration(_valid_config())
        mock_client = AsyncMock()
        mock_client.post.side_effect = httpx.ConnectError("connection refused")
        p._client = mock_client

        # Should not raise
        await p.on_inbound(_make_msg())

    @pytest.mark.asyncio
    async def test_no_op_when_client_none(self):
        p = WebhookIntegration(_valid_config())
        p._client = None
        await p.on_inbound(_make_msg())  # should not raise


# ---------------------------------------------------------------------------
# TestPayloadFor
# ---------------------------------------------------------------------------

class TestPayloadFor:
    def test_basic_shape(self):
        msg = _make_msg()
        payload = WebhookIntegration._payload_for(msg)
        assert payload["v"] == 1
        assert payload["rowid"] == 42
        assert payload["handle"] == "+15551234567"
        assert payload["text"] == "Hello!"
        assert payload["is_from_me"] is False

    def test_chat_present(self):
        msg = _make_msg(chat_guid="iMessage;-;+15551234567")
        payload = WebhookIntegration._payload_for(msg)
        assert payload["chat"] is not None
        assert payload["chat"]["guid"] == "iMessage;-;+15551234567"
        assert payload["chat"]["is_group"] is False

    def test_chat_absent(self):
        msg = _make_msg(chat_guid=None)
        payload = WebhookIntegration._payload_for(msg)
        assert payload["chat"] is None

    def test_parent_present(self):
        msg = _make_msg(parent_handle="+15559999999", parent_text="replied to this")
        payload = WebhookIntegration._payload_for(msg)
        assert payload["parent"] is not None
        assert payload["parent"]["handle"] == "+15559999999"

    def test_parent_absent(self):
        msg = _make_msg()
        payload = WebhookIntegration._payload_for(msg)
        assert payload["parent"] is None

    def test_attachments(self):
        att = SimpleNamespace(path="/tmp/a.jpg", mime_type="image/jpeg", ready=True)
        msg = _make_msg(attachments=[att])
        payload = WebhookIntegration._payload_for(msg)
        assert len(payload["attachments"]) == 1
        assert payload["attachments"][0]["path"] == "/tmp/a.jpg"
        assert payload["attachments"][0]["ready"] is True


# ---------------------------------------------------------------------------
# TestStop
# ---------------------------------------------------------------------------

class TestStop:
    @pytest.mark.asyncio
    async def test_stop_closes_client(self):
        p = WebhookIntegration(_valid_config())
        mock_client = AsyncMock()
        p._client = mock_client
        await p.stop()
        mock_client.aclose.assert_awaited_once()
        assert p._client is None

    @pytest.mark.asyncio
    async def test_stop_when_none(self):
        p = WebhookIntegration(_valid_config())
        p._client = None
        await p.stop()


# ---------------------------------------------------------------------------
# TestSettingsSchema
# ---------------------------------------------------------------------------

class TestSettingsSchema:
    def test_required_url(self):
        assert "url" in WebhookIntegration.SETTINGS_SCHEMA["required"]

    def test_properties(self):
        props = WebhookIntegration.SETTINGS_SCHEMA["properties"]
        assert "url" in props
        assert "secret" in props
        assert "timeout_s" in props
        assert "enabled" in props
