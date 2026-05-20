"""Tests for chatwire-mqtt integration.

Covers:
- Initialization with valid/invalid config
- _sanitize_topic_segment helper
- start() validation (missing host, missing paho)
- on_inbound publish (1:1 and group topics)
- on_inbound when client is None (no-op)
- on_inbound publish failure handling
- _payload_for static method
- _on_outbound_message parsing (handle, chat, missing fields)
- stop() lifecycle
- SETTINGS_SCHEMA shape
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from chatwire_mqtt import MQTTIntegration, _sanitize_topic_segment


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _valid_config(**overrides):
    cfg = {
        "host": "192.168.1.100",
        "port": 1883,
        "topic": "chatwire/messages",
        "username": "",
        "password": "",
        "qos": 0,
        "client_id": "chatwire",
        "use_tls": False,
        "ca_cert": "",
        "send_topic": "",
    }
    cfg.update(overrides)
    return cfg


def _make_msg(**kwargs):
    defaults = {
        "rowid": 42,
        "handle": "+15551234567",
        "text": "Hello!",
        "is_from_me": False,
        "is_group": False,
        "chat_guid": "iMessage;-;+15551234567",
        "chat_identifier": "+15551234567",
        "chat_name": None,
    }
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


# ---------------------------------------------------------------------------
# TestInit
# ---------------------------------------------------------------------------

class TestInit:
    def test_valid_config(self):
        p = MQTTIntegration(_valid_config())
        assert p._host == "192.168.1.100"
        assert p._port == 1883
        assert p._topic == "chatwire/messages"
        assert p._qos == 0

    def test_missing_host(self):
        p = MQTTIntegration(_valid_config(host=""))
        assert p._host == ""

    def test_topic_trailing_slash_stripped(self):
        p = MQTTIntegration(_valid_config(topic="test/topic/"))
        assert p._topic == "test/topic"

    def test_default_client_id(self):
        p = MQTTIntegration(_valid_config())
        assert p._client_id == "chatwire"

    def test_tls_config(self):
        p = MQTTIntegration(_valid_config(use_tls=True, ca_cert="/tmp/ca.pem"))
        assert p._use_tls is True
        assert p._ca_cert == "/tmp/ca.pem"


# ---------------------------------------------------------------------------
# TestSanitizeTopicSegment
# ---------------------------------------------------------------------------

class TestSanitizeTopicSegment:
    def test_clean_string(self):
        assert _sanitize_topic_segment("hello") == "hello"

    def test_plus_replaced(self):
        assert _sanitize_topic_segment("+15551234567") == "_15551234567"

    def test_hash_replaced(self):
        assert _sanitize_topic_segment("topic#1") == "topic_1"

    def test_slash_replaced(self):
        assert _sanitize_topic_segment("a/b/c") == "a_b_c"

    def test_null_replaced(self):
        assert _sanitize_topic_segment("ab\x00c") == "ab_c"

    def test_empty_returns_underscore(self):
        assert _sanitize_topic_segment("") == "_"


# ---------------------------------------------------------------------------
# TestStartValidation
# ---------------------------------------------------------------------------

class TestStartValidation:
    @pytest.mark.asyncio
    async def test_start_missing_host(self):
        p = MQTTIntegration(_valid_config(host=""))
        with pytest.raises(ValueError, match="host"):
            await p.start(MagicMock())

    @pytest.mark.asyncio
    async def test_start_no_paho(self):
        p = MQTTIntegration(_valid_config())
        with patch("chatwire_mqtt._PAHO_AVAILABLE", False):
            with pytest.raises(RuntimeError, match="paho-mqtt"):
                await p.start(MagicMock())


# ---------------------------------------------------------------------------
# TestOnInbound
# ---------------------------------------------------------------------------

class TestOnInbound:
    @pytest.mark.asyncio
    async def test_publish_direct_message(self):
        p = MQTTIntegration(_valid_config())
        mock_client = MagicMock()
        mock_client.publish.return_value = MagicMock(rc=0)
        p._client = mock_client

        msg = _make_msg()
        await p.on_inbound(msg)

        mock_client.publish.assert_called_once()
        topic = mock_client.publish.call_args[0][0]
        assert topic == "chatwire/messages/_15551234567"

    @pytest.mark.asyncio
    async def test_publish_group_message(self):
        p = MQTTIntegration(_valid_config())
        mock_client = MagicMock()
        mock_client.publish.return_value = MagicMock(rc=0)
        p._client = mock_client

        msg = _make_msg(is_group=True, chat_identifier="chat629")
        await p.on_inbound(msg)

        topic = mock_client.publish.call_args[0][0]
        assert topic == "chatwire/messages/group/chat629"

    @pytest.mark.asyncio
    async def test_publish_payload_is_json(self):
        p = MQTTIntegration(_valid_config())
        mock_client = MagicMock()
        mock_client.publish.return_value = MagicMock(rc=0)
        p._client = mock_client

        msg = _make_msg()
        await p.on_inbound(msg)

        body_str = mock_client.publish.call_args[0][1]
        payload = json.loads(body_str)
        assert payload["v"] == 1
        assert payload["handle"] == "+15551234567"
        assert payload["text"] == "Hello!"

    @pytest.mark.asyncio
    async def test_publish_uses_qos(self):
        p = MQTTIntegration(_valid_config(qos=2))
        mock_client = MagicMock()
        mock_client.publish.return_value = MagicMock(rc=0)
        p._client = mock_client

        await p.on_inbound(_make_msg())

        assert mock_client.publish.call_args[1]["qos"] == 2

    @pytest.mark.asyncio
    async def test_noop_when_client_none(self):
        p = MQTTIntegration(_valid_config())
        p._client = None
        await p.on_inbound(_make_msg())  # should not raise

    @pytest.mark.asyncio
    async def test_publish_failure_logged_not_raised(self):
        p = MQTTIntegration(_valid_config())
        mock_client = MagicMock()
        mock_client.publish.return_value = MagicMock(rc=1)
        p._client = mock_client

        # Should not raise
        await p.on_inbound(_make_msg())

    @pytest.mark.asyncio
    async def test_publish_exception_logged_not_raised(self):
        p = MQTTIntegration(_valid_config())
        mock_client = MagicMock()
        mock_client.publish.side_effect = Exception("broker down")
        p._client = mock_client

        # Should not raise
        await p.on_inbound(_make_msg())


# ---------------------------------------------------------------------------
# TestPayloadFor
# ---------------------------------------------------------------------------

class TestPayloadFor:
    def test_basic_shape(self):
        msg = _make_msg()
        payload = MQTTIntegration._payload_for(msg)
        assert payload["v"] == 1
        assert payload["rowid"] == 42
        assert payload["handle"] == "+15551234567"
        assert payload["is_from_me"] is False

    def test_chat_present(self):
        msg = _make_msg(chat_guid="iMessage;-;+15551234567")
        payload = MQTTIntegration._payload_for(msg)
        assert payload["chat"] is not None
        assert payload["chat"]["guid"] == "iMessage;-;+15551234567"

    def test_chat_absent(self):
        msg = _make_msg(chat_guid=None)
        payload = MQTTIntegration._payload_for(msg)
        assert payload["chat"] is None


# ---------------------------------------------------------------------------
# TestOnOutboundMessage
# ---------------------------------------------------------------------------

class TestOnOutboundMessage:
    def _make_mqtt_message(self, payload_dict):
        msg = MagicMock()
        msg.payload = json.dumps(payload_dict).encode("utf-8")
        return msg

    def test_handle_message(self):
        p = MQTTIntegration(_valid_config(send_topic="chatwire/send"))
        ctx = MagicMock()
        ctx.send_text = AsyncMock()
        p._ctx = ctx
        p._loop = MagicMock()

        # Mock SendTarget
        with patch("chatwire_mqtt.SendTarget") as MockST:
            mock_target = MagicMock()
            MockST.return_value = mock_target

            with patch("asyncio.run_coroutine_threadsafe") as mock_rcs:
                mock_fut = MagicMock()
                mock_rcs.return_value = mock_fut

                mqtt_msg = self._make_mqtt_message({
                    "handle": "+15559999999",
                    "text": "Hello from MQTT!",
                })
                p._on_outbound_message(None, None, mqtt_msg)

                MockST.assert_called_once()
                assert MockST.call_args[1]["kind"] == "handle"
                assert MockST.call_args[1]["value"] == "+15559999999"
                mock_rcs.assert_called_once()

    def test_chat_message(self):
        p = MQTTIntegration(_valid_config(send_topic="chatwire/send"))
        ctx = MagicMock()
        ctx.send_text = AsyncMock()
        p._ctx = ctx
        p._loop = MagicMock()

        with patch("chatwire_mqtt.SendTarget") as MockST:
            mock_target = MagicMock()
            MockST.return_value = mock_target

            with patch("asyncio.run_coroutine_threadsafe") as mock_rcs:
                mock_fut = MagicMock()
                mock_rcs.return_value = mock_fut

                mqtt_msg = self._make_mqtt_message({
                    "chat": "iMessage;+;chat123",
                    "text": "Hi group!",
                    "label": "My Group",
                })
                p._on_outbound_message(None, None, mqtt_msg)

                MockST.assert_called_once()
                assert MockST.call_args[1]["kind"] == "chat"

    def test_missing_text_ignored(self):
        p = MQTTIntegration(_valid_config(send_topic="chatwire/send"))
        p._ctx = MagicMock()
        p._loop = MagicMock()

        with patch("chatwire_mqtt.SendTarget") as MockST:
            with patch("asyncio.run_coroutine_threadsafe") as mock_rcs:
                mqtt_msg = self._make_mqtt_message({"handle": "+1555", "text": ""})
                p._on_outbound_message(None, None, mqtt_msg)
                mock_rcs.assert_not_called()

    def test_missing_handle_and_chat_ignored(self):
        p = MQTTIntegration(_valid_config(send_topic="chatwire/send"))
        p._ctx = MagicMock()
        p._loop = MagicMock()

        with patch("chatwire_mqtt.SendTarget") as MockST:
            with patch("asyncio.run_coroutine_threadsafe") as mock_rcs:
                mqtt_msg = self._make_mqtt_message({"text": "hello"})
                p._on_outbound_message(None, None, mqtt_msg)
                mock_rcs.assert_not_called()

    def test_bad_json_ignored(self):
        p = MQTTIntegration(_valid_config(send_topic="chatwire/send"))
        p._ctx = MagicMock()
        p._loop = MagicMock()

        msg = MagicMock()
        msg.payload = b"not json"

        with patch("asyncio.run_coroutine_threadsafe") as mock_rcs:
            p._on_outbound_message(None, None, msg)
            mock_rcs.assert_not_called()


# ---------------------------------------------------------------------------
# TestStop
# ---------------------------------------------------------------------------

class TestStop:
    @pytest.mark.asyncio
    async def test_stop_disconnects(self):
        p = MQTTIntegration(_valid_config())
        mock_client = MagicMock()
        p._client = mock_client
        await p.stop()
        mock_client.loop_stop.assert_called_once()
        mock_client.disconnect.assert_called_once()
        assert p._client is None

    @pytest.mark.asyncio
    async def test_stop_when_none(self):
        p = MQTTIntegration(_valid_config())
        p._client = None
        await p.stop()  # should not raise


# ---------------------------------------------------------------------------
# TestSettingsSchema
# ---------------------------------------------------------------------------

class TestSettingsSchema:
    def test_required_host(self):
        assert "host" in MQTTIntegration.SETTINGS_SCHEMA["required"]

    def test_properties(self):
        props = MQTTIntegration.SETTINGS_SCHEMA["properties"]
        for key in ("host", "port", "topic", "username", "password",
                     "qos", "use_tls", "send_topic"):
            assert key in props
