# Handoff — Phase 11: Plugin Sandbox + UI Polish

> Phase 10 complete (CSS-native theme system, 21 schemes + 3 styles).
> Auto-open most recent conversation shipped.
> 96 Vitest, 15 E2E, 615 pytest — all passing.

## Overview

Two workstreams:
- **A. Plugin Security Sandbox** — hardened permission model. No plugin gets
  access to PII unless it's an official, reviewed, signed plugin.
- **B. UI Polish** — confirmed fixes.

---

## A. Plugin Security Sandbox

### Problem

Every plugin runs in the same Python process with unrestricted access to:
- All message text, phone numbers, email addresses, attachments (file paths)
- Full macOS Contacts address book via `ctx.contacts`
- Group membership, delivery stats, whitelist, config with API tokens

No sandboxing, no permission model, no audit trail.

### Design Principle

**No plugin gets PII. Period.** Plugins get hooks, not data.

If a plugin needs message content (like the Telegram bridge), it must be
reviewed, approved, and signed as an **official plugin** — part of the
trusted codebase. Third-party/community plugins CANNOT access messages,
contacts, phone numbers, or attachments under any circumstances.

### Architecture: Two Public Tiers + Official

| Tier | Who can publish | Data access | Examples |
|------|----------------|-------------|----------|
| `ui` | Anyone | **Nothing.** CSS, themes, frontend slots only. | Theme packs, widgets |
| `notify` | Anyone | Sender display name, is_group, group_name, has_attachment, timestamp. **NO message text, NO phone/email, NO file paths.** | ntfy, push, LED blinker |
| `official` | Reviewed + signed by project maintainer only | Opaque conversation ID, sender display name, message text, attachment bytes (NOT file paths), send capability. **NO raw phone/email, NO contact list, NO delivery stats, NO config.** | Telegram bridge, XMPP, webhook |

Key restrictions even for `official` tier:
- Phone numbers and email addresses are NEVER exposed. Plugins receive
  display names only. The core resolves handles internally.
- Attachment file paths are NEVER exposed. Plugins receive raw bytes +
  MIME type. They cannot browse the filesystem.
- The full contact list (`ctx.contacts`) is NEVER exposed to any plugin.
- Delivery stats (`ctx.outcomes_for`) are NEVER exposed to any plugin.
- Config secrets are NEVER exposed to any plugin.
- Conversation IDs are opaque tokens (UUIDs). Cannot be decoded to handles.

### Chunk 1: Backend sandbox ✅ SHIPPED (fb18df4)

Key files created/modified:

- `integrations/sandbox.py` — `SanitizedEvent`, `OfficialMessage`,
  `ConversationMap`, `SandboxedContext`
- `integrations/base.py` — `TIER` attr + on_notify/on_official_message doc
  stubs; re-exports sandbox types
- `bridge.py` — `ConversationMap` created at startup; `poll_loop` refactored
  to `_fan_out()` with tier gating; `integ.start()` receives
  `SandboxedContext` for non-core tiers
- All built-in integrations assigned tiers:
  - `stats` → `"ui"`, `web` → `"core"`, `content_filter` → `"core"`
  - `webhook` → `"official"`, `mcp` → `"official"`, `tinfoil` → `"official"`
- `packages/sdk/` — `TIER = "notify"` default; `SanitizedEvent` export;
  `on_notify()` no-op hook
- `chatwire-ha` → `"notify"`, `chatwire-xmpp` → `"official"`

Tests: 615 passed.

### Chunk 2: Frontend sandbox + CSP

1. **Create `web/frontend/src/plugins/PluginFrame.tsx`**:
   - Renders `<iframe sandbox="allow-scripts">` (NO allow-same-origin)
   - Plugin JS cannot access parent DOM, cookies, localStorage, or fetch
   - Communication via `window.postMessage` only:
     ```
     Parent → Plugin: theme-changed, slot-render
     Plugin → Parent: register-css, get-theme
     ```
   - NO api-request message type. Third-party plugins cannot call ANY API.
   - Validate all messages — reject unknown types silently

2. **Update `SlotRenderer`**:
   - Core/official plugins: render directly (trusted, same React tree)
   - Third-party (ui/notify) plugins: render via `PluginFrame` (sandboxed)

3. **Add CSP headers** in `web/main.py`:
   ```python
   response.headers["Content-Security-Policy"] = (
       "default-src 'self'; "
       "frame-src 'self'; "
       "script-src 'self' 'unsafe-inline'"  # unsafe-inline for React
   )
   ```

4. Run: `npm run build && npm test -- --run`
   Commit. Push.

### Chunk 3: Consent UI + audit logging

1. **Settings plugin list** — show tier badge next to each plugin:
   - 🟢 `ui` — "No data access"
   - 🟡 `notify` — "Notifications only (sender name, no message content)"
   - 🔵 `official` — "Reviewed & signed — message forwarding"
   - ⚙️ `core` — "Built-in (system component)"

2. **Consent on enable** for `official` tier:
   - Modal: "This plugin can read your message content and send messages
     on your behalf. It has been reviewed and signed by the chatwire team.
     Enable?"
   - `notify` tier: brief info — "This plugin receives notification events
     (sender name only). It cannot read message content."
   - `ui` tier: no warning

3. **Audit log** — `~/.chatwire/plugin-audit.jsonl`:
   - Log PermissionError events (tier violation attempts)
   - Log official/core plugin enable/disable
   - One line per event, rotate at 1MB

4. Run all tests. Commit. Push. Deploy.

---

## B. UI Polish

### Chunk 4: Small fixes bundle

1. **Photo icon in conversation list** (#7):
   - In ConversationList.tsx, check `convo.has_media && !convo.preview`
   - Show `<Image className="w-4 h-4" />` from lucide-react + "Photo" text
   - Add Vitest test

2. **Remove "Chatwire" header from sidebar** (#11):
   - Remove top header/logo text from sidebar
   - Sidebar starts with conversation list directly

3. **URL slugs — contact name in URL** (#8):
   - `convRouteKey()` in api.ts: return slugified display name when available
   - ChatPage: resolve slug back to handle via conversation list lookup
   - URLs: `/chat/sarah-chen` instead of `/chat/%2B14696820151`

4. **Notifications section in settings** (#15):
   - Move ntfy out of Anti-spam into its own "Notifications" accordion
   - List all TIER="notify" plugins with enable/disable toggles

5. Run tests. Commit. Push. Deploy to mbair.

---

## 1. State

- **mbair**: v1.11.0 + Phase 10 theme system + auto-open deployed.
  - Chunk 1 is backend-only; no version bump or mbair deploy needed.
- **Tests**: 96 Vitest, 15 E2E, 615 pytest. All green.
- **Build**: 391 KB main bundle, 74 KB CSS, clean.

## C. Read State + Notifications (ship immediately)

### Chunk 5: Core read state tracking

Read state is **core infrastructure**, not a plugin feature. All interfaces
(web, XMPP, Telegram) report reads through one API. One source of truth.

1. **Create `read_state.py`** (new module in project root alongside bridge.py):
   ```python
   import sqlite3
   from pathlib import Path

   DB_PATH = Path("~/.chatwire/read_state.db").expanduser()

   def _connect():
       db = sqlite3.connect(str(DB_PATH))
       db.execute("""CREATE TABLE IF NOT EXISTS read_state (
           conversation_id TEXT NOT NULL,
           interface       TEXT NOT NULL,
           last_seen_rowid INTEGER NOT NULL,
           updated_at      TEXT NOT NULL DEFAULT (datetime('now')),
           PRIMARY KEY (conversation_id, interface)
       )""")
       return db

   def mark_seen(conversation_id: str, interface: str, last_rowid: int):
       db = _connect()
       db.execute(
           "INSERT OR REPLACE INTO read_state VALUES (?, ?, ?, datetime('now'))",
           (conversation_id, interface, last_rowid)
       )
       db.commit()
       db.close()

   def get_last_seen(conversation_id: str) -> int:
       """Highest seen rowid across ALL interfaces."""
       db = _connect()
       row = db.execute(
           "SELECT MAX(last_seen_rowid) FROM read_state WHERE conversation_id = ?",
           (conversation_id,)
       ).fetchone()
       db.close()
       return row[0] if row and row[0] else 0

   def mark_all_seen(interface: str, conversations: list[dict]):
       """Mark all conversations as seen up to their latest message."""
       db = _connect()
       for c in conversations:
           conv_id = c.get("chat") or c.get("handle", "")
           last_rowid = c.get("last_rowid", 0)
           if conv_id and last_rowid:
               db.execute(
                   "INSERT OR REPLACE INTO read_state VALUES (?, ?, ?, datetime('now'))",
                   (conv_id, interface, last_rowid)
               )
       db.commit()
       db.close()
   ```

2. **Add API endpoints** in `web/api_ui.py`:
   ```
   POST /api/ui/read-state    — body: {conversation_id, last_rowid}
                                marks conversation as seen from "web" interface
   POST /api/ui/read-state/all — marks ALL conversations as seen (clear all)
   GET  /api/ui/read-state     — returns {conversation_id: last_seen_rowid} for all
   ```

3. **Update `/api/ui/conversations`** response:
   - Add `last_rowid` field to each conversation (already in chat.db query)
   - Add `unseen: bool` field — true if conversation has messages newer than
     `get_last_seen(conversation_id)`

4. **Frontend: unread badges**
   - `ConversationList.tsx`: use `unseen` field from API for badge display
   - When user opens a conversation, call `POST /api/ui/read-state` with
     the conversation's latest rowid
   - "Mark all read" button in sidebar header → `POST /api/ui/read-state/all`

5. **Frontend: "N new messages" pill in MessageList**
   - When opening a conversation with unseen messages, show a floating pill
     "N new messages ↓" that scrolls to the first unseen message on click
   - After scrolling (or after 3 seconds visible), auto-mark as seen

6. Run: `pytest --tb=short -q && cd web/frontend && npm run build && npm test -- --run`
   Commit. Push. Deploy.

### Chunk 6: Per-plugin notification depth

1. **Add depth levels** to notification config in `~/.chatwire/config.json`:
   ```json
   {
     "notification_depth": {
       "web_push": "preview",
       "ntfy": "sender",
       "default": "sender"
     }
   }
   ```
   Three levels:
   - `"minimal"` — "New message" (no sender, no content)
   - `"sender"` — "New message from Sarah" (default for third-party)
   - `"preview"` — "Sarah: Hey are you free tonight?" (opt-in, partial text)

2. **Update `SanitizedEvent`** — add optional `preview` field:
   ```python
   @dataclass
   class SanitizedEvent:
       event: str
       sender_display_name: str | None  # None for "minimal" depth
       is_group: bool
       group_name: str | None
       has_attachment: bool
       timestamp: str
       preview: str | None = None  # first ~50 chars, only if depth="preview"
   ```
   Note: `preview` field already present in the Chunk 1 implementation.

3. **Update bridge.py fan-out**: read plugin's configured depth, populate
   SanitizedEvent fields accordingly (strip sender for minimal, add preview
   for preview level)

4. **Skip notification for already-seen conversations**: if `get_last_seen()`
   >= message rowid, don't fire `on_notify()` for that plugin

5. **Settings UI**: Notifications accordion with per-plugin depth dropdown
   (minimal / sender / preview)

6. Run tests. Commit. Push. Deploy.

## 2. Task list

- [x] Chunk 1: Backend sandbox (SandboxedContext, ConversationMap, tier gating)
- [ ] Chunk 2: Frontend sandbox (PluginFrame iframe, CSP headers)
- [ ] Chunk 3: Consent UI + audit logging + tier badges
- [ ] Chunk 4: UI polish (photo icon, sidebar, URL slugs, notifications section)
- [ ] Chunk 5: Core read state tracking + clear all + unseen badges
- [ ] Chunk 6: Per-plugin notification depth control

## 3. Follow-ups (not in this phase)

- Custom favicon — needs user-provided design (#9)
- Contact info page — click name for media/info (#10)
- Multi-instance verification (#17)
- Accent color layer
- Per-theme custom CSS scoping
- Custom color picker UI

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 11 — Plugin Sandbox + UI Polish.
  96 Vitest, 15 E2E, 615 pytest — all green.
  v1.11.0 on mbair. Chunk 1 (backend sandbox) SHIPPED (fb18df4).

PRIORITY: Chunk 2 — Frontend sandbox + CSP headers.

Read §A Chunk 2 carefully. Key files:

STEP 1: Create web/frontend/src/plugins/PluginFrame.tsx
  <iframe sandbox="allow-scripts"> (NO allow-same-origin).
  postMessage protocol: theme-changed, slot-render → Plugin;
                        register-css, get-theme ← Plugin.
  NO api-request type. Validate all messages; reject unknown silently.

STEP 2: Update SlotRenderer
  core/official plugins → render directly (same React tree, trusted).
  ui/notify tier plugins → render via <PluginFrame> (sandboxed).

STEP 3: Add CSP headers in web/main.py
  Content-Security-Policy: default-src 'self'; frame-src 'self';
                            script-src 'self' 'unsafe-inline'

STEP 4: npm run build && npm test -- --run
  Fix failures. Commit when green. Push.

Then continue to Chunks 3–6 in order. Each chunk's full spec is in
the HANDOFF sections above. Read the relevant section before starting.

After EACH chunk — commit, push, deploy to mbair, notify:
  SITE="/Users/allen/.local/pipx/venvs/chatwire/lib/python3.14/site-packages/web"
  ssh mbair "rm -rf $SITE/frontend/dist"
  scp -r web/frontend/dist mbair:"$SITE/frontend/dist"
  ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web"
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
  curl -s -d "Phase 11 Chunk N complete + deployed — <summary>" ntfy.sh/p9SKpYzY70LlyK1N
```
