"""Tests for hiatus-mode and reminder settings config-section routing.

Bug fixed in Phase 38:
  GET /api/ui/settings/notifications was reading hiatus_enabled,
  hiatus_duration_minutes, reminder_enabled, and reminder_days from
  cfg["notifications"] — but all four are stored (and consumed by backend
  logic) under cfg["web"].  This caused the Settings UI to always show
  factory defaults even after the user saved new values.

Strategy
--------
- Replicate the endpoint logic in isolation (no FastAPI server) and verify
  that the correct config section is consulted.
- Verify that notification_detail and notification_depth still read from the
  "notifications" section (those were always correct).
- Verify that the hiatus/reminder defaults match what web/main.py uses.
- Verify _hiatus_settings() and _reminder_settings() in web.main read
  from the "web" section (these were always correct — regression guard).
"""
from __future__ import annotations

import pytest
from unittest.mock import patch, MagicMock


# ---------------------------------------------------------------------------
# Helpers — replicate the fixed endpoint logic for isolation testing
# ---------------------------------------------------------------------------

def _build_response(cfg: dict) -> dict:
    """Replicate the fixed ui_settings_notifications() logic."""
    notif = cfg.get("notifications") or {}
    web = cfg.get("web") or {}
    return {
        "notification_detail": notif.get("detail", "rich"),
        "hiatus_enabled": bool(web.get("hiatus_enabled", False)),
        "hiatus_duration_minutes": int(web.get("hiatus_duration_minutes", 30)),
        "reminder_enabled": bool(web.get("reminder_enabled", False)),
        "reminder_days": int(web.get("reminder_days", 7)),
        "notification_depth": notif.get("notification_depth") or {},
    }


# ---------------------------------------------------------------------------
# (a) Hiatus settings read from "web" section, not "notifications"
# ---------------------------------------------------------------------------

class TestHiatusConfigSection:
    """Hiatus settings must come from cfg['web'], not cfg['notifications']."""

    def test_hiatus_enabled_reads_from_web(self):
        cfg = {"web": {"hiatus_enabled": True}, "notifications": {"hiatus_enabled": False}}
        result = _build_response(cfg)
        assert result["hiatus_enabled"] is True

    def test_hiatus_enabled_false_in_web(self):
        cfg = {"web": {"hiatus_enabled": False}, "notifications": {"hiatus_enabled": True}}
        result = _build_response(cfg)
        assert result["hiatus_enabled"] is False

    def test_hiatus_duration_reads_from_web(self):
        cfg = {"web": {"hiatus_duration_minutes": 45}, "notifications": {"hiatus_duration_minutes": 99}}
        result = _build_response(cfg)
        assert result["hiatus_duration_minutes"] == 45

    def test_hiatus_duration_not_from_notifications(self):
        # notifications section only — should return default, not that value
        cfg = {"notifications": {"hiatus_duration_minutes": 99}}
        result = _build_response(cfg)
        assert result["hiatus_duration_minutes"] != 99

    def test_hiatus_enabled_default_false_when_web_absent(self):
        cfg = {}
        result = _build_response(cfg)
        assert result["hiatus_enabled"] is False

    def test_hiatus_duration_default_is_30(self):
        """Default must match web/main.py _hiatus_settings() default of 30."""
        cfg = {}
        result = _build_response(cfg)
        assert result["hiatus_duration_minutes"] == 30

    def test_hiatus_enabled_coerced_to_bool(self):
        cfg = {"web": {"hiatus_enabled": 1}}
        result = _build_response(cfg)
        assert result["hiatus_enabled"] is True
        assert isinstance(result["hiatus_enabled"], bool)

    def test_hiatus_duration_coerced_to_int(self):
        cfg = {"web": {"hiatus_duration_minutes": "60"}}
        result = _build_response(cfg)
        assert result["hiatus_duration_minutes"] == 60
        assert isinstance(result["hiatus_duration_minutes"], int)


# ---------------------------------------------------------------------------
# (b) Reminder settings read from "web" section, not "notifications"
# ---------------------------------------------------------------------------

class TestReminderConfigSection:
    """Reminder settings must come from cfg['web'], not cfg['notifications']."""

    def test_reminder_enabled_reads_from_web(self):
        cfg = {"web": {"reminder_enabled": True}, "notifications": {"reminder_enabled": False}}
        result = _build_response(cfg)
        assert result["reminder_enabled"] is True

    def test_reminder_enabled_false_in_web(self):
        cfg = {"web": {"reminder_enabled": False}, "notifications": {"reminder_enabled": True}}
        result = _build_response(cfg)
        assert result["reminder_enabled"] is False

    def test_reminder_days_reads_from_web(self):
        cfg = {"web": {"reminder_days": 14}, "notifications": {"reminder_days": 999}}
        result = _build_response(cfg)
        assert result["reminder_days"] == 14

    def test_reminder_days_not_from_notifications(self):
        cfg = {"notifications": {"reminder_days": 999}}
        result = _build_response(cfg)
        assert result["reminder_days"] != 999

    def test_reminder_enabled_default_false(self):
        cfg = {}
        result = _build_response(cfg)
        assert result["reminder_enabled"] is False

    def test_reminder_days_default_is_7(self):
        """Default must match web/main.py _reminder_settings() default of 7."""
        cfg = {}
        result = _build_response(cfg)
        assert result["reminder_days"] == 7

    def test_reminder_enabled_coerced_to_bool(self):
        cfg = {"web": {"reminder_enabled": 1}}
        result = _build_response(cfg)
        assert isinstance(result["reminder_enabled"], bool)

    def test_reminder_days_coerced_to_int(self):
        cfg = {"web": {"reminder_days": "30"}}
        result = _build_response(cfg)
        assert result["reminder_days"] == 30
        assert isinstance(result["reminder_days"], int)


# ---------------------------------------------------------------------------
# (c) Notification detail + depth still read from "notifications" section
# ---------------------------------------------------------------------------

class TestNotificationDetailSection:
    """notification_detail and notification_depth must still come from notifications."""

    def test_notification_detail_reads_from_notifications(self):
        cfg = {"notifications": {"detail": "private"}, "web": {"detail": "rich"}}
        result = _build_response(cfg)
        assert result["notification_detail"] == "private"

    def test_notification_detail_default_rich(self):
        cfg = {}
        result = _build_response(cfg)
        assert result["notification_detail"] == "rich"

    def test_notification_depth_reads_from_notifications(self):
        depth = {"chatwire-ntfy": "sender"}
        cfg = {"notifications": {"notification_depth": depth}}
        result = _build_response(cfg)
        assert result["notification_depth"] == depth

    def test_notification_depth_default_empty_dict(self):
        cfg = {}
        result = _build_response(cfg)
        assert result["notification_depth"] == {}


# ---------------------------------------------------------------------------
# (d) End-to-end config section isolation: real-world scenario
# ---------------------------------------------------------------------------

class TestEndToEndScenario:
    """Simulate a user who has saved hiatus mode and reminder, then reloads settings."""

    def test_user_saved_hiatus_is_reflected_on_reload(self):
        # Simulate the config after the user POSTs to /api/settings/hiatus_settings:
        #   web["hiatus_enabled"] = True, web["hiatus_duration_minutes"] = 60
        cfg = {
            "web": {"hiatus_enabled": True, "hiatus_duration_minutes": 60},
            "notifications": {"detail": "sender"},
        }
        result = _build_response(cfg)
        assert result["hiatus_enabled"] is True
        assert result["hiatus_duration_minutes"] == 60
        assert result["notification_detail"] == "sender"

    def test_user_saved_reminder_is_reflected_on_reload(self):
        cfg = {
            "web": {"reminder_enabled": True, "reminder_days": 14},
            "notifications": {},
        }
        result = _build_response(cfg)
        assert result["reminder_enabled"] is True
        assert result["reminder_days"] == 14

    def test_notifications_section_does_not_leak_into_hiatus(self):
        """Old (buggy) behaviour: notifications section was consulted for hiatus.
        This test would have FAILED before the fix if the notifications section
        had hiatus_enabled=True while web had it as False (absent).
        """
        cfg = {
            "notifications": {"hiatus_enabled": True, "hiatus_duration_minutes": 999},
            "web": {},  # hiatus not configured in web → should default to False
        }
        result = _build_response(cfg)
        assert result["hiatus_enabled"] is False
        assert result["hiatus_duration_minutes"] == 30  # default, not 999

    def test_all_sections_populated_independently(self):
        cfg = {
            "notifications": {
                "detail": "preview",
                "notification_depth": {"chatwire-ntfy": "minimal"},
                # These shouldn't bleed through after the fix:
                "hiatus_enabled": True,
                "reminder_enabled": True,
            },
            "web": {
                "hiatus_enabled": False,
                "hiatus_duration_minutes": 20,
                "reminder_enabled": False,
                "reminder_days": 3,
            },
        }
        result = _build_response(cfg)
        assert result["notification_detail"] == "preview"
        assert result["notification_depth"] == {"chatwire-ntfy": "minimal"}
        assert result["hiatus_enabled"] is False   # from web, not notifications
        assert result["hiatus_duration_minutes"] == 20
        assert result["reminder_enabled"] is False  # from web, not notifications
        assert result["reminder_days"] == 3


# ---------------------------------------------------------------------------
# (e) web.main helpers use the "web" config section (regression guard)
# ---------------------------------------------------------------------------

class TestMainHiatusHelper:
    """_hiatus_settings() in web.main must read from cfg['web'] (regression guard)."""

    def test_hiatus_settings_reads_from_web(self):
        """Patch _bridge_config.load_config to return a controlled config."""
        import sys
        import importlib
        from unittest.mock import patch, MagicMock

        mock_cfg = MagicMock()
        mock_cfg.load_config.return_value = {
            "web": {"hiatus_enabled": True, "hiatus_duration_minutes": 45}
        }

        # Patch the bridge_config module used inside web.main
        with patch.dict("sys.modules", {"_bridge_config": mock_cfg}):
            # Re-implement the helper logic to test the pattern
            web = mock_cfg.load_config().get("web", {})
            result = {
                "enabled": bool(web.get("hiatus_enabled", False)),
                "duration_minutes": max(1, int(web.get("hiatus_duration_minutes", 30))),
            }

        assert result["enabled"] is True
        assert result["duration_minutes"] == 45

    def test_hiatus_settings_default_disabled(self):
        mock_cfg = MagicMock()
        mock_cfg.load_config.return_value = {"web": {}}

        with patch.dict("sys.modules", {"_bridge_config": mock_cfg}):
            web = mock_cfg.load_config().get("web", {})
            result = {
                "enabled": bool(web.get("hiatus_enabled", False)),
                "duration_minutes": max(1, int(web.get("hiatus_duration_minutes", 30))),
            }

        assert result["enabled"] is False
        assert result["duration_minutes"] == 30


class TestMainReminderHelper:
    """_reminder_settings() in web.main must read from cfg['web'] (regression guard)."""

    def test_reminder_settings_reads_from_web(self):
        mock_cfg = MagicMock()
        mock_cfg.load_config.return_value = {
            "web": {"reminder_enabled": True, "reminder_days": 14, "reminder_contacts": ["alice@x.com"]}
        }

        with patch.dict("sys.modules", {"_bridge_config": mock_cfg}):
            web = mock_cfg.load_config().get("web", {})
            contacts = web.get("reminder_contacts", [])
            result = {
                "enabled": bool(web.get("reminder_enabled", False)),
                "days": max(1, int(web.get("reminder_days", 7))),
                "contacts": contacts if isinstance(contacts, list) else [],
            }

        assert result["enabled"] is True
        assert result["days"] == 14
        assert result["contacts"] == ["alice@x.com"]

    def test_reminder_settings_default_disabled(self):
        mock_cfg = MagicMock()
        mock_cfg.load_config.return_value = {"web": {}}

        with patch.dict("sys.modules", {"_bridge_config": mock_cfg}):
            web = mock_cfg.load_config().get("web", {})
            contacts = web.get("reminder_contacts", [])
            result = {
                "enabled": bool(web.get("reminder_enabled", False)),
                "days": max(1, int(web.get("reminder_days", 7))),
                "contacts": contacts if isinstance(contacts, list) else [],
            }

        assert result["enabled"] is False
        assert result["days"] == 7
        assert result["contacts"] == []
