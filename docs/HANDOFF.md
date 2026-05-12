# Handoff — Phase 31: Sliding highlight + Chunk 3 queued

> Phase 31 Chunk 2 (custom notification sounds) shipped (2026-05-12, commit c5179ca).
> Sliding highlight UX improvement shipped (2026-05-12, commit 7b9e829).
> 898 pytest + 171 Vitest — all green. Chunk 3 (semantic color picker) not yet started.

## §1 Current state

- **mbair**: commit c5179ca deployed and healthy (`/healthz` → ok). Commit 7b9e829 not yet deployed.
- **Tests**: 898 pytest / 171 Vitest — all green.
- **PyPI**: v1.14.0 (no version bump — feature work, deploy from git+ssh).
- **Deploy pipeline**: `dist/` committed to git. Deploy via pip --force-reinstall
  --no-deps from git+ssh works end-to-end.
- **Open bugs**: 0.

## §2 What shipped in Phase 31 Chunk 2 (2026-05-12)

### Custom notification sounds (#73)

**Backend** (`web/api_ui.py`):
- `_SOUNDS_DIR = ~/.chatwire/sounds/`, `_VALID_SOUND_EXTS`, `_SOUND_TYPES`, `_SOUND_MODES` constants.
- `SoundsConfigBody` pydantic model.
- `GET /api/ui/sounds/config` — returns `{sent, received}` each one of
  `"default"` | `"none"` | `"custom"`.
- `POST /api/ui/sounds/config` — persists mode for sent and/or received;
  validates against `_SOUND_MODES`.
- `POST /api/ui/sounds/upload` — accepts FormData `sound_type` + `file`
  (WAV/MP3/OGG/M4A/AAC, ≤5 MB). Stores to
  `~/.chatwire/sounds/custom-{sent|received}.{ext}` (removes old file first).
  Sets config mode to `"custom"`.
- `GET /api/ui/sounds/custom-sent` and `custom-received` — `FileResponse`
  serving the uploaded files; 404 if none uploaded.
- `DELETE /api/ui/sounds/custom-sent` and `custom-received` — deletes custom
  file, resets config to `"default"`.
- Helper `_custom_sound_path(sound_type)` scans for any valid extension.

**Frontend** (`web/frontend/src/hooks/useSounds.ts`):
- Added `SoundMode` type, `SoundsConfig` interface, `configureSounds()` export.
- `playSentSound` / `playReceivedSound` now respect `"none"` mode and use
  `/api/ui/sounds/custom-*` URLs when mode is `"custom"`.
- Audio elements are lazily re-created when `configureSounds()` is called
  (old elements are cleared).

**Frontend** (`web/frontend/src/pages/ChatPage.tsx`):
- One-time `useEffect` on mount fetches `/api/ui/sounds/config` and calls
  `configureSounds()` so custom settings take effect before the first sound plays.

**Frontend** (`web/frontend/src/pages/SettingsPage.tsx`):
- Imports `configureSounds`, `SoundsConfig`, `SoundMode` from `useSounds`.
- `NotificationSoundsSection` component added (before Custom CSS in Appearance):
  - Two rows: Message Sent / Message Received.
  - Mode radio buttons: Default / None / Custom (selecting Custom requires upload).
  - **Preview** button — plays the current sound inline.
  - **Upload…** button — hidden `<input type="file">` for audio/*; upload
    POSTs to `/api/ui/sounds/upload`, invalidates query, calls
    `configureSounds()`.
  - **Reset to default** button — visible when mode is `"custom"`; DELETEs
    custom file, resets mode.
  - Inline flash ("Uploaded" / "Reset") on success via `toast` / local state.

**Tests** (`tests/test_sounds.py`):
- 33 new tests in 4 classes: `TestGetSoundsConfigDefaults`,
  `TestSetSoundsConfigValid`, `TestSetSoundsConfigInvalid`,
  `TestUploadValidation`, `TestCustomSoundPath`.

## §3 Open bugs

None.

## §4 Follow-ups (Phase 31 candidates)

**Remaining Phase 31 chunk**:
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

## §6 Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 31 — sliding highlight UX shipped (commit 7b9e829, not yet deployed).
  898 pytest, 171 Vitest — all green.

PRIORITY: Work through Phase 31 chunks in order:

Chunk 3: Full semantic color picker (#39)
  - Contrast-ratio badge (WCAG AA/AAA) next to each color row in ColorEditorSection
  - Hex/HSL display next to each color swatch (show current value)
  - Import JSON: upload a previously exported override dict (re-use the existing
    export format from ThemeExportSection — the colors dict inside the pack JSON)

After chunks, pick from §4.

Run: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
Run: node /home/mediafront/git/chatwire-dev/web/frontend/node_modules/.bin/vitest run
After frontend changes: node /home/mediafront/git/chatwire-dev/web/frontend/node_modules/.bin/vite build --outDir /home/mediafront/git/chatwire-dev/web/frontend/dist
Commit dist/ with source changes.
All tests must pass before committing.

DEPLOY:
  ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir --force-reinstall --no-deps 'chatwire @ git+ssh://git@github.com-chatwire/allenbina/chatwire-dev.git@main'"
  ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.bridge"
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"

Notify when done:
  curl -s -d "Phase 31 Chunk 3 done — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

NOTE: Run pytest as: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
NOTE: Run vitest as: node /home/mediafront/git/chatwire-dev/web/frontend/node_modules/.bin/vitest run
NOTE: Run build as: node /home/mediafront/git/chatwire-dev/web/frontend/node_modules/.bin/vite build --outDir /home/mediafront/git/chatwire-dev/web/frontend/dist
```
