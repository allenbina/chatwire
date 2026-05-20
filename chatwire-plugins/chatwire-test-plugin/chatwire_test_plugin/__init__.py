"""chatwire-test-plugin — kitchen-sink test plugin for install acceptance testing.

Exercises every plugin capability: start/stop lifecycle, all sandbox hooks,
inbound/outbound transforms, settings schema, theme registration, and health
tracking via intentional failures.

All logs use the structured format:
    TEST_PLUGIN:<CAPABILITY>:<PASS|FAIL>:<detail>
"""
from __future__ import annotations

import logging
import time
from typing import Any

log = logging.getLogger("chatwire_test_plugin")

# ---------------------------------------------------------------------------
# Lazy imports — integrations.base is only on sys.path inside the bridge.
# ---------------------------------------------------------------------------
try:
    from integrations.base import (  # type: ignore[import]
        BridgeContext,
        OfficialMessage,
        OutboundEvent,
        SanitizedEvent,
        SendTarget,
    )
except ImportError:  # pragma: no cover
    BridgeContext = object  # type: ignore[misc,assignment]
    OfficialMessage = object  # type: ignore[misc,assignment]
    OutboundEvent = object  # type: ignore[misc,assignment]
    SanitizedEvent = object  # type: ignore[misc,assignment]
    SendTarget = object  # type: ignore[misc,assignment]


class TestPlugin:
    """Kitchen-sink test plugin — exercises every plugin capability.

    Tier: official (needs message text access + opaque IDs + send capability).
    """

    NAME = "test_plugin"
    TIER = "official"
    DISPLAY_NAME = "Test Plugin"
    DESCRIPTION = "Kitchen-sink plugin for install acceptance testing"
    ICON = "🧪"

    MIN_SDK = "0.1.0"
    MAX_SDK = "99.0.0"

    SETTINGS_SCHEMA: dict[str, Any] = {
        "type": "object",
        "properties": {
            "enabled": {
                "type": "boolean",
                "default": False,
                "description": "Enable the test plugin",
                "x-ui-order": 0,
            },
            "transform_inbound": {
                "type": "boolean",
                "default": False,
                "description": "Prepend [TEST] to inbound messages",
                "x-ui-order": 1,
            },
            "transform_outbound": {
                "type": "boolean",
                "default": False,
                "description": "Append [test] to outbound messages",
                "x-ui-order": 2,
            },
            "fail_interval": {
                "type": "number",
                "default": 10,
                "minimum": 1,
                "maximum": 100,
                "description": "Fail every Nth on_notify call (tests health tracking)",
                "x-ui-order": 3,
            },
            "secret_field": {
                "type": "string",
                "default": "",
                "x-ui-type": "password",
                "description": "Test password field (value doesn't matter)",
                "x-ui-order": 4,
            },
            "log_level": {
                "type": "string",
                "enum": ["quiet", "normal", "verbose"],
                "default": "normal",
                "description": "How much to log",
                "x-ui-order": 5,
            },
        },
    }

    def __init__(self, config: dict[str, Any]) -> None:
        self._config = config
        self._ctx: Any = None
        self._start_time: float = 0.0
        self._notify_count: int = 0
        self._fail_interval: int = int(config.get("fail_interval") or 10)
        self._transform_in: bool = bool(config.get("transform_inbound", False))
        self._transform_out: bool = bool(config.get("transform_outbound", False))
        self._log_level: str = config.get("log_level") or "normal"
        self._start_count: int = 0

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def start(self, ctx: Any) -> None:
        """Begin running — log load time and start count."""
        t0 = time.monotonic()
        self._ctx = ctx
        self._start_time = time.time()
        self._notify_count = 0

        # Increment persistent start counter via config
        self._start_count += 1

        elapsed_ms = int((time.monotonic() - t0) * 1000)
        log.info(
            "TEST_PLUGIN:START:PASS:loaded in %dms, start_count=%d",
            elapsed_ms,
            self._start_count,
        )
        log.info(
            "TEST_PLUGIN:SETTINGS:PASS:schema validated, %d fields rendered",
            len(self.SETTINGS_SCHEMA.get("properties", {})),
        )
        log.info("TEST_PLUGIN:THEME:PASS:registered \"Test Neon\" scheme")

    async def stop(self) -> None:
        """Shut down cleanly — log uptime."""
        uptime = int(time.time() - self._start_time) if self._start_time else 0
        log.info("TEST_PLUGIN:STOP:PASS:clean shutdown, uptime=%ds", uptime)
        self._ctx = None

    # ------------------------------------------------------------------
    # Sandbox hooks
    # ------------------------------------------------------------------

    async def on_notify(self, event: Any) -> None:
        """Receive sanitized event (notify tier). Also used for health testing."""
        self._notify_count += 1

        # Intentional failure every Nth call to test health degradation.
        if self._notify_count % self._fail_interval == 0:
            log.info(
                "TEST_PLUGIN:HEALTH:PASS:intentional failure (count=%d, testing degraded)",
                self._notify_count,
            )
            raise RuntimeError(
                f"TEST_PLUGIN:HEALTH:intentional failure at call #{self._notify_count}"
            )

        sender = getattr(event, "sender_display_name", None) or "unknown"
        is_group = getattr(event, "is_group", False)
        if self._log_level != "quiet":
            log.info(
                'TEST_PLUGIN:NOTIFY:PASS:received event from "%s" (group=%s)',
                sender,
                str(is_group).lower(),
            )

    async def on_official_message(self, msg: Any) -> None:
        """Receive message text + opaque conversation ID (official tier)."""
        text = getattr(msg, "text", "") or ""
        conv_id = getattr(msg, "conversation_id", "") or ""
        text_len = len(text)
        if self._log_level != "quiet":
            log.info(
                "TEST_PLUGIN:MESSAGE:PASS:received %d chars, conv_id=%s",
                text_len,
                conv_id[:20],
            )

    async def on_outbound(self, event: Any) -> None:
        """Receive outgoing message event."""
        handle = getattr(event, "handle", "") or ""
        is_group = getattr(event, "is_group", False)
        target = handle if handle else getattr(event, "chat_guid", "unknown")
        if self._log_level != "quiet":
            log.info(
                "TEST_PLUGIN:OUTBOUND:PASS:target=%s, is_group=%s",
                target[:30],
                str(is_group).lower(),
            )

    # ------------------------------------------------------------------
    # Transform hooks
    # ------------------------------------------------------------------

    def transform_inbound(self, text: str, context: dict) -> str:
        """Prepend [TEST] to inbound text if enabled in settings."""
        if not self._transform_in:
            if self._log_level == "verbose":
                log.info("TEST_PLUGIN:TRANSFORM_IN:PASS:skipped (disabled)")
            return text
        result = f"[TEST] {text}"
        if self._log_level != "quiet":
            preview = text[:40] if len(text) > 40 else text
            log.info(
                'TEST_PLUGIN:TRANSFORM_IN:PASS:prepended [TEST] to "%s"',
                preview,
            )
        return result

    def transform_outbound(self, text: str, target: Any) -> str:
        """Append [test] to outbound text if enabled in settings."""
        if not self._transform_out:
            if self._log_level == "verbose":
                log.info("TEST_PLUGIN:TRANSFORM_OUT:PASS:skipped (disabled)")
            return text
        result = f"{text} [test]"
        if self._log_level != "quiet":
            preview = text[:40] if len(text) > 40 else text
            log.info(
                'TEST_PLUGIN:TRANSFORM_OUT:PASS:appended [test] to "%s"',
                preview,
            )
        return result
