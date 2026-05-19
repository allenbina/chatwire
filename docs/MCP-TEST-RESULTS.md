# MCP Test Results — 2026-05-19

Tested against: mbair (192.168.50.89), chatwire v1.15.0, Python 3.14  
Test method: SSH from plinux, direct Python subprocess + curl  
Tester: Claude (headless agent, Task 3 from HANDOFF-batch-2026-05-19.md)

---

## Environment

- chatwire binary: `/Users/allen/.local/bin/chatwire` (pipx)
- Web server: running (`localhost:8723`, `pgrep` PIDs 80488 + 81738)
- `healthz`: `{"ok":true,"version":"1779123852","release":"1.15.0"}` — OK
- chat.db: `/Users/allen/Library/Messages/chat.db` — 24,811 messages, 1,949 chats
- FTS5 sidecar: `~/.chatwire/search_fts.db` — 24,741 rows, last_rowid 41206

---

## Tool Status Summary

| Tool | Enabled in config | Scope | Result |
|---|---|---|---|
| `list_conversations` | yes (v1 list) | mcp:read | BROKEN — `No module named 'push'` |
| `read_messages` | yes (v1 list) | mcp:read | BROKEN — `No module named 'push'` |
| `search_messages` | yes (v1 list) | mcp:read | BROKEN — `NoneType has no attr 'lower'` |
| `send_message` | yes (v1 list) | mcp:send | SCOPE DENIED (correct — mcp:send not in config) |
| `send_message_to_group` | no (v1 list) | mcp:send | DISABLED + SCOPE DENIED |
| `confirm_send` | no (v1 list) | mcp:send | DISABLED + SCOPE DENIED |
| `resolve_contact` | no (v1 list) | mcp:contacts | WORKS (tested) |
| `get_unread_summary` | no (v1 list) | mcp:read | BROKEN — `No module named 'push'` |
| `get_status` | no (v1 list) | mcp:meta | BROKEN — `_TokenBucket has no attr '_capacity'` |
| `draft_message` | no (v1 list) | mcp:meta | WORKS (tested) |

---

## Transport Status

### stdio (`chatwire mcp`)

**BROKEN — mcp package not installed**

```
chatwire mcp: The `mcp` package is required to run the MCP server.
Install it with: pip install mcp
Install with: pip install 'chatwire[mcp]'
```

The `mcp` extra is not installed in the pipx venv. The `mcp` PyPI package is absent from `/Users/allen/.local/pipx/venvs/chatwire/lib/python3.14/site-packages/`.

Fix: `pipx inject chatwire mcp` (or `pipx install 'chatwire[mcp]'` on reinstall).

### HTTP/SSE (`/mcp/sse`, `/mcp/`)

**NOT MOUNTED — falls through to SPA catch-all**

The `/mcp/` sub-app is gated behind an `ImportError` check in `web/main.py:_maybe_mount_mcp_sse()`. Because the `mcp` package is missing, `create_mcp_sse_app()` raises `ImportError`, the mount is skipped, and all `/mcp/*` requests return HTTP 200 with the React SPA HTML.

Log evidence from `~/Library/Logs/chatwire/web-stderr.log`:
```
2026-05-18 10:06:30 chatwire.web WARNING MCP SSE: 'mcp' package not installed — skipping HTTP transport
```

The v1.15.0 startup (2026-05-18 17:04) has no MCP log lines in stderr, which means the same silent skip occurs but the warning wasn't emitted — likely a logging config change between builds.

---

## Tool Test Results (Direct Python)

All tool tests run via `/Users/allen/.local/pipx/venvs/chatwire/bin/python` with `sys.path` pointed at the venv's site-packages.

### resolve_contact — WORKS

```json
{
  "query": "Jamie",
  "matches": [
    {"handle": "+13235717248", "name": "Jamie Dad Group", "score": 80},
    {"handle": "+18057661200", "name": "Jamie B Work", "score": 80},
    {"handle": "+14244229049", "name": "Jamie?!  Text Chain", "score": 80},
    {"handle": "+14696820151", "name": "Jamie Williams", "score": 80},
    {"handle": "williamsja38@gmail.com", "name": "Jamie Williams", "score": 80}
  ]
}
```

Fuzzy match returns 5 contacts named "Jamie". Contact DB has 2,053 handles.

### draft_message — WORKS

```json
{
  "would_send_to": "+14696820151",
  "text": "Test message from MCP test",
  "text_length": 26,
  "estimated_service": "iMessage (SMS fallback if unregistered)",
  "warnings": [],
  "would_require_confirmation": false
}
```

No side effects — correctly previews without sending.

### list_conversations — BROKEN

```
ModuleNotFoundError: No module named 'push'
```

`tool_list_conversations` imports `web.main.list_conversations`. `web/main.py` line 2743 does `from push import build_push_payload` but `push.py` lives at `web/push.py`, not at the top-level package root. Same bug is present in the chatwire-dev source at `web/main.py:2772`.

Affected tools: `list_conversations`, `read_messages`, `get_unread_summary` — all route through `web.main`.

### read_messages — BROKEN

Same root cause as `list_conversations`: `from push import` fails on import of `web.main`.

### search_messages — BROKEN

**Two bugs:**

1. **FTS5 contentless table returns all-NULL rows.** The FTS5 sidecar schema uses `content=''` (contentless mode), which means row data is not stored — only the index. Querying `fts_messages MATCH 'hello'` returns 40 rows but every row has `(None, None, None, None, None)`. The `search()` function returns these null-filled dicts.

2. **None handle not guarded in contact filter.** `tool_search_messages` line 407:
   ```python
   if allowed is not None and row["handle"].lower() not in allowed:
   ```
   Crashes with `AttributeError: 'NoneType' object has no attribute 'lower'` when `row["handle"]` is `None` (which is always true given bug #1, and would also occur for outbound messages in the LIKE fallback path).

   Fix: `if allowed is not None and (row["handle"] or "").lower() not in allowed:`

### get_status — BROKEN

```
AttributeError: '_TokenBucket' object has no attribute '_capacity'
```

`tool_get_status` references `_rate_bucket._capacity`, but `_TokenBucket` in `chat_send.py` uses `_rate` as the attribute name, not `_capacity`. The attribute reference in the MCP integration is stale.

Fix in `integrations/mcp/__init__.py` line 518: change `_rate_bucket._capacity` → `_rate_bucket._rate`.

### get_unread_summary — BROKEN

```
ModuleNotFoundError: No module named 'push'
```

Same root cause as `list_conversations`.

### send_message / send_message_to_group / confirm_send — SCOPE DENIED (correct)

The config has `scopes: ["mcp:read", "mcp:meta", "mcp:contacts"]` — `mcp:send` is intentionally absent. Scope enforcement correctly blocks all three send tools:

```
Tool 'send_message' requires scope 'mcp:send' which is not granted.
```

`confirm_send` was NOT tested with a real draft (no live send test). The scope layer prevents it from executing regardless.

---

## Config Issues

The config uses the legacy v1 `enabled_tools` list format:

```json
"enabled_tools": ["send_message", "read_messages", "list_conversations", "search_messages"]
```

This is the pre-v2 config shape. The v2 MCP integration (`_is_tool_enabled`) falls back to checking this list when `tools` key is absent, so 6 tools (`resolve_contact`, `get_unread_summary`, `get_status`, `draft_message`, `send_message_to_group`, `confirm_send`) show as `enabled=False`.

The v2 config shape would use per-tool objects under `tools: {}`. Migration to v2 format is needed to enable the full tool set.

---

## Scope Enforcement Test

Scope enforcement works correctly. Tested:

- `granted_scopes()` returns `{'mcp:read', 'mcp:meta', 'mcp:contacts'}` (from config)
- `check_scope("send_message", granted)` → denied
- `check_scope("confirm_send", granted)` → denied  
- `check_scope("draft_message", granted)` → allowed (mcp:meta present)
- `check_scope("resolve_contact", granted)` → allowed (mcp:contacts present)

The scope gating is implemented correctly in `integrations/mcp/__init__.py`. No bypasses found.

---

## Bugs Found (summary for filing)

| # | Severity | Location | Description |
|---|---|---|---|
| 1 | Critical | `web/main.py:2743` (also dev:2772) | `from push import` — wrong import path; should be `from web.push import` |
| 2 | Critical | `integrations/mcp/__init__.py` | `mcp` package not in pipx venv (`pip install 'chatwire[mcp]'` needed) |
| 3 | High | `integrations/mcp/fts_index.py` | FTS5 `content=''` schema makes all MATCH results NULL — contentless mode doesn't preserve row data |
| 4 | Medium | `integrations/mcp/__init__.py:407` | `row["handle"].lower()` crashes on None handle in search_messages contact filter |
| 5 | Low | `integrations/mcp/__init__.py:518` | `_rate_bucket._capacity` should be `_rate_bucket._rate` |
| 6 | Low | `~/.chatwire/config.json` | v1 `enabled_tools` list disables 6 tools that should be enabled; migrate to v2 per-tool config |

---

## What Was NOT Tested

- `confirm_send` with a real draft (intentionally skipped — would send a real message)
- HTTP/SSE MCP transport with valid bearer token (route never mounts due to missing `mcp` package)
- Streamable HTTP (2025 spec) transport
- Plugin tool injection via MCP
- MCP with `--read-only` flag
- `send_message_to_group` (disabled + scope denied)
- Contact whitelist filter actually filtering results (search is broken upstream)
