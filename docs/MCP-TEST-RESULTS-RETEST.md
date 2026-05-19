# MCP Test Results — Retest 2026-05-19

Retested after applying 5 bug fixes from MCP-TEST-RESULTS.md.  
Test method: SSH from plinux to mbair (192.168.50.89), direct Python subprocess.  
Files patched in pipx venv: `web/main.py`, `web/auth.py`, `integrations/mcp/__init__.py`, `integrations/mcp/fts_index.py`.

---

## Fixes Applied

| # | Bug | Fix |
|---|---|---|
| 1 | `from push import` wrong import path in `web/main.py:2772` | Changed to `from web.push import` |
| 2 | `mcp` package missing from pipx venv | `python3 -m pipx inject chatwire mcp` on mbair |
| 3 | FTS5 contentless schema returns NULL text rows | `fts_index.py` `search()` now ATTACHes `chat.db` and JOINs `message` table on `rowid_orig` to retrieve actual text |
| 4 | `row["handle"].lower()` crashes on None handle | Changed to `(row["handle"] or "").lower()` in `integrations/mcp/__init__.py:407` |
| 5 | `_rate_bucket._capacity` wrong attribute; `_fuse.is_active()` / `_fuse.remaining_s()` non-existent methods | Changed `_capacity` → `_rate`; replaced `is_active()` + `remaining_s()` calls with `_fuse.status()` dict lookups |

Note on Bug 5: the original test results documented only `_capacity` → `_rate`. During retesting, `_fuse.is_active()` and `_fuse.remaining_s()` were also found to be non-existent on `_FuseState` (no such methods in `chat_send.py`). Both issues fixed as part of Bug 5.

---

## Tool Status After Fix

| Tool | Enabled | Scope | Result |
|---|---|---|---|
| `list_conversations` | yes | mcp:read | WORKS |
| `read_messages` | yes | mcp:read | WORKS |
| `search_messages` | yes | mcp:read | WORKS |
| `get_unread_summary` | no (v1 config) | mcp:read | WORKS |
| `get_status` | no (v1 config) | mcp:meta | WORKS |
| `send_message` | yes | mcp:send | SCOPE DENIED (correct) |
| `resolve_contact` | no (v1 config) | mcp:contacts | WORKS (unchanged) |
| `draft_message` | no (v1 config) | mcp:meta | WORKS (unchanged) |
| `send_message_to_group` | no | mcp:send | DISABLED + SCOPE DENIED (unchanged) |
| `confirm_send` | no | mcp:send | DISABLED + SCOPE DENIED (unchanged) |

---

## Tool Test Results

### list_conversations — WORKS

```
list_conversations OK, count: 2
```

Returns real conversation data. No `ModuleNotFoundError: No module named 'push'`.

### read_messages — WORKS

```
read_messages OK, count: 2
```

Returns real message data for handle `+14696820151`.

### get_unread_summary — WORKS

```
get_unread_summary OK, total_unread: 0
```

No `ModuleNotFoundError`.

### get_status — WORKS

```
get_status OK, capacity: 20
```

Returns `rate_limit.capacity: 20`. Previously crashed with `_TokenBucket has no attr '_capacity'`. The `_fuse.is_active()` / `_fuse.remaining_s()` crash is also resolved.

### search_messages — WORKS

```
search_messages OK, count: 7
  first result text: 'Jakes practicing how he is going to say hello to y'
  first result handle: +14696820151
```

Returns real text content. Previously returned all-NULL rows (FTS5 contentless schema) and then crashed on `row["handle"].lower()`.

### stdio transport (chatwire mcp) — WORKS

```
$ chatwire mcp --help
usage: chatwire mcp [-h]
```

No longer fails with `The 'mcp' package is required`. `mcp` package injected successfully into pipx venv.

---

## Transport Status

### stdio (`chatwire mcp`)

Fixed. `mcp` package now installed in pipx venv. `chatwire mcp --help` responds without error.

### HTTP/SSE (`/mcp/sse`)

Now mounts correctly — web-stderr.log confirms `MCP SSE transport mounted at /mcp/sse` on startup.

---

## Local Test Suite

All 1174 local tests pass (`tests/test_mcp.py::TestToolGetStatus` updated to match fixed attribute names and fuse API).

```
1174 passed in 24.34s
```

---

## Remaining Notes

- Bug 6 (v1 `enabled_tools` config format on mbair) is NOT fixed — out of scope for this task. Six tools show `enabled=False` in tool listings due to v1 config shape, but all tools execute correctly when called directly.
- `confirm_send` with a live draft still not tested (would send a real message).
- HTTP/SSE transport with bearer token auth not tested end-to-end.
