# Handoff — Phase 11: Plugin Sandbox + UI Polish

> Phase 10 complete (CSS-native theme system, 21 schemes + 3 styles).
> Auto-open most recent conversation shipped.
> 96 Vitest, 15 E2E, 615 pytest — all passing.

## Overview

Two workstreams:
- **A. Plugin Security Sandbox** — tiered permission model so plugins can't
  access PII they don't need. CRITICAL: must ship before plugin marketplace.
- **B. UI Polish** — confirmed fixes.

---

## A. Plugin Security Sandbox

### Problem

Every plugin runs in the same Python process with unrestricted access to:
- All message text, phone numbers, email addresses, attachments
- Full macOS Contacts address book via `ctx.contacts`
- Group membership, delivery stats, whitelist
- Config file with API tokens

No sandboxing, no permission model, no audit trail.

### Architecture: Three Tiers

Each plugin declares `TIER = "ui" | "notify" | "full"` as a class attribute.

**Tier 1: `ui`** — Theme/CSS/UI-only plugins
- NO message hooks called
- NO BridgeContext access
- CAN register themes, color schemes, CSS, frontend UI slots
- Frontend: sandboxed iframe, postMessage only

**Tier 2: `notify`** — Notification plugins
- Receives `SanitizedEvent`: sender display name, is_group, group_name,
  has_attachment, timestamp. NO message text, NO phone/email, NO file paths.
- Limited BridgeContext: `name_for()` only (returns display name, not handle)
- Examples: ntfy, push notifications, status light, email digest

**Tier 3: `full`** — Bridge plugins (requires user consent)
- Full InboundMessage + full BridgeContext (current behavior)
- User must approve on enable: "This plugin requests full access to your
  messages, contacts, and conversation history."
- Examples: Telegram bridge, webhook, XMPP

### Chunk 1: Backend sandbox

1. **Create `integrations/sandbox.py`**:

   ```python
   from dataclasses import dataclass
   from integrations.base import BridgeContext

   @dataclass
   class SanitizedEvent:
       event: str                    # "message" | "reaction"
       sender_display_name: str      # resolved name, NOT phone/email
       is_group: bool
       group_name: str | None
       has_attachment: bool
       timestamp: str                # ISO 8601

   class RestrictedBridgeContext:
       def __init__(self, real_ctx: BridgeContext, tier: str):
           self._ctx = real_ctx
           self._tier = tier

       def name_for(self, handle: str) -> str | None:
           if self._tier in ("notify", "full"):
               return self._ctx.name_for(handle)
           raise PermissionError(f"Tier '{self._tier}' cannot call name_for()")

       def __getattr__(self, name: str):
           if self._tier == "full":
               return getattr(self._ctx, name)
           raise PermissionError(
               f"Plugin tier '{self._tier}' cannot access BridgeContext.{name}"
           )
   ```

2. **Update `integrations/base.py`**:
   - Add to Integration Protocol: `TIER: str` class var (default "full")
   - Add `on_notify(event: SanitizedEvent) -> None` optional method
   - Export `SanitizedEvent` from the module

3. **Update `bridge.py`** — the `on_inbound()` fan-out:
   - Read `getattr(integration, 'TIER', 'full')`
   - `"ui"`: skip `on_inbound()` entirely
   - `"notify"`: build `SanitizedEvent` from msg using `ctx.name_for(msg.handle)`,
     call `integration.on_notify(event)` if method exists
   - `"full"`: call `on_inbound(msg)` as before
   - In `start()`: wrap ctx in `RestrictedBridgeContext(ctx, tier)` before passing

4. **Set TIER on all built-in integrations**:
   - `integrations/stats/` → `TIER = "ui"`
   - `integrations/web/` → `TIER = "full"`
   - `integrations/webhook/` → `TIER = "full"`
   - `integrations/content_filter/` → `TIER = "full"`
   - `integrations/anti_spam/` → `TIER = "full"`
   - `integrations/mcp/` → `TIER = "full"`
   - `integrations/tinfoil/` → `TIER = "full"`

5. **Update `packages/sdk/chatwire_sdk/__init__.py`**:
   - Add `TIER = "full"` to BaseIntegration
   - Export SanitizedEvent
   - Add `on_notify()` default no-op

6. **Set TIER on third-party plugins**:
   - `chatwire-plugins/chatwire-ha/` → `TIER = "notify"`
   - `chatwire-plugins/chatwire-xmpp/` → `TIER = "full"`

7. Run: `pytest --tb=short -q` — all tests must pass.
   Commit. Push.

### Chunk 2: Frontend sandbox + CSP

1. **Create `web/frontend/src/plugins/PluginFrame.tsx`**:
   - Renders `<iframe sandbox="allow-scripts">` (no allow-same-origin)
   - Loads plugin bundle URL inside iframe
   - Communicates via `window.postMessage` with strict message types:
     ```
     Parent → Plugin: theme-changed, slot-render
     Plugin → Parent: register-css, get-theme (ui tier)
                      subscribe-notifications (notify tier)
                      api-request (full tier only)
     ```
   - Validate all messages — reject unknown types, enforce tier

2. **Update `SlotRenderer`**:
   - Built-in plugins: render directly (trusted, same React tree)
   - Third-party plugins: render via `PluginFrame`

3. **Add CSP headers** in `web/main.py`:
   - `Content-Security-Policy: default-src 'self'; frame-src 'self'`
   - Prevents plugin iframes from loading external resources

4. Run: `npm run build && npm test -- --run`
   Commit. Push.

### Chunk 3: Consent UI + audit logging

1. **Consent dialog** when enabling a plugin:
   - TIER="full": red warning banner — "Full access to messages, contacts, history"
   - TIER="notify": yellow info — "Receives notification events (sender name only)"
   - TIER="ui": green — "No data access"
   - Store user's consent in `~/.chatwire/config.json` per plugin

2. **Tier badges in Settings plugin list**:
   - 🟢 UI — "No data access"
   - 🟡 Notify — "Notifications only"
   - 🔴 Full — "Full message access"

3. **Audit log** — `~/.chatwire/plugin-audit.jsonl`:
   - Log tier-boundary violations (PermissionError catches)
   - Log TIER="full" plugin enable/disable events
   - Rotate at 1MB

4. Run all tests. Commit. Push. Deploy.

---

## B. UI Polish

### Chunk 4: Small fixes bundle

1. **Photo icon in conversation list** (#7):
   - In ConversationList.tsx, check `convo.has_media && !convo.preview`
   - Show `<Image className="w-4 h-4" />` from lucide-react + "Photo" text
   - Add Vitest test

2. **Remove "Chatwire" header from sidebar** (#11):
   - Remove top header text from Layout.tsx or ConversationList.tsx
   - Sidebar starts with conversation list directly

3. **URL slugs — contact name in URL** (#8):
   - `convRouteKey()` in api.ts: return slugified display name when available
   - ChatPage: resolve slug back to handle via conversation list lookup
   - URLs: `/chat/sarah-chen` instead of `/chat/%2B14696820151`

4. **Notifications section in settings** (#15):
   - Move ntfy toggle out of Anti-spam into its own "Notifications" accordion
   - Show all notification-capable plugins with enable/disable

5. Run tests. Commit. Push. Deploy to mbair.

---

## 1. State

- **mbair**: v1.11.0 + Phase 10 theme system + auto-open deployed.
- **Tests**: 96 Vitest, 15 E2E, 615 pytest. All green.
- **Build**: 391 KB main bundle, 74 KB CSS, clean.

## 2. Task list

- [ ] Chunk 1: Backend sandbox (sandbox.py + tier attrs + bridge.py gating)
- [ ] Chunk 2: Frontend sandbox (iframe + postMessage + CSP)
- [ ] Chunk 3: Consent UI + audit logging + tier badges
- [ ] Chunk 4: UI polish (photo icon, sidebar, URL slugs, notifications)

## 3. Follow-ups (not in this phase)

- Custom favicon — needs user-provided design (#9)
- Contact info page — click name for media/info (#10)
- Multi-instance verification (#17)
- Accent color layer
- Per-theme custom CSS scoping
- Custom color picker UI
- Chatwire-side read state tracking (#3)

## 4. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 11 — Plugin Sandbox + UI Polish.
  96 Vitest, 15 E2E, 615 pytest — all green.
  v1.11.0 on mbair with theme system + auto-open live.

PRIORITY: Chunk 1 — Backend plugin sandbox.

SECURITY-CRITICAL CHANGE. Read the full spec in §A Chunk 1 carefully.

STEP 1: Create integrations/sandbox.py
  SanitizedEvent dataclass + RestrictedBridgeContext wrapper.
  See §A Chunk 1 step 1 for exact code.

STEP 2: Update integrations/base.py
  Add TIER to Integration Protocol (default "full").
  Add on_notify(event: SanitizedEvent) optional method.
  Export SanitizedEvent.

STEP 3: Update bridge.py on_inbound fan-out
  Gate hooks by tier. Build SanitizedEvent for notify plugins.
  Wrap ctx in RestrictedBridgeContext before passing to start().
  See §A Chunk 1 step 3 for logic.

STEP 4: Set TIER on all built-in integrations
  See §A Chunk 1 step 4 for the full list.

STEP 5: Update packages/sdk/chatwire_sdk/__init__.py
  Add TIER + SanitizedEvent + on_notify default no-op.

STEP 6: Set TIER on third-party plugins
  chatwire-ha → "notify", chatwire-xmpp → "full"

STEP 7: pytest --tb=short -q
  Fix any failures. Commit when green. Push.

After EACH chunk — commit, push, deploy to mbair, notify:
  SITE="/Users/allen/.local/pipx/venvs/chatwire/lib/python3.14/site-packages/web"
  ssh mbair "rm -rf $SITE/frontend/dist"
  scp -r web/frontend/dist mbair:"$SITE/frontend/dist"
  ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web"
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
  curl -s -d "Phase 11 Chunk N complete + deployed — <summary>" ntfy.sh/p9SKpYzY70LlyK1N
```
