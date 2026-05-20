"""Tests for chatwire-apprise integration.

Covers:
- Initialization with valid/empty config
- start() loads URLs and creates Apprise instance
- start() filters comment lines
- on_notify with preview text, truncation, attachments, group messages
- on_notify when apprise is None (no-op)
- on_notify error handling
- stop() lifecycle
- title_format template
- SETTINGS_SCHEMA shape
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def _valid_config(**overrides):
    cfg = {
        "urls": "ntfy://my-topic\ndiscord://webhookid/token",
        "title_format": "{sender}",
    }
    cfg.update(overrides)
    return cfg


def _make_event(**kwargs):
    defaults = {
        "sender_display_name": "Alice",
        "preview": "Hey there!",
        "has_attachment": False,
        "is_group": False,
        "group_name": None,
    }
    defaults.update(kwargs)
    return SimpleNamespace(**defaults)


# ---------------------------------------------------------------------------
# TestInit
# ---------------------------------------------------------------------------

class TestInit:
    def test_valid_config(self):
        from chatwire_apprise import AppriseIntegration
        p = AppriseIntegration(_valid_config())
        assert "ntfy://my-topic" in p._raw_urls
        assert p._title_fmt == "{sender}"

    def test_empty_urls(self):
        from chatwire_apprise import AppriseIntegration
        p = AppriseIntegration({"urls": ""})
        assert p._raw_urls == ""

    def test_default_title_format(self):
        from chatwire_apprise import AppriseIntegration
        p = AppriseIntegration({})
        assert p._title_fmt == "{sender}"

    def test_custom_title_format(self):
        from chatwire_apprise import AppriseIntegration
        p = AppriseIntegration({"title_format": "iMsg from {sender}"})
        assert p._title_fmt == "iMsg from {sender}"


# ---------------------------------------------------------------------------
# TestStart
# ---------------------------------------------------------------------------

class TestStart:
    @pytest.mark.asyncio
    async def test_start_loads_urls(self):
        from chatwire_apprise import AppriseIntegration
        mock_apprise_cls = MagicMock()
        mock_apprise_inst = MagicMock()
        mock_apprise_cls.return_value = mock_apprise_inst

        mock_module = MagicMock()
        mock_module.Apprise = mock_apprise_cls

        p = AppriseIntegration(_valid_config())
        with patch.dict("sys.modules", {"apprise": mock_module}):
            await p.start(MagicMock())

        # Two URLs should have been added
        assert mock_apprise_inst.add.call_count == 2

    @pytest.mark.asyncio
    async def test_start_skips_comments(self):
        from chatwire_apprise import AppriseIntegration
        mock_apprise_cls = MagicMock()
        mock_apprise_inst = MagicMock()
        mock_apprise_cls.return_value = mock_apprise_inst

        mock_module = MagicMock()
        mock_module.Apprise = mock_apprise_cls

        p = AppriseIntegration(_valid_config(urls="# comment\nntfy://topic"))
        with patch.dict("sys.modules", {"apprise": mock_module}):
            await p.start(MagicMock())

        assert mock_apprise_inst.add.call_count == 1

    @pytest.mark.asyncio
    async def test_start_skips_blank_lines(self):
        from chatwire_apprise import AppriseIntegration
        mock_apprise_cls = MagicMock()
        mock_apprise_inst = MagicMock()
        mock_apprise_cls.return_value = mock_apprise_inst

        mock_module = MagicMock()
        mock_module.Apprise = mock_apprise_cls

        p = AppriseIntegration(_valid_config(urls="\n\nntfy://topic\n\n"))
        with patch.dict("sys.modules", {"apprise": mock_module}):
            await p.start(MagicMock())

        assert mock_apprise_inst.add.call_count == 1


# ---------------------------------------------------------------------------
# TestOnNotify
# ---------------------------------------------------------------------------

class TestOnNotify:
    @pytest.mark.asyncio
    async def test_notify_with_preview(self):
        from chatwire_apprise import AppriseIntegration
        p = AppriseIntegration(_valid_config())
        mock_apprise = MagicMock()
        p._apprise = mock_apprise

        event = _make_event(preview="Hello world")
        with patch("chatwire_apprise.asyncio.to_thread", _fake_to_thread, create=True):
            await p.on_notify(event)

        mock_apprise.notify.assert_called_once()
        kwargs = mock_apprise.notify.call_args[1]
        assert kwargs["title"] == "Alice"
        assert kwargs["body"] == "Hello world"

    @pytest.mark.asyncio
    async def test_notify_truncates_long_preview(self):
        from chatwire_apprise import AppriseIntegration
        p = AppriseIntegration(_valid_config())
        mock_apprise = MagicMock()
        p._apprise = mock_apprise

        long_text = "x" * 300
        event = _make_event(preview=long_text)
        with patch("chatwire_apprise.asyncio.to_thread", _fake_to_thread, create=True):
            await p.on_notify(event)

        body = mock_apprise.notify.call_args[1]["body"]
        # 200 chars + ellipsis
        assert len(body) == 201  # 200 + 1 char ellipsis

    @pytest.mark.asyncio
    async def test_notify_attachment_no_preview(self):
        from chatwire_apprise import AppriseIntegration
        p = AppriseIntegration(_valid_config())
        mock_apprise = MagicMock()
        p._apprise = mock_apprise

        event = _make_event(preview=None, has_attachment=True)
        with patch("chatwire_apprise.asyncio.to_thread", _fake_to_thread, create=True):
            await p.on_notify(event)

        body = mock_apprise.notify.call_args[1]["body"]
        assert body == "[attachment]"

    @pytest.mark.asyncio
    async def test_notify_new_message_fallback(self):
        from chatwire_apprise import AppriseIntegration
        p = AppriseIntegration(_valid_config())
        mock_apprise = MagicMock()
        p._apprise = mock_apprise

        event = _make_event(preview=None, has_attachment=False)
        with patch("chatwire_apprise.asyncio.to_thread", _fake_to_thread, create=True):
            await p.on_notify(event)

        body = mock_apprise.notify.call_args[1]["body"]
        assert body == "New message"

    @pytest.mark.asyncio
    async def test_notify_group_message(self):
        from chatwire_apprise import AppriseIntegration
        p = AppriseIntegration(_valid_config())
        mock_apprise = MagicMock()
        p._apprise = mock_apprise

        event = _make_event(is_group=True, group_name="Family", preview="Hi all")
        with patch("chatwire_apprise.asyncio.to_thread", _fake_to_thread, create=True):
            await p.on_notify(event)

        body = mock_apprise.notify.call_args[1]["body"]
        assert "[Family]" in body
        assert "Hi all" in body

    @pytest.mark.asyncio
    async def test_notify_noop_when_none(self):
        from chatwire_apprise import AppriseIntegration
        p = AppriseIntegration(_valid_config())
        p._apprise = None
        await p.on_notify(_make_event())  # should not raise

    @pytest.mark.asyncio
    async def test_notify_error_logged_not_raised(self):
        from chatwire_apprise import AppriseIntegration
        p = AppriseIntegration(_valid_config())
        mock_apprise = MagicMock()
        mock_apprise.notify.side_effect = RuntimeError("boom")
        p._apprise = mock_apprise

        with patch("chatwire_apprise.asyncio.to_thread", _fake_to_thread, create=True):
            # Should not raise
            await p.on_notify(_make_event())

    @pytest.mark.asyncio
    async def test_custom_title_format(self):
        from chatwire_apprise import AppriseIntegration
        p = AppriseIntegration(_valid_config(title_format="iMsg: {sender}"))
        mock_apprise = MagicMock()
        p._apprise = mock_apprise

        event = _make_event(sender_display_name="Bob")
        with patch("chatwire_apprise.asyncio.to_thread", _fake_to_thread, create=True):
            await p.on_notify(event)

        title = mock_apprise.notify.call_args[1]["title"]
        assert title == "iMsg: Bob"


# ---------------------------------------------------------------------------
# TestStop
# ---------------------------------------------------------------------------

class TestStop:
    @pytest.mark.asyncio
    async def test_stop_clears_apprise(self):
        from chatwire_apprise import AppriseIntegration
        p = AppriseIntegration(_valid_config())
        p._apprise = MagicMock()
        await p.stop()
        assert p._apprise is None


# ---------------------------------------------------------------------------
# TestSettingsSchema
# ---------------------------------------------------------------------------

class TestSettingsSchema:
    def test_properties(self):
        from chatwire_apprise import AppriseIntegration
        props = AppriseIntegration.SETTINGS_SCHEMA["properties"]
        assert "enabled" in props
        assert "urls" in props
        assert "title_format" in props


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _fake_to_thread(fn, *args, **kwargs):
    """Drop-in replacement for asyncio.to_thread (3.9+) that runs synchronously."""
    return fn(*args, **kwargs)
