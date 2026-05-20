# API reference

chatwire's web server exposes a REST API, an SSE stream for real-time updates, and an MCP stdio server for LLM agent access.

!!! note "Scope of this document"
    This documents the stable v1 API. For the full surface including UI endpoints, see `/docs` on a running instance.

## Base URL

Default: `http://localhost:8723`

Configure port in `~/.chatwire/config.json`:
```json
{ "web": { "port": 8723 } }
```

## Authentication

When no password is set, all endpoints are open. When a password is set:

- **Browser sessions** — cookie-based (set by `/login`); 30-day sliding expiry
- **API clients** — Bearer token: `Authorization: Bearer cwk_<hex>`

Generate API keys from **Settings → Security → API Keys**.

Scopes:

- `trigger_actions` — fire automation rules
- `read_conversations` — read conversations and messages
- `send_messages` — send messages
- `manage_settings` — read/write configuration
- `mcp` — access MCP tools

Endpoints requiring specific scopes are noted below.

## Health

### `GET /healthz`

Basic alive check. Returns 200 when the web server is running.

```json
{"ok": true, "version": "abc1234", "release": "1.14.0"}
```

### `GET /api/heartbeat`

Detailed health including bridge liveness.

```json
{
  "ok": true,
  "ts": 1715900000.0,
  "bridge_alive": true,
  "last_heartbeat": 1715899998.0,
  "last_message_ts": "2026-05-16T14:30:00Z"
}
```

| Field | Type | Description |
|-------|------|-------------|
| `ok` | bool | Always true when the web server responds |
| `ts` | float | Current server unix timestamp |
| `bridge_alive` | bool | True if bridge heartbeat is < 10s old |
| `last_heartbeat` | float or null | Unix timestamp of last bridge poll |
| `last_message_ts` | string or null | Timestamp of most recent message |

### `GET /version`

```json
{"release": "1.14.0", "build": "abc1234"}
```

## Conversations

### `GET /api/v1/conversations`

List recent conversations.

Query params:

- `limit` (int, default 50) — max conversations to return
- `offset` (int, default 0) — pagination offset

Response:
```json
{
  "conversations": [
    {
      "handle": "+15551234567",
      "last_message": "Are you around?",
      "last_message_ts": "2026-05-16T14:00:00Z",
      "unread_count": 2
    }
  ]
}
```

### `GET /api/v1/messages`

Get messages for a handle.

Query params:

- `handle` (string) — the contact handle
- `since` (string, ISO timestamp) — return messages newer than this
- `limit` (int, default 100) — messages to return

## Sending

### `POST /api/v1/send` (requires `send_messages` scope)

Send a message to a handle.

Request body:
```json
{
  "handle": "+15551234567",
  "text": "Hello!"
}
```

Response:
```json
{"ok": true, "status": "sent", "hint": null, "service": "iMessage"}
```

## Automation rules

### `GET /api/v1/automations`

List all automation rules.

```json
[
  {
    "id": "rule-001",
    "name": "Urgent from Alice",
    "enabled": true,
    "trigger": "on_inbound",
    "conditions": "from:Alice AND contains:urgent",
    "action": {"type": "auto_reply", "body": "On my way!"}
  }
]
```

### `POST /api/v1/automations`

Create a new rule. Returns the created rule with its assigned `id`.

### `PUT /api/v1/automations/{id}`

Update a rule.

### `DELETE /api/v1/automations/{id}`

Delete a rule.

## SSE streams

### `GET /events`

Legacy SSE stream. Streams raw `mirror.jsonl` entries as they are written by the bridge.

### `GET /api/ui/logs/stream`

SSE stream of structured log entries for the web UI log viewer. Connect and keep the connection open to receive real-time events.

Each event is a JSON object:

```
data: {"ts": "2026-05-16T14:00:00Z", "source": "bridge", "level": "info", "msg": "new message from Alice"}
```

The React frontend subscribes to this stream to invalidate TanStack Query caches when new messages arrive.

## UI-specific endpoints

### `GET /api/ui/stats`

Message statistics (requires Stats plugin enabled).

```json
{
  "hour_counts": [0, 5, 12, ...],
  "dow_counts": [120, 180, ...],
  "top_groups": [{"name": "Family", "count": 500}],
  "date_range": {"start": "2026-01-01", "end": "2026-05-16"}
}
```

### `GET /api/ui/themes`

List available themes for the picker.

```json
{
  "themes": ["dracula", "catppuccin-mocha", ...],
  "current": "dracula"
}
```

## MCP tools

The MCP stdio server exposes these tools to LLM clients. Start with `chatwire mcp`.

| Tool | Description | Scope |
|------|-------------|-------|
| `list_conversations` | List recent conversations | `read_conversations` |
| `get_messages` | Get messages in a conversation | `read_conversations` |
| `send_message` | Send an iMessage or SMS | `send_messages` |
| `search_messages` | Full-text search | `read_conversations` |
| `get_contact` | Look up a contact | `read_conversations` |
| `list_whitelist` | List whitelisted contacts | `read_conversations` |

See [MCP integration guide](../guide/mcp.md) for setup and authentication.
