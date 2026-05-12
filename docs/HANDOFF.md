# Handoff — Phase 31: Chunk 3 shipped

> Phase 31 Chunk 3 (semantic color picker enhancements) shipped (2026-05-12, commit e840061).
> 898 pytest + 171 Vitest — all green. Deployed to mbair.

## §1 Current state

- **mbair**: commit e840061 deployed and healthy (`/healthz` → ok, v1.14.0).
- **Tests**: 898 pytest / 171 Vitest — all green.
- **PyPI**: v1.14.0 (no version bump — feature work, deploy from git+ssh).
- **Deploy pipeline**: `dist/` committed to git. Deploy via pip --force-reinstall
  --no-deps from git+ssh works end-to-end.
- **Open bugs**: 0.

## §2 What shipped in Phase 31 Chunk 3 (2026-05-12)

### Semantic color picker enhancements (#39)

**Frontend** (`web/frontend/src/pages/SettingsPage.tsx`):

- `_hexToLuminance(hex)` — converts `#rrggbb` to WCAG 2.1 relative luminance.
- `_contrastRatio(hex1, hex2)` — returns WCAG contrast ratio (1–21).
- `CONTRAST_PAIRS` map — for each of the 20 editable color variables, defines
  which variable it should be measured against (e.g. `foreground` vs `background`,
  `primary-foreground` vs `primary`, `muted-foreground` vs `muted`, etc.).
- `ContrastBadge` component — tiny 9px pill to the right of each color row:
  - `AAA` (green, ≥7:1), `AA` (primary color, ≥4.5:1),
    `AA⁺` (warning, ≥3:1, large-text AA), `✗` (destructive, <3:1).
  - `title` tooltip shows the exact ratio, e.g. "Contrast ratio 8.3:1".
- Hex display — `#rrggbb` value shown in tabular-nums monospace to the right of
  each label, so the exact current value is always visible without hovering.
- Import JSON — new "Import JSON" button next to "Export JSON":
  - Hidden `<input type="file" accept=".json">` opens a file picker.
  - Accepts the same format exported by `exportJson()`:
    `{"theme": "…", "colors": {"background": "270 60% 10%", …}}`.
  - Applies all colors to the DOM immediately, PATCHes the server, and
    re-injects the CSS override via `applyThemeOverride`.
  - Shows a toast: "Imported N color overrides".
- Color row grid changed from `grid-cols-2` to `grid-cols-1` to accommodate
  the hex value + contrast badge without truncation.

## §3 Open bugs

None.

## §4 Follow-ups (Phase 31+ candidates)

**Theme ecosystem follow-ups**:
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
- Public repo sync: chatwire-dev → chatwire (Phases 13-31 not synced)

## §5 Architecture notes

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

### SMS reaction detection (updated Phase 29)
- Module: `web/sms_reactions.py` — imported by `web/main.py`
- Text reactions: `^(Liked|Loved|...|😢)\s+(?:to\s+)?"(.+)"$`
- Media reactions: `^(Liked|Loved|...|😢)\s+(?:to\s+)?a[n]?\s+(image|photo|video|GIF|sticker|attachment)$`
- Backward search window: 50 messages

### Whitelist contact cards
- `GET /api/ui/whitelist` returns `{contacts: [{name, handles[], whitelisted}], group_chats: [...]}`
- Frontend groups handles by contact with expand/collapse per card

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 31 complete + interactive QA fixes shipped (commit 6e1b26c).
  898 pytest, 171 Vitest — all green.

PRIORITY: Work through these chunks in order:

Chunk 1: Plugin system cleanup
  Problems:
  - chatwire-ntfy still shows as installed even though Apprise replaced it.
    The ntfy plugin directory still exists at chatwire-plugins/chatwire-ntfy/.
    Delete it. Remove from plugins.json (already marked deprecated).
  - Installed plugins should NOT appear in the marketplace section.
    Check PluginsPage.tsx line ~821: installedNames matching may be wrong
    (comparing pypi name vs dist_name vs plugin name inconsistently).
  - Add chatwire-webhook to plugins.json so it shows in marketplace.
  - Add a dummy/example plugin to plugins.json for testing (e.g. chatwire-stats
    with description "Message statistics dashboard" — doesn't need real code,
    just a marketplace entry so there's something uninstalled to test with).
  Fix: clean up chatwire-plugins/, update plugins.json, fix the
  installed-vs-marketplace filtering logic in PluginsPage.tsx.

Chunk 2: Notification depth text overflow ("Tinfoil Hat" setting)
  The notification_depth setting text overflows its container on the
  Plugins page. Find where notification depth options are rendered
  (likely in SettingsPage.tsx around line 1243-1321 per the audit) and
  add text wrapping (break-words, overflow-hidden, or max-width).
  Also check the Plugins page for any text that overflows its card.

Chunk 3: Theme dropdown + color picker confirmed working
  Verify the new unified theme dropdown (single dropdown with all 20
  schemes grouped Dark/Light + Day/Night checkbox) works correctly:
  - Switching schemes updates the color editor swatches
  - Day/Night checkbox shows/hides night scheme picker
  - Per-scheme overrides persist across switches
  - "Reset to defaults" clears current scheme overrides only
  If anything is broken, fix it. If it works, close issue #13 (task #13).

After chunks, pick from §4 follow-ups.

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
  curl -s -d "Phase 32 Chunk N complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

NOTE: Run pytest as: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
```
