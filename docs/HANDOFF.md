# Handoff — Phase 31: Theme import preference cascade (Chunk 1)

> Phase 31 Chunk 1 (theme import cascade) shipped (2026-05-12, commit 9556866).
> 865 pytest + 171 Vitest — all green. Deployed to mbair.

## §1 Current state

- **mbair**: commit 9556866 deployed and healthy (`/healthz` → ok).
- **Tests**: 865 pytest / 171 Vitest — all green.
- **PyPI**: v1.14.0 (no version bump — feature work, deploy from git+ssh).
- **Deploy pipeline**: `dist/` committed to git. Deploy via pip --force-reinstall
  --no-deps from git+ssh works end-to-end.
- **Open bugs**: 0.

## §2 What shipped in Phase 31 Chunk 1 (2026-05-12)

### Theme import preference cascade

**Backend** (`web/theme_loader.py`):
- `_KNOWN_SCHEMES` set — 20 built-in slugs matching `allSchemes` in `useTheme.ts`.
- `parse_package()` now accepts optional `scheme_dark` and `scheme_light` fields.
  Values are validated against `_KNOWN_SCHEMES`; unknown/non-string values are
  silently dropped (never stored).

**Backend** (`web/api_ui.py`):
- `ThemePackSaveBody` gets `scheme_dark`/`scheme_light` optional fields.
- `GET /api/ui/theme-packages` list includes `scheme_dark`/`scheme_light` per pack.
- `POST /api/ui/theme-packages/apply` response includes `scheme_dark`/`scheme_light`.
- `POST /api/ui/theme-packages/save` round-trips scheme fields to the JSON file.

**Frontend** (`web/frontend/src/pages/SettingsPage.tsx`):
- `ThemePackMeta` / `ThemePackPayload` interfaces include `scheme_dark`/`scheme_light`.
- `ThemePackSection` now calls `useTheme()` to access `themeMode`, `setThemeMode`,
  `setAutoDark`, `setAutoLight`.
- `applyPack()` implements the full cascade:
  - dark+light both set → update both autoDark/autoLight, keep user's mode.
  - dark only → set autoDark, force mode to dark.
  - light only → set autoLight, force mode to light.
  - neither → no scheme change.
  - Clears per-scheme color overrides (layer 3) for affected schemes via
    `DELETE /api/ui/theme-override?theme=<slug>`.
  - Re-fetches and re-injects override CSS so remaining themes still show tweaks.
- `buildCurrentPackage()` snapshots `autoDark`/`autoLight` into exported packs.
  Round-trip: export → import restores scheme selection.
- Imports `restoreThemeOverride` from `useTheme.ts`.

**Tests** (`tests/test_theme_loader.py`):
- `TestSchemeFields` — 10 new tests covering: valid slugs accepted, unknown slugs
  rejected, non-string rejected, injection attempt rejected, all 20 known slugs
  accepted, absent fields default to `None`.

## §3 Open bugs

None.

## §4 Follow-ups (Phase 31 candidates)

**Remaining Phase 31 chunks (in order)**:
- Chunk 2: Custom notification sounds (#73)
  - Settings UI: two file upload slots (sent, received) + preview + Reset + None
  - Backend: `POST /api/ui/sounds/upload`, `GET /api/ui/sounds/custom-sent` /
    `custom-received`
  - Frontend: `useSounds.ts` checks custom sounds first, falls back to defaults
  - Section near bottom of Appearance accordion
- Chunk 3: Full semantic color picker (#39)
  - Contrast-ratio badge (WCAG AA/AAA) next to each color row
  - Hex/HSL display next to swatch
  - Import JSON: upload a previously exported override dict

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

## §6 Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 31 Chunk 1 complete — theme import preference cascade shipped (commit 9556866).
  865 pytest, 171 Vitest — all green. Deployed to mbair.

PRIORITY: Work through Phase 31 chunks in order:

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
  curl -s -d "Phase 31 Chunk 2 done — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

NOTE: Run pytest as: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
```
