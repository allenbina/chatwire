"""chatwire-ha — DEPRECATED.

This package is no longer maintained.

If you were using chatwire-ha to trigger Home Assistant automations from
iMessage keywords, migrate to one of these alternatives:

- **chatwire-mqtt** (``pip install chatwire-mqtt``): Publishes every inbound
  iMessage to an MQTT broker. Home Assistant has a native MQTT integration —
  create an automation that triggers on the MQTT topic chatwire publishes to.

- **chatwire-webhook** (``pip install chatwire-webhook``): POSTs every inbound
  iMessage as JSON to a URL. Point it at an HA webhook automation trigger
  (Settings → Automations → create automation → Trigger: Webhook).

Both approaches put automation logic in Home Assistant, where it belongs, rather
than in chatwire.

This package remains on PyPI so existing installations do not break on upgrade,
but it will not load any integration or respond to any messages.
"""
