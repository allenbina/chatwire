# Plugins

chatwire ships with a small core — reading and sending messages. Everything else is a plugin you can install or ignore.

## Available plugins

| Plugin | What it does | Package |
|--------|-------------|---------|
| [Stats](stats.md) | Message statistics and charts in the sidebar | built-in |
| [Smart Notifications](smart-notifications.md) | Priority-based push filtering | built-in |
| [Home Assistant](ha.md) | HA entity control and message-triggered automations | `chatwire-ha` |
| [MQTT](mqtt.md) | Publish messages to an MQTT broker | `chatwire-mqtt` |
| [XMPP](xmpp.md) | Bridge messages to XMPP/Jabber | `chatwire-xmpp` |
| [MCP Server](mcp.md) | Expose messages to AI agents via Model Context Protocol | built-in |
| [Tinfoil](tinfoil.md) | End-to-end encryption for message content | built-in |
| [Popout](popout.md) | Detachable chat windows | built-in |
| [Favorites](favorites.md) | Pin conversations to the top of your sidebar | built-in |
| [Export](export.md) | Export conversations as JSON, CSV, or PDF | built-in |
| [Content Filter](content-filter.md) | Block or redact message content by pattern | built-in |
| Telegram | Bridge messages to Telegram | `chatwire-telegram` |
| Apprise | Multi-channel notifications via apprise (ntfy, Slack, etc.) | `chatwire-apprise` (not yet on PyPI) |

## Installing a plugin

```bash
# Built-in plugins are already available — just enable in Settings → Plugins.

# External plugins install via pipx inject:
pipx inject chatwire chatwire-ha
```

Then restart chatwire and enable the plugin in **Settings → Plugins**.

## Building your own

See the [Plugin SDK](../dev/plugin-sdk.md) guide for the full development reference.
