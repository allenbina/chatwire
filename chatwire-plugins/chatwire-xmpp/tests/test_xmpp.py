"""Tests for chatwire-xmpp integration.

Covers:
- Initialization with valid/invalid config
- Contact mapping construction (forward and reverse)
- start() validation (missing jid, missing password, missing slixmpp)
- on_inbound: relay to mapped XMPP JID, skip unmapped, skip empty text
- on_inbound when xmpp is None (no-op)
- _on_xmpp_message: reverse relay to iMessage, skip unmapped, skip empty
- _on_session_start: sends presence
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

from chatwire_xmpp import XMPPIntegration


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _valid_config(**overrides):
    cfg = {
        "jid": "bridge@example.com",
        "password": "s3cr3t",
        "server_url": "xmpp.example.com",
        "contact_mappings": [
            {"imessage_handle": "+15551234567", "xmpp_jid": "alice@example.com"},
            {"imessage_handle": "bob@icloud.com", "xmpp_jid": "bob@example.com"},
        ],
    }
    cfg.update(overrides)
    return cfg


def _make_msg(**kwargs):
    defaults = {
        "handle": "+15551234567",
        "text": "Hello!",
    }
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


# ---------------------------------------------------------------------------
# TestInit
# ---------------------------------------------------------------------------

class TestInit:
    def test_valid_config(self):
        p = XMPPIntegration(_valid_config())
        assert p._jid == "bridge@example.com"
        assert p._password == "s3cr3t"
        assert p._server_url == "xmpp.example.com"

    def test_contact_mappings_forward(self):
        p = XMPPIntegration(_valid_config())
        assert p._im_to_xmpp["+15551234567"] == "alice@example.com"
        assert p._im_to_xmpp["bob@icloud.com"] == "bob@example.com"

    def test_contact_mappings_reverse(self):
        p = XMPPIntegration(_valid_config())
        assert p._xmpp_to_im["alice@example.com"] == "+15551234567"
        assert p._xmpp_to_im["bob@example.com"] == "bob@icloud.com"

    def test_empty_mappings(self):
        p = XMPPIntegration(_valid_config(contact_mappings=[]))
        assert p._im_to_xmpp == {}
        assert p._xmpp_to_im == {}

    def test_missing_jid(self):
        p = XMPPIntegration(_valid_config(jid=""))
        assert p._jid == ""

    def test_missing_password(self):
        p = XMPPIntegration(_valid_config(password=""))
        assert p._password == ""

    def test_server_url_defaults_empty(self):
        p = XMPPIntegration(_valid_config(server_url=""))
        assert p._server_url == ""

    def test_case_insensitive_jid_reverse(self):
        """XMPP JIDs are case-insensitive; reverse map should be lowered."""
        p = XMPPIntegration(_valid_config(contact_mappings=[
            {"imessage_handle": "+1555", "xmpp_jid": "Alice@Example.COM"},
        ]))
        assert "alice@example.com" in p._xmpp_to_im


# ---------------------------------------------------------------------------
# TestStartValidation
# ---------------------------------------------------------------------------

class TestStartValidation:
    @pytest.mark.asyncio
    async def test_start_missing_jid(self):
        p = XMPPIntegration(_valid_config(jid=""))
        with pytest.raises(ValueError, match="jid"):
            await p.start(MagicMock())

    @pytest.mark.asyncio
    async def test_start_missing_password(self):
        p = XMPPIntegration(_valid_config(password=""))
        with pytest.raises(ValueError, match="password"):
            await p.start(MagicMock())

    @pytest.mark.asyncio
    async def test_start_no_slixmpp(self):
        p = XMPPIntegration(_valid_config())
        with patch("chatwire_xmpp._SLIXMPP_AVAILABLE", False):
            with pytest.raises(RuntimeError, match="slixmpp"):
                await p.start(MagicMock())


# ---------------------------------------------------------------------------
# TestOnInbound
# ---------------------------------------------------------------------------

class TestOnInbound:
    @pytest.mark.asyncio
    async def test_relay_mapped_contact(self):
        p = XMPPIntegration(_valid_config())
        mock_xmpp = MagicMock()
        p._xmpp = mock_xmpp

        msg = _make_msg(handle="+15551234567", text="Hi Alice!")
        await p.on_inbound(msg)

        mock_xmpp.send_message.assert_called_once_with(
            mto="alice@example.com", mbody="Hi Alice!", mtype="chat"
        )

    @pytest.mark.asyncio
    async def test_skip_unmapped_contact(self):
        p = XMPPIntegration(_valid_config())
        mock_xmpp = MagicMock()
        p._xmpp = mock_xmpp

        msg = _make_msg(handle="+15559999999", text="Unknown sender")
        await p.on_inbound(msg)

        mock_xmpp.send_message.assert_not_called()

    @pytest.mark.asyncio
    async def test_skip_empty_text(self):
        p = XMPPIntegration(_valid_config())
        mock_xmpp = MagicMock()
        p._xmpp = mock_xmpp

        msg = _make_msg(handle="+15551234567", text="")
        await p.on_inbound(msg)

        mock_xmpp.send_message.assert_not_called()

    @pytest.mark.asyncio
    async def test_skip_whitespace_only_text(self):
        p = XMPPIntegration(_valid_config())
        mock_xmpp = MagicMock()
        p._xmpp = mock_xmpp

        msg = _make_msg(handle="+15551234567", text="   ")
        await p.on_inbound(msg)

        mock_xmpp.send_message.assert_not_called()

    @pytest.mark.asyncio
    async def test_noop_when_xmpp_none(self):
        p = XMPPIntegration(_valid_config())
        p._xmpp = None
        await p.on_inbound(_make_msg())  # should not raise

    @pytest.mark.asyncio
    async def test_send_failure_logged_not_raised(self):
        p = XMPPIntegration(_valid_config())
        mock_xmpp = MagicMock()
        mock_xmpp.send_message.side_effect = Exception("connection lost")
        p._xmpp = mock_xmpp

        # Should not raise
        await p.on_inbound(_make_msg(handle="+15551234567", text="test"))


# ---------------------------------------------------------------------------
# TestOnXmppMessage
# ---------------------------------------------------------------------------

class TestOnXmppMessage:
    def _make_xmpp_msg(self, from_jid, body, msg_type="chat"):
        msg = MagicMock()
        msg.get.side_effect = lambda k, default="": {
            "type": msg_type,
            "from": from_jid,
            "body": body,
        }.get(k, default)
        return msg

    def test_relay_mapped_xmpp_to_imessage(self):
        p = XMPPIntegration(_valid_config())
        ctx = MagicMock()
        ctx.name_for.return_value = "Alice"
        ctx._loop = MagicMock()
        p._ctx = ctx
        p._xmpp = MagicMock()

        with patch("chatwire_xmpp.SendTarget") as MockST:
            mock_target = MagicMock()
            MockST.return_value = mock_target

            with patch("asyncio.run_coroutine_threadsafe") as mock_rcs:
                mock_fut = MagicMock()
                mock_rcs.return_value = mock_fut

                xmpp_msg = self._make_xmpp_msg("alice@example.com/resource", "Hello from XMPP!")
                p._on_xmpp_message(xmpp_msg)

                MockST.assert_called_once()
                assert MockST.call_args[1]["kind"] == "handle"
                assert MockST.call_args[1]["value"] == "+15551234567"
                mock_rcs.assert_called_once()

    def test_skip_unmapped_xmpp_sender(self):
        p = XMPPIntegration(_valid_config())
        p._ctx = MagicMock()

        with patch("asyncio.run_coroutine_threadsafe") as mock_rcs:
            xmpp_msg = self._make_xmpp_msg("unknown@other.com/res", "Hi")
            p._on_xmpp_message(xmpp_msg)
            mock_rcs.assert_not_called()

    def test_skip_empty_body(self):
        p = XMPPIntegration(_valid_config())
        p._ctx = MagicMock()

        with patch("asyncio.run_coroutine_threadsafe") as mock_rcs:
            xmpp_msg = self._make_xmpp_msg("alice@example.com/res", "")
            p._on_xmpp_message(xmpp_msg)
            mock_rcs.assert_not_called()

    def test_skip_non_chat_type(self):
        p = XMPPIntegration(_valid_config())
        p._ctx = MagicMock()

        with patch("asyncio.run_coroutine_threadsafe") as mock_rcs:
            xmpp_msg = self._make_xmpp_msg("alice@example.com/res", "Hi", msg_type="groupchat")
            p._on_xmpp_message(xmpp_msg)
            mock_rcs.assert_not_called()

    def test_strips_resource_from_jid(self):
        """The bare JID (no /resource) should be used for lookup."""
        p = XMPPIntegration(_valid_config())
        ctx = MagicMock()
        ctx.name_for.return_value = "Alice"
        ctx._loop = MagicMock()
        p._ctx = ctx
        p._xmpp = MagicMock()

        with patch("chatwire_xmpp.SendTarget") as MockST:
            MockST.return_value = MagicMock()
            with patch("asyncio.run_coroutine_threadsafe") as mock_rcs:
                mock_rcs.return_value = MagicMock()
                xmpp_msg = self._make_xmpp_msg("alice@example.com/laptop", "test")
                p._on_xmpp_message(xmpp_msg)
                MockST.assert_called_once()


# ---------------------------------------------------------------------------
# TestOnSessionStart
# ---------------------------------------------------------------------------

class TestOnSessionStart:
    def test_sends_presence(self):
        p = XMPPIntegration(_valid_config())
        mock_xmpp = MagicMock()
        p._xmpp = mock_xmpp

        p._on_session_start(None)

        mock_xmpp.send_presence.assert_called_once()

    def test_presence_error_logged_not_raised(self):
        p = XMPPIntegration(_valid_config())
        mock_xmpp = MagicMock()
        mock_xmpp.send_presence.side_effect = Exception("not connected")
        p._xmpp = mock_xmpp

        # Should not raise
        p._on_session_start(None)


# ---------------------------------------------------------------------------
# TestStop
# ---------------------------------------------------------------------------

class TestStop:
    @pytest.mark.asyncio
    async def test_stop_disconnects(self):
        p = XMPPIntegration(_valid_config())
        mock_xmpp = MagicMock()
        p._xmpp = mock_xmpp
        await p.stop()
        mock_xmpp.disconnect.assert_called_once()
        assert p._xmpp is None

    @pytest.mark.asyncio
    async def test_stop_when_none(self):
        p = XMPPIntegration(_valid_config())
        p._xmpp = None
        await p.stop()


# ---------------------------------------------------------------------------
# TestSettingsSchema
# ---------------------------------------------------------------------------

class TestSettingsSchema:
    def test_required_fields(self):
        schema = XMPPIntegration.SETTINGS_SCHEMA
        assert "jid" in schema["required"]
        assert "password" in schema["required"]

    def test_properties(self):
        props = XMPPIntegration.SETTINGS_SCHEMA["properties"]
        for key in ("enabled", "jid", "password", "server_url", "contact_mappings"):
            assert key in props, f"missing {key}"

    def test_contact_mappings_items_schema(self):
        items = XMPPIntegration.SETTINGS_SCHEMA["properties"]["contact_mappings"]["items"]
        assert "imessage_handle" in items["properties"]
        assert "xmpp_jid" in items["properties"]
