# Handoff — Phase 32: Plugin cleanup, text overflow, SMS unicode

> Phase 32 shipped (2026-05-12, commit 38a79d8).
> 898 pytest + 171 Vitest — all green. Deployed to mbair.

## §1 Current state

- **mbair**: commit 38a79d8 deployed and healthy (`/healthz` → ok, v1.14.0).
- **Tests**: 898 pytest / 171 Vitest — all green.
- **PyPI**: v1.14.0 (no version bump — feature/fix work, deploy from git+ssh).
- **Deploy pipeline**: `dist/` committed to git. Deploy via pip --force-reinstall
  --no-deps from git+ssh works end-to-end.
- **Open bugs**: 0.

## §2 What shipped in Phase 32 (2026-05-12)

### Chunk 1 — Plugin system cleanup

- **Deleted** `chatwire-plugins/chatwire-ntfy/` directory and `chatwire-ntfy.md`
  (replaced by chatwire-apprise; package already uninstalled on mbair).
- **Updated** `chatwire-plugins/plugins.json`:
  - Removed deprecated `chatwire-ntfy` entry.
  - Added `chatwire-webhook` (action/notify tags, pypi: chatwire-webhook).
  - Added `chatwire-stats` (ui tag, unsigned, dummy marketplace entry for testing).
  - Added `tags` arrays to all existing entries.
- **Fixed** `MarketplaceSection` in `PluginsPage.tsx`:
  - Added `deprecated?: boolean` to `RegistryPlugin` interface.
  - `filtered` now excludes `p.deprecated` entries AND already-installed plugins
    (`installedNames.has(p.pypi) || installedNames.has(p.name)`).
  - Previously, installed plugins showed an "Installed ✓" badge in the browse
    list; now they are hidden from the list entirely.

### Chunk 2 — Text overflow fixes

- **SettingsPage.tsx** — notification depth `<select>` elements: added `min-w-0`
  to force the flex-1 select to respect its container width (prevents long option
  labels like `'Minimal — "New message" (no sender, no content)'` from overflowing).
- **PluginsPage.tsx** — marketplace card descriptions: added `break-words`.
- **PluginsPage.tsx** — SchemaForm hint text: added `break-words`.

### Chunk 3 — Theme dropdown verified (code inspection, no fixes needed)

The unified theme dropdown shipped in 6e1b26c is correct:
- Scheme switch → `handleMainSchemeChange` updates `autoDark`/`autoLight`;
  `ColorEditorSection` MutationObserver on `data-theme` reloads per-scheme
  overrides from server automatically.
- Day/Night checkbox → `toggleDayNight` sets mode to `'auto'`; night scheme
  picker shown conditionally via `{isDayNight && ...}`.
- "Reset to defaults" → `DELETE /api/ui/theme-override?theme=<slug>` scoped
  to current scheme only.
- Visual QA skipped (headless) — note for next interactive session.

### Bonus — SMS reaction unicode fix (`web/sms_reactions.py`)

- Pre-existing uncommitted fix included in this commit.
- `_SMS_REACTION_RE` now accepts curly/unicode left+right double quotes
  (`\u201c`/`\u201d`) in addition to straight `"`.
- Strip Android zero-width spaces (hair space, ZWNJ, ZWJ, BOM) before matching.

## §3 Open bugs

None.

## §4 Follow-ups (Phase 33+ candidates)

**Plugin system**:
- On mbair, `chatwire-ntfy` may still be pip-installed — run
  `pip uninstall chatwire-ntfy` if it shows in the installed plugins list.
- Registry cache on mbair may still have the old `plugins.json` for up to 24h;
  delete `~/.chatwire/plugin_registry_cache.json` to force refresh.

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
- Public repo sync: chatwire-dev → chatwire (Phases 13-32 not synced)

## §5 Architecture notes

### Plugin marketplace filtering (updated Phase 32)
- `plugins.json` now has `tags` on all entries; no deprecated entries remain.
- Frontend `MarketplaceSection` filters: `p.deprecated || installedNames.has(p.pypi) || installedNames.has(p.name)` → exclude.
- `installedNames = new Set(plugins.flatMap((p) => [p.name, p.dist_name ?? '']))` — covers both Python module name and PyPI dist name.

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

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 32 complete (commit 38a79d8). 898 pytest, 171 Vitest — all green.

PRIORITY: Work through these chunks in order:

Chunk 1: Hover action bar — reactions + reply + edit + unsend (#9)
  See full spec at https://github.com/allenbina/chatwire-dev/issues/9
  Desktop: hover over message bubble → show floating action bar
  Mobile: long press (500ms) → show as centered popover with backdrop

  Left side (reactions): ❤️ 👍 👎 😂 ‼️ ❓ + emoji picker icon
  Right side (actions): Reply, Edit (from_me only), Unsend (from_me only)

  Sending reactions:
  - POST /api/ui/tapback with {rowid, type} → backend sends via AppleScript
  - Edit/Unsend: Ventura 13+ only. Grey out with tooltip on older macOS.
  - Reply: set reply_to context in ComposeBox, send with reply_to_guid

  Mobile long-press:
  - onTouchStart starts 500ms timer, onTouchEnd cancels if < 500ms
  - Show as popover with larger touch targets + backdrop tap to dismiss

Chunk 2: Tapback sender tooltips
  Change tapback data from {type, count} to {type, senders: [{name, time}]}
  Backend: _fetch_tapbacks needs to return per-sender data from
  associated_message_guid join (handle → name).
  Frontend: keep compact display (❤️ 2) but hover tooltip shows:
    "Karila · 3:45 PM
     Isaac · 3:47 PM"

Chunk 3: "Mark all read" contextual footer icon
  Add a checkmark icon (CheckCheck from lucide) to the sidebar footer
  that only appears when there are unread conversations. Clicking it
  calls markAllSeen (same as Shift+Escape). Follows the same pattern
  as the sun/moon icon — contextual, appears only when relevant.
  Remove the "Mark all read" text button from the top of ConversationList.

Chunk 4: Dummy test plugin for marketplace testing
  Create chatwire-plugins/chatwire-example/ with:
  - pyproject.toml (name: chatwire-example, TIER: ui)
  - Minimal __init__.py that does nothing (just registers as a plugin)
  - Add to plugins.json with icon "🧪" and description "Example plugin
    for testing install/uninstall. Does nothing."
  This gives us an uninstalled plugin in the marketplace to test the
  install/uninstall flow.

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

FOLLOW-UPS (do after chunks if time):
  - Uninstall chatwire-ntfy on mbair if still pip-installed
  - Delete stale plugin registry cache: rm -f ~/.chatwire/plugin_registry_cache.json

Run: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
Run: npm --prefix /home/mediafront/git/chatwire-dev/web/frontend test -- --run
After frontend changes: npm --prefix /home/mediafront/git/chatwire-dev/web/frontend run build
Commit dist/ with source changes.
All tests must pass before committing.

DEPLOY:
  ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir --force-reinstall --no-deps 'chatwire @ git+ssh://git@github.com-chatwire/allenbina/chatwire-dev.git@main'"
  ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.bridge"
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"

After EACH chunk — commit, push, deploy, and notify:
  curl -s -d "Phase 33 Chunk N complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

NOTE: Run pytest as: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
```
