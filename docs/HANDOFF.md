# Handoff — Phase 15: PWA Icons + Favicon Fix

> All plugin sandbox chunks (1, 2, 3) shipped in Phase 11.
> Phase 12 (HSL theme system), Phase 13 (media Show all),
> Phase 14 (custom CSS scoping), and Phase 15 (PWA icons + serving fix)
> are committed, pushed, and deployed.

## 1. State

- **mbair**: DEPLOYED — Phase 15 live.
  - Frontend dist SCP'd; `web/main.py` also SCP'd to package dir.
  - Health check: `{"ok":true,"version":"1778445029","release":"1.11.0"}`.
- **Tests**: 132 green (790841e).
- **Last commit**: `790841e` — feat(pwa): regenerate icons + fix PWA static file serving.

## 2. What shipped last session (790841e)

### Phase 15 — PWA icons regenerated + PWA serving fixed

- **Problem 1 (icons)**: `web/frontend/public/icons/icon-192.png` and
  `icon-512.png` were stale placeholder images from the Vite scaffold. They
  didn't match the chatwire favicon design.
- **Fix 1**: New script `scripts/gen_pwa_icons.py` generates both PNGs from
  the favicon spec (Lato-Bold, #bd93f9 rounded-rect, #282a36 "c") using
  Pillow 7-compatible primitives. Both icons regenerated.

- **Problem 2 (favicon)**: `web/frontend/index.html` referenced `/app/vite.svg`
  as the browser favicon — a path that never existed in this server setup.
  The `apple-touch-icon` and `<link rel="manifest">` hrefs had the same stale
  `/app/` prefix.
- **Fix 2**: Updated `index.html` to use `/static/favicon.svg` (already served
  by the `/static` mount) and removed the `/app/` prefixes.

- **Problem 3 (PWA serving)**: `web/main.py` only mounted `/assets/` from the
  React dist. The service worker (`/sw.js`), workbox chunk (`/workbox-*.js`),
  PWA manifest (`/manifest.webmanifest`), `registerSW.js`, and icon directory
  (`/icons/`) were all absorbed by the SPA catch-all and returned `index.html`
  instead of their actual files — breaking installability.
- **Fix 3**: Added `/icons` StaticFiles mount and explicit FileResponse routes
  for `/manifest.webmanifest`, `/sw.js`, `/registerSW.js`, `/workbox-*.js`.
  Verified all return 200 with correct content-types on mbair.

- Visual QA (icon rendering on home screen) requires mbair GUI — note for Allen.

## 3. Task list — Phase 15

- [x] Regenerate icon-192.png + icon-512.png (scripts/gen_pwa_icons.py)
- [x] Fix index.html favicon path (/app/vite.svg → /static/favicon.svg)
- [x] Fix index.html apple-touch-icon + manifest paths (drop /app/ prefix)
- [x] Fix main.py: mount /icons, add routes for manifest/SW/workbox
- [x] npm run build (clean, 132 tests green)
- [x] Deploy dist + main.py to mbair, health check passes
- [x] Verify /static/favicon.svg, /icons/icon-192.png, /manifest.webmanifest, /sw.js all return 200

## 4. Other follow-ups (not yet done)

- Visual QA of favicon on browser tab and PWA icon on iOS/macOS home screen
  (requires mbair GUI — note for Allen)
- Add `purpose: "maskable"` icon variant with safe-zone padding for Android
  adaptive icons (currently 512×512 is reused for maskable without padding)

## 6. Next prompt

```
Read docs/HANDOFF.md in full.

STATE: Phase 15 (PWA icons + favicon fix) is committed, pushed, and deployed.
  132 tests green. Health check passes.
  All PWA static routes verified: /static/favicon.svg, /icons/icon-192.png,
  /manifest.webmanifest, /sw.js all return 200 with correct content-types.

STEP 1: Pick a follow-up from §4 or any quality improvement worth shipping.
  Options:
    a) Add a proper maskable icon variant for Android adaptive icons —
       icon-512-maskable.png with ~20% safe-zone padding (background fills
       the full square, glyph centred within inner 60% circle). Update
       vite.config.ts manifest icons entry to reference it.
    b) Any other polish or bug fix you can identify by reading the code.

STEP 2: Build + test (npm run build && npm test -- --run).
  If green, deploy:
    SITE="/Users/allen/.local/pipx/venvs/chatwire/lib/python3.14/site-packages/web"
    ssh mbair "rm -rf $SITE/frontend/dist"
    scp -r web/frontend/dist mbair:"$SITE/frontend/dist"
    # If any Python files changed, also:
    # scp web/<file>.py mbair:"$SITE/<file>.py"
    ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web"
    ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"

STEP 3: Update HANDOFF.md and push.
```
