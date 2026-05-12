"""chatwire-ntfy — Push notifications via ntfy.sh for every inbound iMessage.

Install with:
    pipx inject chatwire chatwire-ntfy
    # or: pip install chatwire-ntfy

Then add to config.json:
    {
      "integrations": {
        "chatwire_ntfy": {
          "enabled": true,
          "topic": "my-imessages-abc123",
          "server": "https://ntfy.sh",
          "priority": "default",
          "click_url": "http://localhost:8723"
        }
      }
    }

Or enable via Settings → Plugins → ntfy in the chatwire UI.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Lazy imports: integrations.base is only available inside the chatwire tree.
# ---------------------------------------------------------------------------
try:
    from integrations.base import BridgeContext, InboundMessage, SendTarget  # type: ignore[import]
except ImportError:  # pragma: no cover
    BridgeContext = object  # type: ignore[misc,assignment]
    InboundMessage = object  # type: ignore[misc,assignment]
    SendTarget = None  # type: ignore[misc,assignment]

_MAX_BODY = 200  # characters of message text included in notification body


class NtfyIntegration:
    """Fire an ntfy push notification for every inbound message.

    Notification includes sender name, truncated message preview, and
    an optional click action that opens the chatwire web UI.
    """

    NAME = "chatwire_ntfy"
    TIER = "notify"
    DISPLAY_NAME = "ntfy notifications"
    DESCRIPTION = "Push notifications to your phone via ntfy.sh for every inbound iMessage."
    ICON = "🔔"

    SETTINGS_SCHEMA: dict[str, Any] = {
        "type": "object",
        "properties": {
            "enabled": {
                "type": "boolean",
                "default": False,
                "title": "Enable ntfy notifications",
                "x-ui-order": 0,
            },
            "topic": {
                "type": "string",
                "title": "ntfy topic",
                "description": (
                    "Your ntfy topic name. Use a long, random string for privacy "
                    "on the public server (e.g. my-imessages-xk92mfp3)."
                ),
                "x-ui-placeholder": "my-imessages-abc123",
                "x-ui-order": 1,
            },
            "server": {
                "type": "string",
                "title": "ntfy server URL",
                "description": (
                    "Base URL of the ntfy server. "
                    "Leave as https://ntfy.sh for the public server, or set your self-hosted URL."
                ),
                "default": "https://ntfy.sh",
                "x-ui-placeholder": "https://ntfy.sh",
                "x-ui-order": 2,
            },
            "username": {
                "type": "string",
                "title": "Username (optional)",
                "description": "For ntfy access control. Leave blank for public topics.",
                "default": "",
                "x-ui-order": 3,
            },
            "password": {
                "type": "string",
                "title": "Password (optional)",
                "description": "For ntfy access control.",
                "default": "",
                "x-ui-type": "password",
                "x-ui-order": 4,
            },
            "priority": {
                "type": "string",
                "title": "Notification priority",
                "description": "Controls urgency: min, low, default, high, urgent.",
                "default": "default",
                "enum": ["min", "low", "default", "high", "urgent"],
                "x-ui-order": 5,
            },
            "click_url": {
                "type": "string",
                "title": "Click URL",
                "description": (
                    "URL opened when the user taps the notification. "
                    "Use your Tailscale/LAN URL if accessing chatwire remotely."
                ),
                "default": "http://localhost:8723",
                "x-ui-placeholder": "http://localhost:8723",
                "x-ui-order": 6,
            },
        },
        "required": ["topic"],
    }

    def __init__(self, config: dict[str, Any]) -> None:
        self._topic: str = (config.get("topic") or "").strip()
        self._server: str = (config.get("server") or "https://ntfy.sh").rstrip("/")
        self._username: str = config.get("username") or ""
        self._password: str = config.get("password") or ""
        self._priority: str = config.get("priority") or "default"
        self._click_url: str = (config.get("click_url") or "http://localhost:8723").rstrip("/")
        self._client: httpx.AsyncClient | None = None

    async def start(self, ctx: Any) -> None:
        if not self._topic:
            raise ValueError("chatwire_ntfy: 'topic' is required")
        auth = (self._username, self._password) if self._username else None
        self._client = httpx.AsyncClient(auth=auth, timeout=10.0)
        log.info("ntfy integration started — posting to %s/%s", self._server, self._topic)

    async def stop(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None
        log.info("ntfy integration stopped")

    async def on_inbound(self, msg: Any) -> None:
        """Send an ntfy push notification for each inbound message."""
        if self._client is None:
            return

        # Build notification body
        text = (getattr(msg, "text", None) or "").strip()
        if not text:
            # Attachment-only message
            body = "[photo]" if getattr(msg, "has_attachments", False) else "(empty)"
        elif len(text) > _MAX_BODY:
            body = text[:_MAX_BODY] + "…"
        else:
            body = text

        sender = getattr(msg, "sender_name", None) or getattr(msg, "handle", "Unknown")
        url = f"{self._server}/{self._topic}"
        headers: dict[str, str] = {
            "Title": sender,
            "Priority": self._priority,
        }
        if self._click_url:
            headers["Click"] = self._click_url

        try:
            r = await self._client.post(url, content=body.encode(), headers=headers)
            if r.status_code >= 400:
                log.warning("ntfy POST %s -> HTTP %d: %s", url, r.status_code, r.text[:200])
        except (httpx.HTTPError, asyncio.TimeoutError) as exc:
            log.warning("ntfy POST failed: %s: %s", type(exc).__name__, exc)
