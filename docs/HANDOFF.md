# Handoff — Phase 30: Theme color editor (complete)

> Phase 29 deployed + Phase 30 (theme color variable editor) shipped in
> this session (2026-05-12). 855 pytest + 171 Vitest — all green.

## §1 Current state

- **mbair**: commit 6d1637e deployed and healthy (`/healthz` → ok).
- **Tests**: 855 pytest / 171 Vitest — all green.
- **PyPI**: v1.14.0 (no version bump — feature work, deploy from git+ssh).
- **Deploy pipeline**: `dist/` committed to git. Deploy via pip --force-reinstall
  --no-deps from git+ssh works end-to-end.
- **Open bugs**: 0.

## §2 What shipped in Phase 30 (2026-05-12)

### Phase 29 deploy (previously pending)
- Deployed commit 280d174 (Phase 29: SMS reactions, whitelist UI, Apprise,
  video stub fix) to mbair via pip force-reinstall.

### Phase 30 — Theme color editor (#79)

**Backend** (`web/api_ui.py`):
- `GET /api/ui/theme-override/css` — returns combined `[data-theme="X"] { … }`
  CSS for all themes that have stored overrides. Frontend injects this on
  page load so overrides survive reloads.
- `GET /api/ui/theme-override?theme=<slug>` — returns stored colors dict for
  a specific theme (empty dict if no overrides yet).
- `PATCH /api/ui/theme-override` — body `{theme, colors}` — merges into
  `~/.chatwire/theme-overrides/<slug>.json`. Empty-string values clear a key.
- `DELETE /api/ui/theme-override?theme=<slug>` — removes the override file.
- Security: unknown CSS var keys, values with `{};:<>`, and invalid slugs all
  rejected via the `_COLOR_VARS` allowlist and `_safe_value` from theme_loader.

**Frontend** (`web/frontend/src/hooks/useTheme.ts`):
- `applyThemeOverride(css)` — injects/updates `<style id="chatwire-theme-override">`
  in `<head>`.
- `restoreThemeOverride()` — async, fetches `/api/ui/theme-override/css` and
  applies the CSS. Called from the reconcile effect alongside accent/customCss.

**Frontend** (`web/frontend/src/pages/SettingsPage.tsx`):
- `ColorEditorSection` — new section in the Appearance accordion (between
  Color Scheme and Decorations).
- Shows 20 color variables in 4 groups: Core (8), Surfaces (5), Semantic (4),
  Chat (3).
- Each row: `<input type="color">` swatch + label. Overridden vars shown with
  a `•` dot.
- On change: converts hex → HSL string, live-sets CSS var on
  `documentElement`, then PATCH-saves to backend and re-injects CSS.
- Export JSON: downloads `{theme, colors}` as `chatwire-override-<slug>.json`.
- Reset: DELETEs the override file, removes inline CSS vars, clears injected
  style block.

**Tests** (`tests/test_theme_override.py`):
- 28 new pytest tests covering write/read/delete, CSS generation, merge
  semantics, explicit key clearing, multi-theme isolation, and all security
  edge cases (CSS injection via value, unknown keys, corrupted JSON, invalid
  slug filenames).

## §3 Open bugs

None.

## §4 Follow-ups (Phase 31 candidates)

**Theme ecosystem follow-ups**:
- #39 Full semantic color picker — 20 swatches already ship in ColorEditorSection;
  this ticket asks for a dedicated picker modal with contrast-ratio feedback and
  a WCAG pass/fail indicator. Can build on top of Phase 30 infrastructure.
- #73 Audio alerts — editable sounds, sound packs
- #53 Hiatus mode + reminders
- #43 Downloadable theme packages (Winamp sharing)
- #15 Per-theme custom CSS scoping (CSS scope to `[data-theme="X"]` auto-prefix)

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
- Public repo sync: chatwire-dev → chatwire (Phases 13-30 not synced)

## §5 Architecture notes

### Deploy pipeline (updated 2026-05-12)
- `dist/` is committed to git — no more separate scp step
- Deploy: `pip install --no-cache-dir --force-reinstall --no-deps 'chatwire @ git+ssh://git@github.com-chatwire/allenbina/chatwire-dev.git@main'`
- Restart: `/bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.bridge`
- Health: `/usr/bin/curl -sf localhost:8723/healthz`

### Frontend build
- After any frontend code change: `npm --prefix /home/mediafront/git/chatwire-dev/web/frontend run build`
- Commit the updated `dist/` with the source changes
- `.gitattributes` treats JS/CSS in dist/ as binary (no line-level diffs)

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

## §6 Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 30 complete — theme color editor shipped (commit 6d1637e).
  Phase 29 + 30 deployed to mbair. 855 pytest, 171 Vitest — all green.

PRIORITY: Work through these chunks in order:

Chunk 1: Theme import preference cascade
  Spec at ~/.claude/projects/-home-mediafront/memory/project_chatwire_theme_import_spec.md
  Rules:
  - Always prefer the theme's color scheme on import.
  - Theme has dark+light → match user's mode, set both if auto.
  - Theme has only dark → switch user to dark.
  - Theme has only light → switch user to light.
  - Theme has unspecified scheme (no dark/light flag) → switch to light.
  - Theme has no scheme → keep user's current scheme.
  - Same rules for standalone color scheme import.
  - Clear user overrides (layer 3) for imported scheme(s) on import.
  - Overrides are PER-SCHEME (keyed by slug). Switching dracula→nord→dracula
    preserves dracula's overrides.
  - "Reset to defaults" clears overrides for current scheme only.
  Wire this into the theme pack loader and scheme switching logic.
  The old standalone accent color picker was already removed.
  Scheme dropdown already clears overrides+accent on switch.

Chunk 2: Custom notification sounds (#73)
  - Settings UI: two file upload slots (sent sound, received sound)
    with preview play buttons + "Reset to default" + "None" option
    (None = no sound for that event, different from default)
  - Backend: POST /api/ui/sounds/upload saves to ~/.chatwire/sounds/,
    GET /api/ui/sounds/custom-sent (and custom-received) serves them
  - Frontend: useSounds.ts checks for custom sounds first, falls back
    to /static/sounds/sent.wav and received.wav defaults
  - Settings section near the bottom of the Appearance page

Chunk 3: Full semantic color picker (#39)
  - Contrast-ratio badge (WCAG AA/AAA) next to each color row
  - Hex/HSL display next to swatch
  - Import JSON: upload a previously exported override dict

After chunks, pick from §4.

Run: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
Run: npm --prefix /home/mediafront/git/chatwire-dev/web/frontend test -- --run
After frontend changes: npm --prefix /home/mediafront/git/chatwire-dev/web/frontend run build
Commit dist/ with source changes.
All tests must pass before committing.

DEPLOY:
  ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir --force-reinstall --no-deps 'chatwire @ git+ssh://git@github.com-chatwire/allenbina/chatwire-dev.git@main'"
  ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.bridge"
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"

Notify when done:
  curl -s -d "Phase 31 done — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

NOTE: Run pytest as: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
```
