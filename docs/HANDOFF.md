# Handoff — Phase 43: Hiatus settings live countdown + timer reset

> Phase 43 session shipped (2026-05-12, commit 338a52f).
> 1016 pytest + 183 Vitest — all green. Deployed to mbair (v1.14.0).

## §1 Current state

- **mbair**: commit 338a52f deployed and healthy (`/healthz` → ok, v1.14.0).
- **chatwire-theme-rosepine**: installed on mbair from git+ssh;
  `GET /api/ui/plugin-themes` returns all 3 variants (rose-pine, rose-pine-moon, rose-pine-dawn).
- **Tests**: 1016 pytest / 183 Vitest — all green.
- **PyPI**: v1.14.0 (no version bump — feature is pure frontend/config, deploy via git+ssh).
- **Deploy pipeline**: `dist/` committed to git. Deploy via pip --force-reinstall
  --no-deps from git+ssh works end-to-end.
- **Open bugs**: 0.

## §2 What shipped in Phase 43 (2026-05-12)

### Feature: Hiatus settings — live countdown + timer always resets on save

SettingsPage Notifications section now shows a live "Active — Xm left" status line
when hiatus is running (same `minutesLeft` formula as the sidebar banner, 30-second
ticker). Saving the hiatus form while active always restarts the timer from now —
useful when changing the silence window duration mid-hiatus.

**Backend (`web/main.py`):**
- `POST /api/settings/hiatus_settings` now uses a direct assignment
  `web["hiatus_started_at"] = time.time()` instead of `setdefault()`.
- Saving while hiatus is already active always resets the timer anchor to now.
- Disable path unchanged: `web["hiatus_started_at"] = 0`.

**Frontend (`web/frontend/src/pages/SettingsPage.tsx`):**
- Query type extended with `hiatus_started_at: number`.
- `hiatusNow` state (`useState(() => Date.now())`) drives the countdown.
- `useEffect` with 30 s `setInterval` (same pattern as `Layout.tsx`); only active
  when `data?.hiatus_enabled && hiatusStartedAt > 0`.
- `hiatusEndsAt` / `minutesLeft` computed from `hiatusStartedAt + duration`.
- Status line appears above the checkbox when hiatus is active:
  `"Active — {minutesLeft}m left · Saving will restart the timer from now."`

**Tests (`tests/test_hiatus_reminder_settings.py`, +6 → 1016 total):**
- New helper `_hiatus_post_logic()` replicates POST handler logic.
- New class `TestHiatusStartedAtReset` (6 tests):
  - `test_first_enable_sets_started_at`
  - `test_re_enable_same_duration_resets_started_at`
  - `test_re_enable_new_duration_resets_started_at`
  - `test_disable_clears_started_at`
  - `test_disable_sets_hiatus_enabled_false`
  - `test_enable_sets_hiatus_enabled_true`

**Visual QA note:** SettingsPage hiatus countdown requires an interactive session on
mbair to verify the "Active — Xm left" text appears and updates.

## §3 Open bugs

None.

## §4 Follow-ups (Phase 44+ candidates)

**Theme ecosystem**:
- Publish `chatwire-theme-rosepine` to PyPI (needs `TWINE_TOKEN` or `~/.pypirc`).
  Then update `plugins.json` `signed:true` and test marketplace Install flow.
- Visual QA of per-theme custom CSS editor: switch themes, verify editor changes.
- Visual QA of theme skin ZIP: download/import buttons — needs interactive session.
- Visual QA of theme picker dropdown with Rose Pine plugin schemes.
- Visual QA of hover action bar, tapback tooltips, mark-all-read icon (Phase 33).
- Visual QA of reminder contacts picker (Phase 39).
- Visual QA of hiatus sidebar indicator + End button + countdown (Phases 40–42).
- Visual QA of hiatus SettingsPage countdown (Phase 43).

**Other features**:
- #41 Demo app on chatwire.app
- #38 Photo CDN
- #36 Pinnable settings
- #20 Automation engine + #28 trigger grammar
- #27 MQTT output + #23 data exposure warning
- #65 Offline mode — already fully implemented (useOnline hook, sidebar banner,
  compose-box notice).
- #14 Theme plugin registration
- #24 Discord server
- #21, #22 Documentation
- #25 Uninstaller testing
- #1 Mac DMG, #2 Custom marketplaces

**Shared libraries for plugins** (post-RC):
- Expose Motion (Framer Motion) on `window.__chatwire` so plugins can use
  animations without bundling their own copy. ~34KB addition to core.
  Also consider Lottie if demand exists.

**Infrastructure**:
- Set up plinux-local test env (chat.db snapshot, separate port)
- Public repo sync: chatwire-dev → chatwire (Phases 13-43 not synced)

## §5 Architecture notes

### Hiatus settings countdown (added Phase 43)

- Query key: `['settings-notifications']` (shared with the rest of NotificationsSection)
- `hiatusNow` state drives countdown display (same pattern as Layout's `now` state).
- `useEffect` only installs the interval when `data?.hiatus_enabled && hiatusStartedAt > 0`.
- Status line: `text-warning` amber, placed between the section description and the
  `hiatus_enabled` checkbox.
- On save (POST): backend always writes `hiatus_started_at = time.time()` when enabling,
  so the timer anchor is always the most recent explicit save. Drop `setdefault()`.
- No auto-expire in SettingsPage — auto-expire lives in Layout.tsx only.

### Hiatus auto-off timer (added Phase 42)

- Config key: `cfg["web"]["hiatus_started_at"]` — epoch float; `0` = not set.
- Set by `POST /api/settings/hiatus_settings`: always `time.time()` (Phase 43 change).
- Cleared to `0` when hiatus is disabled.
- Read by `GET /api/ui/settings/notifications` → `hiatus_started_at: float`.
- Frontend computes `endsAt = hiatusStartedAt * 1000 + hiatusDurationMinutes * 60_000`.
- `minutesLeft = max(1, ceil((endsAt - now) / 60_000))` — shown as "· Xm left" suffix.
- Auto-expire: interval every 30 s in Layout.tsx; when `Date.now() >= endsAt`, fires `endHiatusMutation`.
- `endHiatusMutateRef` pattern avoids recreating the interval when the mutation
  object reference changes between renders.

### Hiatus dismiss (added Phase 41)

- Mutation key: n/a (useMutation, no key needed)
- Endpoint: `POST /api/settings/hiatus_settings` (same as SettingsPage uses)
- Payload: `FormData { hiatus_enabled: "false", hiatus_duration_minutes: "<N>" }`
  where `<N>` comes from the cached `['hiatus-status']` query data (default 30).
- On success: `qc.invalidateQueries({ queryKey: ['hiatus-status'] })` — the query
  re-fetches with `hiatus_enabled: false`, causing the banner to unmount.
- Button is disabled during `isPending` to prevent double-submit.
- Visual: `text-warning/70 hover:text-warning underline` — subtle, amber-tinted.

### Hiatus sidebar indicator (added Phase 40)

- Query key: `['hiatus-status']`
- Endpoint: `GET /api/ui/settings/notifications` (shared with SettingsPage)
- `staleTime: Infinity` — no background polling; hiatus rarely changes
- `refetchOnWindowFocus: true` — fresh state when user returns to the tab
- Banner position: between `ConversationList` and the "Offline" banner,
  inside `SidebarContent` in `Layout.tsx`
- Color: `bg-warning/10 border-warning/20 text-warning` (amber; defined CSS var)
- Icon: `PauseCircle` from lucide-react (w-3.5 h-3.5)

### Reminder contacts filter (added Phase 39)

- Config key: `cfg["web"]["reminder_contacts"]` — `list[str]` of handle strings.
- Default (empty list): reminder fires for ALL overdue whitelisted contacts.
- Non-empty list: `_fire_reminder_pushes` in `web/main.py` (line ~1980) compares
  each row's handle (lowercased) against the set; non-matching handles are skipped.
- GET reads from `web` section only; non-list values fall back to `[]`.
- POST accepts JSON string `reminder_contacts`; strips whitespace, drops blanks,
  raises HTTP 400 for non-list JSON.
- Frontend picker uses `/api/ui/settings/whitelist/grouped` for contact names;
  selecting a contact = adding all of that contact's `all_handles` to the filter.

### Notification settings config layout (clarified Phase 38)
Two distinct config sections:
- `cfg["notifications"]`: push-notification settings — `detail` ("rich" / "sender_only" /
  "private"), `notification_depth` (per-plugin map), `muted_contacts`.
- `cfg["web"]`: everything else that the web layer owns — hiatus, reminder (enabled,
  days, contacts), sounds, accent, custom CSS paths, port, bind, proxy_headers, etc.

### Per-theme custom CSS (added Phase 37)
- Storage: `~/.chatwire/custom-css/<slug>.css` (one file per theme slug)
- `_CUSTOM_CSS_DIR = Path.home() / ".chatwire" / "custom-css"` (in api_ui.py)
- Max size: 64 KB per theme (`_MAX_PER_THEME_CSS = 64 * 1024`)
- Slug validation: `_safe_name(slug)` from theme_loader (`^[a-z0-9][a-z0-9-]*$`)
- Combined endpoint: `GET /api/ui/custom-css/combined` → `{css, themes}`
  - `css`: `[data-theme="slug"] {\nraw_css\n}` blocks joined by `\n\n`
  - `themes`: `{slug: rawCss}` raw map for editor reconciliation
- Frontend LS key: `chatwire-custom-css-themes` (JSON `Record<string, string>`)
- `buildCombinedCustomCss()` in useTheme.ts: wraps each slug with `[data-theme]`
- `activeScheme` state in hook: updated in the theme-change effect alongside `applyTheme()`
- CSS nesting (`[data-theme] { .child { } }`) requires Chrome 112+/Firefox 117+/Safari 16.5+
- Load order: theme CSS → plugin theme CSS → override CSS → accent override → custom CSS (last wins)

### Theme skin ZIP (added Phase 36)
- Download endpoint: `GET /api/ui/theme-skin/download?theme=<slug>`
  - ZIP contains `override.json` (`{"theme", "colors"}`) + `manifest.json` (`{"theme", "exported", "app"}`)
  - Returns empty-colors ZIP (not 404) when no overrides are stored
  - Content-Disposition triggers browser download as `chatwire-override-<slug>.zip`
- Upload endpoint: `POST /api/ui/theme-skin/upload`
  - Accepts multipart `file` field; max 256 KB
  - Validates: valid ZIP, contains `override.json`, valid JSON, safe slug, known vars, safe values
  - Unknown vars and unsafe values silently dropped (not errors)
  - Overwrites any existing override file for the theme
- Frontend: `exportSkin()` creates `<a href="/api/ui/theme-skin/download?theme=...">` and clicks it
- Frontend: `handleImportZip()` POST via `FormData`, then reloads `theme-override` + `theme-override/css`
  if the skin's theme matches the active scheme
- Max ZIP size constant: `_SKIN_MAX_BYTES = 256 * 1024`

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

### Offline mode (added Phase 33, noted complete Phase 38)
- `useOnline.ts` hook: `navigator.onLine` + `window 'online'/'offline'` events.
- `Layout.tsx`: shows a red dot + "Offline" banner in the sidebar footer.
- `ComposeBox.tsx`: shows an inline notice above the compose area when offline.
- No backend component needed.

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

STATE: Phase 43 complete (commit 338a52f). 1016 pytest, 183 Vitest — all green.
Feature: Hiatus settings live countdown. SettingsPage now shows "Active — Xm left"
when hiatus is running (same minutesLeft formula as the sidebar banner, 30s ticker).
Saving the form while hiatus is active always resets the timer to now (changed
setdefault → direct assign in POST handler). Deployed to mbair (v1.14.0, healthy).
PyPI publish still blocked (needs TWINE_TOKEN or ~/.pypirc).

PRIORITY (pick one):

Option A — Publish chatwire-theme-rosepine to PyPI so marketplace Install works.
  Requires TWINE_TOKEN env var or ~/.pypirc with PyPI API token.
  Build: python3 -m build /home/mediafront/git/chatwire-dev/chatwire-plugins/chatwire-theme-rosepine
  Upload: TWINE_TOKEN=<token> python3 -m twine upload --non-interactive \
    /home/mediafront/git/chatwire-dev/chatwire-plugins/chatwire-theme-rosepine/dist/*

Option B — Public repo sync: chatwire-dev → chatwire (Phases 13-43 not synced).

Option C — #36 Pinnable settings: let users pin specific settings toggles to the
  sidebar footer for one-click access without navigating to Settings.

Option D — #38 Photo CDN or #14 theme plugin registration.

Option E — #20 Automation engine / #28 trigger grammar (larger, plan first).

VISUAL QA NOTE: hiatus sidebar indicator + dismiss button + countdown, hiatus
SettingsPage countdown, reminder contacts picker, per-theme custom CSS editor,
theme skin ZIP buttons, hover action bar, tapback tooltips, mark-all-read icon,
and Rose Pine theme picker all require an interactive session on mbair — skip and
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
  curl -s -d "Phase 44 complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

NOTE: Run pytest as: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
NOTE: npm test command works — use: npm --prefix /home/mediafront/git/chatwire-dev/web/frontend test -- --run
```
