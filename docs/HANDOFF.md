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

### Chunk 1: Backend sandbox

1. **Create `integrations/sandbox.py`**:

   ```python
   from dataclasses import dataclass, field
   import uuid

   @dataclass
   class SanitizedEvent:
       """Tier 'notify' plugins receive this. No PII."""
       event: str                    # "message" | "reaction"
       sender_display_name: str      # resolved name, NOT phone/email
       is_group: bool
       group_name: str | None
       has_attachment: bool
       timestamp: str                # ISO 8601
       # Explicitly absent: text, handle, attachments, chat_guid

   @dataclass
   class OfficialMessage:
       """Tier 'official' plugins receive this. Text but no raw identifiers."""
       conversation_id: str          # opaque UUID — core maps to real handle
       sender_display_name: str      # display name, NOT phone/email
       text: str
       is_group: bool
       group_name: str | None
       attachments: list[dict]       # [{data: bytes, mime: str, filename: str}]
       timestamp: str                # ISO 8601
       is_from_me: bool
       # Explicitly absent: handle, chat_guid, file paths, parent_handle

   class ConversationMap:
       """Maps opaque conversation IDs ↔ real handles/GUIDs.
       Only the core holds the real mapping. Plugins see UUIDs only."""
       def __init__(self):
           self._to_real: dict[str, str] = {}
           self._to_opaque: dict[str, str] = {}

       def get_or_create(self, real_id: str) -> str:
           if real_id not in self._to_opaque:
               opaque = str(uuid.uuid4())
               self._to_opaque[real_id] = opaque
               self._to_real[opaque] = real_id
           return self._to_opaque[real_id]

       def resolve(self, opaque_id: str) -> str | None:
           return self._to_real.get(opaque_id)

   class SandboxedContext:
       """Wraps BridgeContext. Enforces tier restrictions."""

       def __init__(self, real_ctx, tier: str, conv_map: ConversationMap):
           self._ctx = real_ctx
           self._tier = tier
           self._conv_map = conv_map

       async def send_text(self, conversation_id: str, body: str):
           """Send text via opaque conversation ID. Core resolves internally."""
           if self._tier != "official":
               raise PermissionError(f"Tier '{self._tier}' cannot send messages")
           real_id = self._conv_map.resolve(conversation_id)
           if not real_id:
               raise ValueError(f"Unknown conversation: {conversation_id}")
           # Build SendTarget from real_id internally
           from integrations.base import SendTarget
           kind = "chat" if ";" in real_id else "handle"
           label = self._ctx.name_for(real_id) or real_id
           target = SendTarget(kind=kind, value=real_id, label=label)
           return await self._ctx.send_text(target, body)

       async def send_file(self, conversation_id: str, data: bytes, mime_type: str):
           """Send file via opaque conversation ID. Core resolves internally."""
           if self._tier != "official":
               raise PermissionError(f"Tier '{self._tier}' cannot send files")
           real_id = self._conv_map.resolve(conversation_id)
           if not real_id:
               raise ValueError(f"Unknown conversation: {conversation_id}")
           # Write bytes to a temp file, send, clean up
           import tempfile, os
           suffix = "." + mime_type.split("/")[-1] if "/" in mime_type else ""
           with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as f:
               f.write(data)
               tmp_path = f.name
           try:
               from integrations.base import SendTarget
               from pathlib import Path
               kind = "chat" if ";" in real_id else "handle"
               label = self._ctx.name_for(real_id) or real_id
               target = SendTarget(kind=kind, value=real_id, label=label)
               return await self._ctx.send_file(target, Path(tmp_path))
           finally:
               os.unlink(tmp_path)

       def mirror(self, event: str, **fields):
           """Allow mirror calls for cross-integration echo."""
           return self._ctx.mirror(event, **fields)

       def __getattr__(self, name: str):
           # Block ALL other BridgeContext access
           raise PermissionError(
               f"Plugin tier '{self._tier}' cannot access BridgeContext.{name}. "
               f"Blocked: contacts, name_for, relay_scope, list_groups, "
               f"services_for, outcomes_for, reload_contacts, spam_whitelist."
           )
   ```

2. **Update `integrations/base.py`**:
   - Add `TIER: str` to Integration Protocol (default `"official"` for backward
     compat with existing built-in integrations)
   - Add `on_notify(event: SanitizedEvent) -> None` optional method
   - Add `on_official_message(msg: OfficialMessage) -> None` optional method
   - Export `SanitizedEvent`, `OfficialMessage`
   - Remove `contacts`, `relay_scope`, `list_groups`, `services_for`,
     `outcomes_for`, `reload_contacts` from the public Protocol docs —
     mark them as core-internal

3. **Update `bridge.py`** — the `on_inbound()` fan-out:
   - Create one `ConversationMap` instance on bridge startup
   - Read `getattr(integration, 'TIER', 'official')` for each integration
   - Fan-out logic:
     - `"ui"`: skip entirely — no hooks called
     - `"notify"`: build `SanitizedEvent` from msg, call `on_notify()`
     - `"official"`: build `OfficialMessage` from msg (opaque conv ID, display
       name, text, attachment bytes read from disk), call `on_official_message()`
       if it exists, else fall back to `on_inbound()` for backward compat
   - In `start()`: pass `SandboxedContext(ctx, tier, conv_map)` instead of raw ctx

4. **Reclassify all built-in integrations**:
   - `integrations/stats/` → `TIER = "ui"` (web-only, reads chat.db directly as core)
   - `integrations/web/` → core (not a plugin — it IS the web UI, skip sandboxing)
   - `integrations/webhook/` → `TIER = "official"` (forwards messages)
   - `integrations/content_filter/` → core (anti-abuse, needs raw data, skip sandboxing)
   - `integrations/anti_spam/` → core (anti-abuse, needs raw data, skip sandboxing)
   - `integrations/mcp/` → `TIER = "official"`
   - `integrations/tinfoil/` → `TIER = "official"`

   Note: "core" integrations are marked with `TIER = "core"` and bypass
   sandboxing entirely. They ship with chatwire and are not installable
   separately. The SandboxedContext check: `if tier == "core": return real_ctx`.

5. **Update `packages/sdk/chatwire_sdk/__init__.py`**:
   - Default `TIER = "notify"` for new plugins (safe by default)
   - Export `SanitizedEvent`
   - Add `on_notify()` default no-op
   - Remove all BridgeContext methods from the public SDK docs except
     `send_text(conversation_id, body)` and `send_file(conversation_id, data, mime)`
   - These two are only available to `official` tier

6. **Reclassify third-party plugins**:
   - `chatwire-plugins/chatwire-ha/` → `TIER = "notify"` (only needs "message from X")
   - `chatwire-plugins/chatwire-xmpp/` → `TIER = "official"` (bridges messages)

7. Run: `pytest --tb=short -q` — all tests must pass.
   Commit. Push.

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

3. **Update bridge.py fan-out**: read plugin's configured depth, populate
   SanitizedEvent fields accordingly (strip sender for minimal, add preview
   for preview level)

4. **Skip notification for already-seen conversations**: if `get_last_seen()`
   >= message rowid, don't fire `on_notify()` for that plugin

5. **Settings UI**: Notifications accordion with per-plugin depth dropdown
   (minimal / sender / preview)

6. Run tests. Commit. Push. Deploy.

## 2. Task list

- [ ] Chunk 1: Backend sandbox (SandboxedContext, ConversationMap, tier gating)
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
  v1.11.0 on mbair with theme system + auto-open live.

PRIORITY: Chunk 1 — Backend plugin sandbox. SECURITY-CRITICAL.

Design principle: NO plugin gets PII. Plugins get hooks, not data.
Third-party plugins (ui/notify) NEVER see message text, phone numbers,
email addresses, contact lists, or file paths. Official plugins get
message text + opaque conversation IDs + attachment bytes (not paths).

Read §A Chunk 1 carefully. Key files:

STEP 1: Create integrations/sandbox.py
  Three classes: SanitizedEvent, OfficialMessage, ConversationMap, SandboxedContext.
  See §A Chunk 1 step 1 for full implementation.

STEP 2: Update integrations/base.py
  Add TIER to Integration Protocol (default "official" for backward compat).
  Add on_notify(SanitizedEvent) and on_official_message(OfficialMessage).
  Export new types.

STEP 3: Update bridge.py on_inbound fan-out
  Create ConversationMap on startup.
  Gate by tier: ui=skip, notify=SanitizedEvent, official=OfficialMessage.
  Wrap ctx in SandboxedContext before passing to start().
  "core" tier bypasses sandboxing (web UI, anti_spam, content_filter).

STEP 4: Set TIER on all integrations
  stats → "ui"
  web, content_filter, anti_spam → "core" (bypass sandbox)
  webhook, mcp, tinfoil → "official"

STEP 5: Update SDK (packages/sdk/)
  Default TIER = "notify" (safe by default for new plugins).
  Export SanitizedEvent. on_notify() default no-op.

STEP 6: Third-party plugins
  chatwire-ha → "notify"
  chatwire-xmpp → "official"

STEP 7: pytest --tb=short -q
  Fix failures. Commit when green. Push.

Then continue to Chunks 2-6 in order. Each chunk's full spec is in
the HANDOFF sections above. Read the relevant section before starting.

After EACH chunk — commit, push, deploy to mbair, notify:
  SITE="/Users/allen/.local/pipx/venvs/chatwire/lib/python3.14/site-packages/web"
  ssh mbair "rm -rf $SITE/frontend/dist"
  scp -r web/frontend/dist mbair:"$SITE/frontend/dist"
  ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web"
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
  curl -s -d "Phase 11 Chunk N complete + deployed — <summary>" ntfy.sh/p9SKpYzY70LlyK1N
```
