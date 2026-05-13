# Handoff — Phase 33 Chunk 5: Rose Pine extracted to plugin

> Phase 33 Chunk 5 shipped (2026-05-12, commit aa00392).
> 900 pytest + 169 Vitest — all green. Deployed to mbair.

## §1 Current state

- **mbair**: commit aa00392 deployed and healthy (`/healthz` → ok, v1.14.0).
- **Tests**: 900 pytest / 169 Vitest — all green.
- **PyPI**: v1.14.0 (no version bump — feature work, deploy from git+ssh).
- **Deploy pipeline**: `dist/` committed to git. Deploy via pip --force-reinstall
  --no-deps from git+ssh works end-to-end.
- **Open bugs**: 0.

## §2 What shipped in Phase 33 Chunk 5 (2026-05-12)

### Theme plugin system (new)

- **Entry-point group**: `chatwire.themes` — third-party packages register via:
  ```toml
  [project.entry-points."chatwire.themes"]
  my_module = "my_module"
  ```
  Module must expose `SCHEMES: list[dict]` and `CSS: str`.

- **`GET /api/ui/plugin-themes`** (new endpoint in `api_ui.py`):
  Discovers all `chatwire.themes` entry points, validates and collects
  `{schemes, css}`, returns merged JSON. Called on frontend startup.

- **`useTheme.ts`** changes:
  - `allSchemes` (static constant) reduced from 20 → 17 (rose-pine family removed).
  - `pluginSchemes: SchemeInfo[]` state added to the hook.
  - Mount effect fetches `/api/ui/plugin-themes`, injects CSS as
    `<style id="chatwire-plugin-themes">`, merges plugin schemes into hook's
    returned `allSchemes`.
  - Fallback: if selected dark/light scheme disappears (plugin uninstalled),
    resets to dracula/github-light automatically.
  - `restorePluginThemes()` exported as standalone function for early injection.

- **`main.tsx`**: calls `restorePluginThemes()` before React mounts to avoid
  FOUC when a plugin scheme is the active theme.

### chatwire-theme-rosepine plugin

- **`chatwire-plugins/chatwire-theme-rosepine/`**: ships three variants:
  `rose-pine` (dark), `rose-pine-moon` (dark), `rose-pine-dawn` (light).
- `SCHEMES` provides picker metadata; `CSS` contains the full variable blocks.
- Added to `plugins.json` with icon "🎨", tags `["ui", "theme"]`, `signed: true`.

### Template plugins for community authors

- **`chatwire-plugins/chatwire-theme-example/`**: heavily commented starter
  with full variable reference, color format guide, and publish steps.
- **`chatwire-plugins/chatwire-theme-template/`**: alternate starter with
  detailed inline documentation and all required variables pre-filled.

### Built-in schemes.css

- Rose Pine family (3 blocks, 126 lines) removed from `schemes.css`.
- 17 built-in schemes remain.

## §3 Open bugs

None.

## §4 Follow-ups (Phase 34+ candidates)

**Theme ecosystem**:
- **Install chatwire-theme-rosepine on mbair** to restore Rose Pine in the UI:
  ```
  ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install \
    --no-cache-dir 'chatwire-theme-rosepine @ git+ssh://git@github.com-chatwire/allenbina/chatwire-dev.git@main#subdirectory=chatwire-plugins/chatwire-theme-rosepine'"
  ```
  Then restart to pick up the entry point.
- Visual QA of theme picker dropdown with plugin schemes — needs interactive session.
- Visual QA of hover action bar, tapback tooltips, mark-all-read icon
  (Phase 33 Chunks 1-3) — requires interactive session on mbair, skip headless.
- Publish chatwire-theme-rosepine to PyPI so it can be installed via marketplace.
- #53 Hiatus mode + reminders
- #43 Downloadable theme packages (Winamp sharing)
- #15 Per-theme custom CSS scoping (auto-prefix to `[data-theme="X"]`)

**Plugin marketplace**:
- `plugins.json` tag `"theme"` is new — may want to add a "Theme" filter tab
  in the Marketplace UI (currently only filters by installed/not-installed).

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

STATE: Phase 33 Chunk 5 complete (commit aa00392). 900 pytest, 169 Vitest — all green.
Theme plugin system shipped. Rose Pine moved to chatwire-theme-rosepine plugin.

PRIORITY (pick one):

Option A — Install chatwire-theme-rosepine on mbair to restore Rose Pine:
  ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install \
    --no-cache-dir 'chatwire-theme-rosepine @ git+ssh://git@github.com-chatwire/allenbina/chatwire-dev.git@main#subdirectory=chatwire-plugins/chatwire-theme-rosepine'"
  Verify GET /api/ui/plugin-themes returns 3 schemes.
  Restart services and health-check.

Option B — Marketplace UI: add "Theme" filter tab to PluginsPage for tag="theme" entries.

Option C — Public repo sync: chatwire-dev → chatwire (Phases 13-33 not synced).

Option D — Next feature: hiatus mode (#53), photo CDN (#38), or pinnable settings (#36).

VISUAL QA NOTE: hover action bar, tapback tooltips, mark-all-read icon, and
theme picker with plugin schemes require interactive session on mbair — skip and
note if headless.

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
  curl -s -d "Phase 34 complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

NOTE: Run pytest as: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
```
