"""Tests for configurable CHAT_DB path via CHATWIRE_CHAT_DB env var.

Covers:
  - Default path is ~/Library/Messages/chat.db when env var is not set
  - CHATWIRE_CHAT_DB env var overrides the default path
  - Override path is resolved as a Path object
"""
from __future__ import annotations

import importlib
from pathlib import Path

import pytest


class TestChatDbPath:

    def test_default_path(self, monkeypatch):
        """Without env var, CHAT_DB is ~/Library/Messages/chat.db."""
        monkeypatch.delenv("CHATWIRE_CHAT_DB", raising=False)
        import chat_db
        importlib.reload(chat_db)

        expected = Path.home() / "Library" / "Messages" / "chat.db"
        assert chat_db.CHAT_DB == expected

    def test_env_var_override(self, monkeypatch, tmp_path):
        """CHATWIRE_CHAT_DB env var overrides the default path."""
        custom_path = str(tmp_path / "custom_chat.db")
        monkeypatch.setenv("CHATWIRE_CHAT_DB", custom_path)
        import chat_db
        importlib.reload(chat_db)

        assert chat_db.CHAT_DB == Path(custom_path)

    def test_env_var_override_is_path(self, monkeypatch, tmp_path):
        """The overridden CHAT_DB is a Path object, not a string."""
        custom_path = str(tmp_path / "messages.db")
        monkeypatch.setenv("CHATWIRE_CHAT_DB", custom_path)
        import chat_db
        importlib.reload(chat_db)

        assert isinstance(chat_db.CHAT_DB, Path)

    def test_default_is_path(self, monkeypatch):
        """The default CHAT_DB is a Path object."""
        monkeypatch.delenv("CHATWIRE_CHAT_DB", raising=False)
        import chat_db
        importlib.reload(chat_db)

        assert isinstance(chat_db.CHAT_DB, Path)

    def test_env_var_absolute_path(self, monkeypatch):
        """An absolute path in env var is preserved exactly."""
        custom_path = "/data/messages/chat.db"
        monkeypatch.setenv("CHATWIRE_CHAT_DB", custom_path)
        import chat_db
        importlib.reload(chat_db)

        assert chat_db.CHAT_DB == Path("/data/messages/chat.db")

    def test_default_contains_messages(self, monkeypatch):
        """Default path contains 'Messages' directory (macOS convention)."""
        monkeypatch.delenv("CHATWIRE_CHAT_DB", raising=False)
        import chat_db
        importlib.reload(chat_db)

        assert "Messages" in str(chat_db.CHAT_DB)
        assert str(chat_db.CHAT_DB).endswith("chat.db")
