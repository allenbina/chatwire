# Handoff — Phase 22: Bug Fixes + Missing Backend Wiring

> Phase 21 complete. v1.12.0 on mbair. 163 Vitest, 737 pytest.

## 1. State

- **mbair**: v1.12.0 deployed. pip install from git via deploy key working.
- **Tests**: 163 Vitest, 737 pytest. E2E: continue-on-error (mocks stale).

## 2. Bugs and missing wiring to fix

### Chunk 1: Fix log viewer — wire structured logging

The log viewer UI exists but no logs are being written.
`~/.chatwire/chatwire.jsonl` doesn't exist.

1. **Wire `log_stream.py` into the web process**:
   - In `web/main.py` startup, initialize the structured logger
   - Log key events: inbound message (sender name only), outbound send,
     plugin hook calls, errors, service start/stop
   - Write to `~/.chatwire/chatwire.jsonl` in the format LogsPage expects:
     `{"ts": "ISO8601", "source": "core|plugin_name", "level": "info|warn|error", "msg": "..."}`

2. **Fix the SSE stream endpoint** if it's not connected:
   - Check `GET /api/ui/logs/stream` — should stream new lines as SSE
   - The LogsPage shows "offline" if the SSE fails to connect

3. **Fix the history endpoint**:
   - `GET /api/ui/logs?limit=N` reads from the jsonl file
   - Currently returns empty because no file exists

4. Run: `python3 -m pytest tests/ --tb=short -q`
   Commit. Push.

### Chunk 2: Fix groups whitelist (#61)

Groups show in conversation list but return 403 because their GUIDs
aren't in WHITELIST_HANDLES.

1. **Remove the whitelist check on message READS**:
   - In `web/api_ui.py` `ui_messages()`: remove the check
     `if guid not in _wl_all_groups(): raise HTTPException(403)`
   - Same for handle check: `if handle not in _relay_handles(): raise 403`
   - The whitelist controls who can SEND, not who can READ.
   - If a conversation appears in chat.db, the user owns it — let them read it.
   - Keep the whitelist check on SEND endpoints only.

2. Run tests. Commit. Push.

### Chunk 3: API key edit/rescope (#63)

1. **Add `update_key()` to `web/api_keys.py`**:
   - Takes key_id, optional new name, optional new scopes list
   - Updates in place, saves to api_keys.json

2. **Add API endpoint**:
   - `PATCH /api/ui/api-keys/<key-id>` with `{name?, scopes?}`

3. **Update frontend API Keys table**:
   - Inline edit: click name to rename, click scopes to toggle
   - Save button per row

4. Run tests. Commit. Push.

### Chunk 4: Auto dark/light switching (#62)

1. **Add "Auto" option to color scheme dropdown** in SettingsPage:
   - When selected, show two sub-dropdowns: dark scheme + light scheme
   - Default: Dracula for dark, GitHub Light for light
   - Save both to localStorage

2. **Update useTheme.ts**:
   - When mode is "auto": listen to `matchMedia('(prefers-color-scheme: dark)')`
   - On change: set `data-theme` to the appropriate scheme
   - ~10 lines of code

3. Run tests. Commit. Push.

### Chunk 5: Mark seen on scroll (#64) + offline indicator (#65)

1. **Mark seen on scroll**:
   - Add IntersectionObserver in MessageList on the last message element
   - When it enters viewport, call `POST /api/ui/read-state`
   - Don't mark seen just on conversation open
   - If user is at bottom and new message arrives, mark seen immediately

2. **Offline indicator**:
   - Check navigator.onLine + SSE connection status
   - If offline: show red dot in header + "Offline" text
   - Compose box: "No connection — messages will send when back online"
   - When connection returns: clear indicator, refresh data

3. Run tests. Commit. Push. Deploy.

## 3. Follow-ups (not in this phase)

- #20 Automation engine + #28 trigger grammar
- #27 MQTT output + #23 data exposure warning
- #37 Theme/scheme dropdowns
- #39 Full semantic color picker
- #43 Downloadable theme packages
- #44 Apprise notification plugin
- #53 Hiatus mode + reminders
- #38 Photo CDN
- #36 Pinnable settings
- #50 chatwire uninstall --purge
- #41 Demo app on chatwire.app
- #14, #15 Theme plugin registration, per-theme CSS
- #21, #22 Documentation
- #24 Discord server
- #25 Uninstaller testing
- #1 Mac DMG, #2 Custom marketplaces

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 22 — Bug Fixes + Missing Backend Wiring.
  v1.12.0 on mbair. 163 Vitest, 737 pytest — all green.

PRIORITY: Chunk 1 — Fix log viewer (wire structured logging).

The LogsPage UI exists but shows "No log entries yet" / "offline"
because nothing writes to ~/.chatwire/chatwire.jsonl.

STEP 1: Wire log_stream.py into web/main.py
  On startup, import and initialize the structured logger.
  Log events: inbound messages (sender display name only, no text),
  outbound sends, plugin hooks, errors, service lifecycle.
  Format: {"ts": "...", "source": "core", "level": "info", "msg": "..."}
  File: ~/.chatwire/chatwire.jsonl

STEP 2: Verify GET /api/ui/logs returns entries after logging starts.
  Verify GET /api/ui/logs/stream SSE endpoint works.

STEP 3: python3 -m pytest tests/ --tb=short -q
  Fix failures. Commit when green. Push.

Then continue to Chunks 2-5 in order. Read each spec before starting.

NOTE: Run pytest as: python3 -m pytest tests/ --tb=short -q

After EACH chunk — commit, push, and notify:
  curl -s -d "Phase 22 Chunk N complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

The loop script auto-deploys via pip install from git after each session.
```
