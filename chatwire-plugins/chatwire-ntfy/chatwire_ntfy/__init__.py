"""chatwire-ntfy — push notifications via ntfy.sh or self-hosted ntfy.

This is a chatwire integration plugin. Install it into chatwire's environment:

    pipx inject chatwire chatwire-ntfy

Once installed, an "ntfy notifications" accordion section appears in the
chatwire web Settings page automatically.

On each inbound iMessage (not from you), this integration POSTs a
notification to:

    {server_url}/{topic}

using the ntfy HTTP API. You can point this at https://ntfy.sh for the free
public server or at any self-hosted ntfy instance.
"""
from __future__ import annotations

import logging
from typing import Any

import httpx

log = logging.getLogger("chatwire.ntfy")


class NtfyIntegration:
    NAME = "ntfy"
    DISPLAY_NAME = "ntfy notifications"
    DESCRIPTION = "Push notifications via ntfy.sh or self-hosted ntfy"
    ICON = "🔔"

    SETTINGS_SCHEMA = {
        "type": "object",
        "properties": {
            "enabled": {
                "type": "boolean",
                "default": False,
                "title": "Enable ntfy notifications",
                "description": "Send a push notification for every inbound iMessage.",
                "x-ui-order": 0,
            },
            "server_url": {
                "type": "string",
                "default": "https://ntfy.sh",
                "title": "ntfy server URL",
                "description": (
                    "Base URL of your ntfy server (no trailing slash). "
                    "Use https://ntfy.sh for the free public server or your "
                    "own self-hosted instance."
                ),
                "x-ui-placeholder": "https://ntfy.sh",
                "x-ui-order": 1,
            },
            "topic": {
                "type": "string",
                "title": "Topic",
                "description": (
                    "ntfy topic name. Subscribe to the same topic in the ntfy "
                    "app to receive notifications. Keep it secret if using the "
                    "public server — anyone who knows the topic can subscribe."
                ),
                "x-ui-placeholder": "my-chatwire-alerts",
                "x-ui-order": 2,
            },
            "auth_token": {
                "type": "string",
                "title": "Auth token (optional)",
                "description": (
                    "Bearer token for self-hosted ntfy instances with access "
                    "control enabled. Leave blank for public ntfy.sh topics."
                ),
                "x-ui-type": "password",
                "x-ui-placeholder": "tk_...",
                "x-ui-order": 3,
            },
            "notify_mode": {
                "type": "string",
                "enum": ["all", "whitelist_only"],
                "default": "all",
                "title": "Notify for",
                "description": (
                    "'all' fires for every inbound message; 'whitelist_only' "
                    "fires only for handles and groups in your relay whitelist."
                ),
                "x-ui-order": 4,
            },
            "include_body": {
                "type": "boolean",
                "default": True,
                "title": "Include message text in notification",
                "description": (
                    "When enabled, the notification body shows the first 200 "
                    "characters of the message. Disable for privacy (the "
                    "notification will say 'New message' instead)."
                ),
                "x-ui-order": 5,
            },
        },
    }

    def __init__(self, config: dict[str, Any]) -> None:
        self._config = config
        self._server_url: str = (config.get("server_url") or "https://ntfy.sh").rstrip("/")
        self._topic: str = config.get("topic") or ""
        self._auth_token: str = config.get("auth_token") or ""
        self._notify_mode: str = config.get("notify_mode") or "all"
        self._include_body: bool = bool(config.get("include_body", True))
        self._ctx: Any = None
        self._client: httpx.AsyncClient | None = None

    async def start(self, ctx: Any) -> None:  # ctx: BridgeContext
        self._ctx = ctx
        headers: dict[str, str] = {}
        if self._auth_token:
            headers["Authorization"] = f"Bearer {self._auth_token}"
        self._client = httpx.AsyncClient(
            headers=headers,
            timeout=10.0,
        )
        log.info(
            "ntfy integration started; posting to %s/%s (mode=%s)",
            self._server_url,
            self._topic,
            self._notify_mode,
        )

    async def stop(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None
        log.info("ntfy integration stopped")

    async def on_inbound(self, msg: Any) -> None:  # msg: InboundMessage
        # Never notify for outgoing messages (sent from this machine or
        # iCloud-synced devices sharing the same account).
        if msg.is_from_me:
            return

        # Whitelist filter: if notify_mode is 'whitelist_only', only fire
        # for handles/groups that are in the relay scope whitelist.
        if self._notify_mode == "whitelist_only" and self._ctx is not None:
            scope = self._ctx.relay_scope()
            allowed_handles: set[str] = scope.get("handles", set())
            allowed_groups: set[str] = scope.get("groups", set())
            handle_lc = msg.handle.lower() if msg.handle else ""
            in_handles = handle_lc in {h.lower() for h in allowed_handles}
            in_groups = bool(msg.chat_guid) and msg.chat_guid in allowed_groups
            if not in_handles and not in_groups:
                log.debug(
                    "ntfy: skipping %s (not in whitelist)", msg.handle
                )
                return

        await self._post_notification(msg)

    async def _post_notification(self, msg: Any) -> None:
        if self._client is None:
            return
        if not self._topic:
            log.warning("ntfy: topic not configured, dropping notification")
            return

        # Build notification title from the contact name or handle.
        if self._ctx is not None:
            display_name = self._ctx.name_for(msg.handle)
        else:
            display_name = None
        title = display_name or msg.handle or "iMessage"

        # Optionally include the message body.
        if self._include_body and msg.text:
            body = msg.text[:200]
        elif msg.attachments:
            body = f"📎 {len(msg.attachments)} attachment(s)"
        else:
            body = "New message"

        url = f"{self._server_url}/{self._topic}"
        ntfy_headers = {
            "Title": title,
            "Priority": "default",
            "Tags": "iphone,speech_balloon",
        }

        try:
            r = await self._client.post(url, content=body.encode("utf-8"), headers=ntfy_headers)
            if r.status_code >= 400:
                log.warning(
                    "ntfy POST %s -> %d %s", url, r.status_code, r.text[:200]
                )
            else:
                log.debug("ntfy notification sent (status %d)", r.status_code)
        except httpx.HTTPError as exc:
            # Don't propagate — a flaky ntfy server shouldn't stall the bridge.
            log.warning("ntfy POST failed: %s: %s", type(exc).__name__, exc)
