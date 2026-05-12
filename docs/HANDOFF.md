# Handoff — Phase 27: The Big One

> Phase 26 audit complete. 16/17 doctor-passed chunks verified HIGH.
> 787 pytest + 163 Vitest — all passing.

## §1 Current state

- **mbair**: v1.13.0 deployed. All tests green.
- **Audit**: clean. 1 MEDIUM fix needed (logout icon).

## §2 Chunks — work through in order

### Chunk 1: Fix logout icon (MEDIUM from audit) + read receipts

1. **Fix logout icon** — import `LogOut` from lucide-react in SettingsPage.tsx,
   add icon to the sign-out link at line ~2276.

2. **Read receipts from chat.db** (#85 part 1):
   - Add `m.is_read` and `m.date_read` to HISTORY_SQL_TEMPLATE and
     HISTORY_GROUP_SQL_TEMPLATE in web/main.py
   - Include in message API response: `"read": bool, "read_at": timestamp`
   - Frontend: show "Read" text + time below sent iMessage bubbles
     when `msg.from_me && msg.read && msg.read_at`
   - Only for iMessage (SMS never has read receipts)

3. Run all tests. Commit. Push.

### Chunk 2: Tapbacks/reactions (#85 part 2)

1. **Backend — query tapbacks from chat.db**:
   - `associated_message_guid` links a tapback to its parent message
   - `associated_message_type`: 2000=❤️, 2001=👍, 2002=👎, 2003=😂,
     2004=‼️, 2005=❓, 2006=🎉. 3000+=removal.
   - Add SQL join in message history queries to aggregate tapbacks per message
   - Include in API response: `"tapbacks": [{"type": "❤️", "count": 2}, ...]`

2. **Frontend — display tapback badges**:
   - Small emoji badges anchored to bottom-right of bubble
   - If multiple reactions, show each emoji + count
   - Compact: `❤️2 👍1`
   - Style: small rounded pill, semi-transparent bg

3. Run all tests. Commit. Push.

### Chunk 3: Inline replies (#85 part 3)

1. **Backend — query reply context from chat.db**:
   - `reply_to_guid` on message table links to parent message
   - JOIN to get parent message text + sender
   - Include in API response: `"reply_to": {"text": "...", "sender": "...", "rowid": N}`

2. **Frontend — quoted reply above bubble**:
   - If `msg.reply_to` exists, render a small quoted block above the bubble
   - Show sender name + truncated text (max ~50 chars)
   - Click the quote to scroll to the original message
   - Style: thin left border, muted bg, smaller text

3. Run all tests. Commit. Push.

### Chunk 4: Location sharing (#84 part)

1. **Detect location messages**:
   - Check `pluginPayloadAttachment` for Apple Maps URLs
   - Parse lat/long from `maps.apple.com/?ll=` URLs
   - Or detect `com.apple.messages.MapBalloonProvider` in balloon_bundle_id

2. **Display as location card**:
   - Show "📍 Shared Location" with a link to Google Maps
   - URL: `https://www.google.com/maps?q=LAT,LONG`
   - Optional: show address text if available in payload_data

3. Run tests. Commit. Push.

### Chunk 5: Stickers + Memoji display

1. **Stickers**: already stored as image attachments. Verify they display
   correctly — they should "just work" as images. If not, check MIME type.

2. **Memoji**: received as image attachments (HEIC/PNG). Same as stickers.
   Verify display. May need HEIC→JPEG conversion (already handled for photos).

3. If both already work, just verify and note in HANDOFF. If not, fix.

4. Run tests. Commit. Push.

### Chunk 6: Extract ntfy to standalone plugin (#78)

1. **Create `chatwire-plugins/chatwire-ntfy/`**:
   - `pyproject.toml` with entry point `chatwire.integrations`
   - `chatwire_ntfy/__init__.py` — move ntfy integration code from core
   - `TIER = "notify"`
   - `SETTINGS_SCHEMA` for URL + topic

2. **Remove ntfy from core**:
   - Delete ntfy-specific code from wherever it lives in the core
   - Keep the notification event bus — ntfy hooks into it as a plugin

3. **Verify**: `pip install ./chatwire-plugins/chatwire-ntfy` works
   and the plugin appears in the Plugins page.

4. Run tests. Commit. Push.

### Chunk 7: Extract Telegram to standalone plugin (#81)

1. **Create `chatwire-plugins/chatwire-telegram/`** (or move existing):
   - `pyproject.toml` with entry point
   - `TIER = "official"`
   - Move code from `integrations/telegram/`

2. **Remove from core integrations/**

3. Run tests. Commit. Push.

### Chunk 8: Extract webhook to standalone plugin (#80)

1. **Create `chatwire-plugins/chatwire-webhook/`**:
   - Move code from `integrations/webhook/`
   - `TIER = "official"`

2. **Remove from core integrations/**

3. Run tests. Commit. Push.

### Chunk 9: Theme ecosystem foundation (#76)

1. **Theme package format** — create `docs/wiki/theme-format.md`:
   - JSON schema: name, author, version, colors, structure, decorations, custom_css
   - All sections optional
   - Example theme files in `docs/examples/`

2. **CSS sanitizer for custom_css**:
   - Strip external `url()` references
   - Strip `@import`
   - Allow everything else
   - Warn user: "This theme includes custom CSS"

3. **Theme loading from ~/.chatwire/themes/**:
   - Already partially done in Phase 24 (theme_loader.py)
   - Verify it works end-to-end: drop JSON → appears in dropdown → applies

4. Run tests. Commit. Push.

### Chunk 10: macOS compatibility matrix (#86) + deploy

1. **Create `docs/wiki/compatibility.md`** with the full matrix from #86

2. **Link from README.md**

3. **Bump version** — `_version.py` to next version

4. **Update CHANGELOG.md**

5. **Deploy to mbair** via pip install from git

6. **Notify**: `curl -s -d "Phase 27 complete — tapbacks, replies, read receipts, location, plugin extraction, theme ecosystem" ntfy.sh/p9SKpYzY70LlyK1N`

## §3 Follow-ups (not in this phase)

- #79 Theme color editor UI plugin (needs theme ecosystem first)
- #39 Full semantic color picker (20 swatches with live editing)
- #73 Audio alerts — editable sounds, sound packs
- #53 Hiatus mode + reminders
- #44 Apprise notification plugin
- #43 Downloadable theme packages (Winamp sharing)
- #41 Demo app on chatwire.app
- #38 Photo CDN
- #36 Pinnable settings
- #20 Automation engine + #28 trigger grammar
- #27 MQTT output + #23 data exposure warning
- #65 Offline mode
- #64 Mark seen on scroll refinements
- #63 API key rescope
- #61 Groups whitelist auto-add
- #15 Per-theme custom CSS scoping
- #14 Theme plugin registration
- #24 Discord server
- #21, #22 Documentation
- #25 Uninstaller testing
- #1 Mac DMG, #2 Custom marketplaces

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 27 — The Big One. 10 chunks.
  787 pytest, 163 Vitest — all green.

PRIORITY: Work through chunks 1-10 IN ORDER. One chunk per session.

START WITH Chunk 1: Fix logout icon + read receipts.

For the logout icon:
  Import LogOut from lucide-react in SettingsPage.tsx.
  Add icon to the sign-out link.

For read receipts:
  Add is_read + date_read to both HISTORY_SQL_TEMPLATE and
  HISTORY_GROUP_SQL_TEMPLATE in web/main.py.
  Include in API response: read (bool), read_at (formatted timestamp).
  Frontend: show "Read at 3:45 PM" below sent iMessage bubbles.

Run: python3 -m pytest tests/ --tb=short -q
Run: npm --prefix web/frontend test -- --run
All tests must pass. Commit when green. Push.

Then continue to Chunk 2 (tapbacks). Read the spec for each chunk
in §2 before starting it.

After EACH chunk — commit, push, and notify:
  curl -s -d "Phase 27 Chunk N complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

The loop script auto-deploys via pip install from git after each session.

NOTE: Run pytest as: python3 -m pytest tests/ --tb=short -q

IMPORTANT RULES:
- If a chunk takes longer than expected, TAKE THE TIME. Don't rush.
- If you get genuinely stuck on a chunk (can't figure out the approach,
  tests won't pass after multiple attempts), TABLE IT:
  1. Note what you tried and where you got stuck in HANDOFF.md
  2. Skip to the next chunk
  3. Send ntfy: "Chunk N tabled — need clarification on <issue>"
     curl -s -d "Chunk N tabled — <what you're stuck on>" ntfy.sh/p9SKpYzY70LlyK1N
  4. We'll discuss and come back to it
- If you need clarification on a design decision, ping ntfy:
  curl -s -d "Question: <your question>" ntfy.sh/p9SKpYzY70LlyK1N
- NEVER skip work silently. Either complete it, table it with notes, or ask.
```
