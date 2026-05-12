# Handoff — Phase 33: Hover action bar, tapback tooltips, mark-all-read, dummy plugin

> Phase 33 shipped (2026-05-12, commit 4e35360).
> 900 pytest + 169 Vitest — all green. Deployed to mbair.

## §1 Current state

- **mbair**: commit 4e35360 deployed and healthy (`/healthz` → ok, v1.14.0).
- **Tests**: 900 pytest / 169 Vitest — all green.
- **PyPI**: v1.14.0 (no version bump — feature work, deploy from git+ssh).
- **Deploy pipeline**: `dist/` committed to git. Deploy via pip --force-reinstall
  --no-deps from git+ssh works end-to-end.
- **Open bugs**: 0.

## §2 What shipped in Phase 33 (2026-05-12)

### Chunk 1 — Hover action bar (reactions + reply + edit + unsend)

- **MessageBubble.tsx**: onMouseEnter/onMouseLeave → shows `HoverActionBar` floating
  above the bubble; 500ms onTouchStart/End long-press on mobile does the same.
- **HoverActionBar** (MessageBubble.tsx):
  - Left side: ❤️ 👍 👎 😂 ‼️ ❓ quick-reaction buttons → `POST /api/ui/tapback`
  - Right side: Reply (fires `onReply`), Edit (inline textarea), Unsend (confirm dialog)
  - Edit/Unsend buttons disabled + tooltip when macOS < 13 (Ventura)
  - Edit mode: inline `<input>` with Save/Cancel; Enter submits, Escape cancels
- **api_ui.py**: added `/tapback`, `/edit`, `/unsend` (all via AppleScript osascript)
  and `/macos-version` → `{major, minor}` for frontend Ventura gating.
- **ChatPage.tsx**: fetches `macosVersion` (staleTime: Infinity), wires `ventura` and
  `onReply` into `MessageList` → `MessageBubble`; holds `replyTo: Message | null` state.
- **ComposeBox.tsx**: new props `replyToGuid`, `replyToText`, `onClearReply`; shows
  dismissible "Replying to: …" banner; sends `reply_to_guid` in the POST body.
- **api.ts**: `sendTapback`, `unsendMessage`, `editMessage`, `getMacosVersion`;
  `sendMessage` gains optional `replyToGuid` param.

### Chunk 2 — Tapback sender tooltips

- **main.py `TAPBACK_SQL`**: replaced `COUNT(*)/GROUP BY` with per-row join on
  `handle` table to get `sender_handle` + `date` per tapback.
- **`_fetch_tapbacks`**: now returns `{type, senders: [{name, time}]}` instead of
  `{type, count}`.  `is_from_me → "You"`, otherwise `_name(handle_str)`.
- **TapbackBar** (MessageBubble.tsx): `title` tooltip = `"Name · time\nName · time"`;
  compact display still shows `❤️ 2` for multiple senders.
- **api.ts**: `Message.tapbacks` type updated to `{type, senders: {name, time}[]}[]`.
- **main.py**: `guid` field now included in `history_for` and `history_for_group`
  response entries (needed for reply-to wiring).

### Chunk 3 — Mark-all-read contextual footer icon

- **Layout.tsx**: shares `['conversations']` query cache (no extra network request);
  `hasUnseen` drives conditional render of `CheckCheck` icon in sidebar footer.
  Clicking calls `markAllSeen` mutation; clears app badge on success.
- **ConversationList.tsx**: removed old `hasUnseen` check and "Mark all read" text
  button from the top of the list.
- Tests: 2 old ConversationList "Mark all read" button tests removed; 1 updated
  to assert the button is absent from ConversationList.

### Chunk 4 — Dummy test plugin for marketplace testing

- **`chatwire-plugins/chatwire-example/`**: minimal `pyproject.toml` (TIER=ui) +
  `chatwire_example/__init__.py` (no-op). For testing the install/uninstall flow.
- **plugins.json**: added `chatwire-example` entry with icon `🧪`.

### Follow-ups (done)

- Uninstalled `chatwire-ntfy` from mbair (was still pip-installed).
- Deleted `~/.chatwire/plugin_registry_cache.json` on mbair to force refresh.

## §3 Open bugs

None.

## §4 Follow-ups (Phase 34+ candidates)

**Phase 33 Chunk 5** (queued, not yet started):
- Extract Rose Pine built-in theme to a plugin (`chatwire-theme-rosepine`).
  See original spec in §6 below.

**Plugin system**:
- Registry cache was cleared on mbair; next startup will re-fetch `plugins.json`.

**Theme ecosystem**:
- Visual QA of unified theme dropdown — needs interactive session on mbair.
- #53 Hiatus mode + reminders
- #43 Downloadable theme packages (Winamp sharing)
- #15 Per-theme custom CSS scoping (auto-prefix to `[data-theme="X"]`)

**Other features**:
- #41 Demo app on chatwire.app
- #38 Photo CDN
- #36 Pinnable settings
- #20 Automation engine + #28 trigger grammar
- #27 MQTT output + #23 data exposure warning
- #65 Offline mode
- #14 Theme plugin registration
- #24 Discord server
- #21, #22 Documentation
- #25 Uninstaller testing
- #1 Mac DMG, #2 Custom marketplaces

**Infrastructure**:
- Set up plinux-local test env (chat.db snapshot, separate port)
- Public repo sync: chatwire-dev → chatwire (Phases 13-33 not synced)

## §5 Architecture notes

### Hover action bar (added Phase 33)
- Triggered by `group/bubble` hover (desktop) or 500ms long-press (mobile).
- `HoverActionBar` renders as `absolute bottom-full` above the bubble content div.
- Quick reactions → `POST /api/ui/tapback {rowid, type}` → AppleScript `react with reaction`.
- Edit/Unsend require Ventura (macOS 13+); `GET /api/ui/macos-version` returns
  `{major, minor}`, fetched once at stale:Infinity in ChatPage.
- Reply → sets `replyTo: Message | null` in ChatPage; ComposeBox shows banner and
  passes `reply_to_guid` to `/api/ui/send`. (AppleScript doesn't wire threading in
  Messages.app, but the guid is sent informally for future backend support.)

### Tapback senders (updated Phase 33)
- `_fetch_tapbacks` returns `{type, senders: [{name, time}]}[]` per guid.
- `TapbackBar` title tooltip shows "Name · HH:MM AM/PM" per sender.

### Mark-all-read footer icon (added Phase 33)
- `CheckCheck` from lucide, sidebar footer, appears only when `hasUnseen`.
- Shares `['conversations']` query — no extra network request vs. ConversationList.

### Plugin marketplace filtering (updated Phase 32)
- `plugins.json` now has `tags` on all entries; no deprecated entries remain.
- Frontend `MarketplaceSection` filters: `p.deprecated || installedNames.has(p.pypi) || installedNames.has(p.name)` → exclude.

### Color editor — contrast pairs (added Phase 31 Chunk 3)
- `CONTRAST_PAIRS` in `SettingsPage.tsx` maps each CSS variable to its semantic
  background partner for WCAG contrast checking.
- `ContrastBadge` renders a 9px pill: AAA (≥7), AA (≥4.5), AA⁺ (≥3), ✗ (<3).
- Import JSON format: `{"theme": "<slug>", "colors": {"<var>": "<HSL>", ...}}`
  — identical to the Export JSON format from `exportJson()`.

### Custom notification sounds (added Phase 31 Chunk 2)
- Sound files: `~/.chatwire/sounds/custom-{sent|received}.{ext}` (ext = wav/mp3/ogg/m4a/aac)
- Config in `~/.chatwire/config.json`: `web.sounds.{sent,received}` = `"default"|"none"|"custom"`
- Default sounds still at `/static/sounds/sent.wav` and `received.wav`
- Custom sounds served at `/api/ui/sounds/custom-sent` / `custom-received`
- `useSounds.ts` module-level config: call `configureSounds({sent, received})` to switch modes
  at runtime (ChatPage does this on mount; SettingsPage does it on each change).
- File scanner: `_custom_sound_path(type)` iterates extensions to find the stored file.

### Deploy pipeline (updated 2026-05-12)
- `dist/` is committed to git — no separate scp step
- Deploy: `pip install --no-cache-dir --force-reinstall --no-deps 'chatwire @ git+ssh://git@github.com-chatwire/allenbina/chatwire-dev.git@main'`
- Restart: `/bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.bridge`
- Health: `/usr/bin/curl -sf localhost:8723/healthz`

### Frontend build
- After any frontend code change: `npm --prefix /home/mediafront/git/chatwire-dev/web/frontend run build`
- Commit the updated `dist/` with the source changes
- `.gitattributes` treats JS/CSS in dist/ as binary (no line-level diffs)

### Theme import preference cascade (added Phase 31 Chunk 1)
- Theme pack JSON: add `"scheme_dark": "<slug>"` and/or `"scheme_light": "<slug>"`
- Slugs validated against `_KNOWN_SCHEMES` in `theme_loader.py`
- Frontend cascade rules (in `ThemePackSection.applyPack`):
  - Both set → update both, keep user's mode (auto/dark/light)
  - Dark only → update autoDark, force mode=dark
  - Light only → update autoLight, force mode=light
  - Neither → no change
- Clearing overrides: `DELETE /api/ui/theme-override?theme=<slug>` for each affected
  scheme, then `restoreThemeOverride()` to re-inject remaining overrides.

### Theme override system (added Phase 30)
- Files: `~/.chatwire/theme-overrides/<slug>.json` → `{"colors": {"primary": "265 89% 78%", ...}}`
- CSS format: `[data-theme="<slug>"] { --primary: 265 89% 78%; }` — scoped to theme slug
- Style element ID: `chatwire-theme-override` (injected into `<head>`)
- Load order: theme CSS → override CSS → accent override → custom CSS (last wins)
- HSL format: space-separated triplets without `hsl()` wrapper (Tailwind v4 requirement)
- Color variables editable: 20 (background, foreground, primary, primary-foreground,
  secondary, secondary-foreground, muted, muted-foreground, card, card-foreground,
  accent, border, input, destructive, success, warning, info, msg-me, msg-them, msg-sms)

### SMS reaction detection (updated Phase 32)
- Module: `web/sms_reactions.py` — imported by `web/main.py`
- Text reactions: accepts straight `"` AND curly `\u201c`/`\u201d` quotes around message text
- Android zero-width spaces stripped before matching (hair space, ZWNJ, ZWJ, BOM)
- Media reactions: `^(Liked|Loved|...|😢)\s+(?:to\s+)?a[n]?\s+(image|photo|video|GIF|sticker|attachment)$`
- Backward search window: 50 messages

### Whitelist contact cards
- `GET /api/ui/whitelist` returns `{contacts: [{name, handles[], whitelisted}], group_chats: [...]}`
- Frontend groups handles by contact with expand/collapse per card

## §6 Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 33 complete (commit 4e35360). 900 pytest, 169 Vitest — all green.

PRIORITY: Phase 33 Chunk 5 (queued from last session):

Chunk 5: Extract a built-in theme to a plugin (#10)
  - Pick one built-in scheme (e.g. Rose Pine) and move it out of
    schemes.css into chatwire-plugins/chatwire-theme-rosepine/
  - pyproject.toml with TIER = "ui", entry point registers the scheme
  - Remove Rose Pine from built-in schemes.css (19 remain)
  - Add to plugins.json with icon "🎨"
  - Test lifecycle: install → appears in dropdown → apply → remove →
    falls back → reimport → works again
  - Also create an example/template theme plugin with comments for
    community theme authors

FOLLOW-UPS (after Chunk 5 if time):
  - Visual QA note: hover action bar, tapback tooltips, mark-all-read
    icon require interactive session on mbair — skip and note if headless.
  - Public repo sync: chatwire-dev → chatwire (Phases 13-33 not synced)

Run: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
Run: npm --prefix /home/mediafront/git/chatwire-dev/web/frontend test -- --run
After frontend changes: npm --prefix /home/mediafront/git/chatwire-dev/web/frontend run build
Commit dist/ with source changes.
All tests must pass before committing.

DEPLOY:
  ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir --force-reinstall --no-deps 'chatwire @ git+ssh://git@github.com-chatwire/allenbina/chatwire-dev.git@main'"
  ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.bridge"
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"

After work — commit, push, deploy, and notify:
  curl -s -d "Phase 33 Chunk 5 complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

NOTE: Run pytest as: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
```
