# Handoff — Phase 35: Themes filter tab in installed plugins section

> Phase 35 session shipped (2026-05-12, commit 0c88e3b).
> 908 pytest + 176 Vitest — all green. Deployed to mbair.

## §1 Current state

- **mbair**: commit 0c88e3b deployed and healthy (`/healthz` → ok, v1.14.0).
- **chatwire-theme-rosepine**: still installed on mbair from git+ssh;
  `GET /api/ui/plugin-themes` returns all 3 variants (rose-pine, rose-pine-moon, rose-pine-dawn).
- **Tests**: 908 pytest / 176 Vitest — all green.
- **PyPI**: v1.14.0 (no version bump — feature work, deploy from git+ssh).
- **Deploy pipeline**: `dist/` committed to git. Deploy via pip --force-reinstall
  --no-deps from git+ssh works end-to-end.
- **Open bugs**: 0.

## §2 What shipped in Phase 35 (2026-05-12)

### Themes filter tab in installed plugins section

- Added `installedFilter` state (`'all' | 'theme'`) to `PluginsPage`.
- Two tab buttons ("All" / "Themes") rendered with `role="tab"` + `aria-selected`
  above the installed accordion; styled with pill borders matching the marketplace
  tag filter pills.
- `filteredPlugins` derivation: `installedFilter === 'theme'`
  → `plugins.filter((p) => p.tags.includes('theme'))`.
- "No theme plugins installed." hint shown when Themes tab is active but
  `filteredPlugins.length === 0` (while `plugins.length > 0`).
- **New test file**: `web/frontend/src/pages/PluginsPage.test.tsx` — 7 tests:
  - `renders "All" and "Themes" tab buttons`
  - `"All" tab is selected by default`
  - `shows all installed plugins when "All" tab is active`
  - `shows only theme-tagged plugins after clicking "Themes"`
  - `restores full list when switching back to "All"`
  - `shows "No theme plugins installed" when Themes tab active but none tagged`
  - `shows "No plugins installed." when plugin list is empty`

## §3 Open bugs

None.

## §4 Follow-ups (Phase 36+ candidates)

**Theme ecosystem**:
- Visual QA of theme picker dropdown with Rose Pine plugin schemes — needs interactive session on mbair.
- Visual QA of hover action bar, tapback tooltips, mark-all-read icon (Phase 33) — requires interactive session.
- Publish `chatwire-theme-rosepine` to PyPI so marketplace "Install" button works.
  Then update `plugins.json` `signed:true`.
- #43 Downloadable theme packages (Winamp sharing)
- #15 Per-theme custom CSS scoping (auto-prefix to `[data-theme="X"]`)

**Other features**:
- #53 Hiatus mode + reminders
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
- Public repo sync: chatwire-dev → chatwire (Phases 13-35 not synced)

## §5 Architecture notes

### Installed-plugins filter tabs (added Phase 35)
- State: `installedFilter: 'all' | 'theme'` in `PluginsPage`.
- Tab row: `role="tablist"` / `role="tab"` / `aria-selected`; same pill-border
  style as marketplace tag filters.
- Derivation: `filteredPlugins = installedFilter === 'theme' ? plugins.filter(p => p.tags.includes('theme')) : plugins`
- Empty-state precedence: if `plugins.length === 0` → "No plugins installed."
  else if `filteredPlugins.length === 0` → "No theme plugins installed."
  (The outer check must fire first so the theme-specific message doesn't
   appear on a fresh install with no plugins at all.)

### Theme plugin system (added Phase 33 Chunk 5)
- Entry-point group: `chatwire.themes` — each installed module exposes:
  - `SCHEMES: list[dict]` — `{name, label, isLight, swatch}` per variant
  - `CSS: str` — `[data-theme="<slug>"] { … }` blocks
- Backend: `GET /api/ui/plugin-themes` discovers EPs via `importlib.metadata`,
  validates each scheme dict, returns `{schemes, css}`.
- Frontend: `restorePluginThemes()` in `main.tsx` (early, pre-React) injects
  CSS; `useTheme` hook fetches again on mount to populate `pluginSchemes` state.
- Fallback: if active scheme is missing from merged list → resets to dracula/github-light.
- Style element ID: `chatwire-plugin-themes`
- chatwire-theme-rosepine installed on mbair at v1.0.0 (from git+ssh).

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
- Load order: theme CSS → plugin theme CSS → override CSS → accent override → custom CSS (last wins)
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

STATE: Phase 35 complete (commit 0c88e3b). 908 pytest, 176 Vitest — all green.
Themes filter tab added to installed plugins section.

BUGS (fix first, in order):

Bug 1 — Day/Night footer icon vanishes on click.
  When user enables Day/Night mode in settings, the Sun/Moon icon appears in the
  sidebar footer (Layout.tsx) but disappears immediately when clicked. The icon
  should toggle between the day and night scheme and stay visible as long as
  Day/Night mode is enabled (themeMode === 'auto'). Investigate state update
  causing re-render that hides the icon.

Bug 2 — Remove all Save buttons. Apply changes live.
  Every settings change should apply immediately on change (no Save button).
  This applies to ThemeSection, ColorEditorSection, NotificationSection,
  SoundSection, and any other settings panels that have a Save/Apply button.
  Use onChange/onBlur handlers to persist immediately. The Save button pattern
  is outdated for a modern SPA — changes should feel instant.

Bug 3 — Hover action bar UX overhaul.
  Current state: hovering a message shows TWO separate popups (TapbackBar +
  HoverActionBar). They disappear when mouse leaves the bubble, making them
  impossible to click. Fix:
  a) Merge into ONE horizontal bar that appears above the bubble on hover.
  b) Left side: row of quick-reaction emoji buttons (thumbs-up, heart, haha,
     emphasis/!!, question/?, thumbs-down) PLUS a smiley-face button that
     opens an extended emoji picker for custom reactions.
  c) Right side: 3 small action icons (reply, edit, unsend) separated from
     the emojis by a thin vertical divider. Use your judgment on icon choice
     and what looks best — match popular chat apps (Slack, Discord, iMessage).
  d) The bar must stay visible when the mouse moves from the bubble INTO the
     bar (use a hover group or small gap tolerance). Only dismiss when mouse
     leaves both bubble and bar.
  e) On mobile: triggered by 500ms long-press (existing behavior is fine).

THEN pick from remaining options (do as many as time allows):

Option A — Publish chatwire-theme-rosepine to PyPI so marketplace Install button works.
  Currently installed from git+ssh. To publish:
    cd chatwire-plugins/chatwire-theme-rosepine
    python -m build && twine upload dist/*
  Then update plugins.json signed:true entry and test Install flow.

Option B — Next feature: hiatus mode (#53), photo CDN (#38), or pinnable settings (#36).

Option C — Public repo sync: chatwire-dev → chatwire (Phases 13-35 not synced).

Option D — Downloadable theme packages (#43): export/import a ZIP of theme override
  JSON + optional icon, shareable like a Winamp skin.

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
  curl -s -d "Phase 36 complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

NOTE: Run pytest as: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
```
