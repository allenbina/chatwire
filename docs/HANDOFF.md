# Handoff — Phase 16: Maskable PWA Icon

> All plugin sandbox chunks (1, 2, 3) shipped in Phase 11.
> Phase 12 (HSL theme system), Phase 13 (media Show all),
> Phase 14 (custom CSS scoping), Phase 15 (PWA icons + serving fix), and
> Phase 16 (maskable icon variant) are committed, pushed, and deployed.

## 1. State

- **mbair**: DEPLOYED — Phase 16 live.
  - Frontend dist SCP'd to mbair; icons/icon-512-maskable.png verified 200 OK.
  - Health check: `{"ok":true,"version":"1778445029","release":"1.11.0"}`.
- **Tests**: 132 green (873f1e5).
- **Last commit**: `873f1e5` — feat(pwa): add maskable icon variant for Android adaptive icons.

## 2. What shipped last session (873f1e5)

### Phase 16 — Maskable PWA icon

- **Problem**: The web app manifest listed `icon-512.png` with `purpose: "any maskable"` — the combined value technically means the same image is used for both purposes. For Android adaptive icons, the OS applies a circle or squircle mask, and the rounded-corner transparent icon bleeds to empty at the edges.

- **Fix**:
  - Added `generate_maskable_icon()` to `scripts/gen_pwa_icons.py`:
    - Full-bleed solid `#bd93f9` background (no rounded corners, no transparent edge).
    - Glyph scaled to 55 % of canvas height (vs 68.75 % for regular icons), keeping it within Android's safe-zone circle (radius = 40 % of icon side).
  - Refactored `_draw_glyph()` helper shared by both generators.
  - Generates `web/frontend/public/icons/icon-512-maskable.png` (512×512, 6 KB).
  - Updated `vite.config.ts` manifest to use two separate entries:
    - `icon-512.png` → `purpose: "any"` (for browsers / iOS)
    - `icon-512-maskable.png` → `purpose: "maskable"` (for Android adaptive icons)
  - Manifest now has 4 icon entries. Verified on mbair:
    - `/icons/icon-512-maskable.png` → 200 `image/png`
    - `manifest.webmanifest` → correct separate `any` / `maskable` entries

- Visual QA (adaptive icon rendering on Android home screen) requires a physical device — note for Allen.

## 3. Task list — Phase 16

- [x] Add `generate_maskable_icon()` to gen_pwa_icons.py with full-bleed background
- [x] Regenerate all icons (192, 512, 512-maskable)
- [x] Split manifest icons: `any` vs `maskable` in vite.config.ts
- [x] npm run build (clean, 132 tests green)
- [x] Deploy dist to mbair, health check passes
- [x] Verify /icons/icon-512-maskable.png returns 200, manifest has separate entries

## 4. Other follow-ups (not yet done)

- Visual QA of PWA icon rendering on iOS/macOS home screen and Android adaptive
  icon (requires physical device — note for Allen)
- Audit whether `navigateFallbackAllowlist: [/^\//]` in workbox config is too broad
  (it catches API routes too; consider limiting to navigation-only patterns)

## 6. Next prompt

```
Read docs/HANDOFF.md in full.

STATE: Phase 16 (maskable PWA icon) is committed, pushed, and deployed.
  132 tests green. Health check passes.
  /icons/icon-512-maskable.png → 200 OK; manifest has separate any/maskable entries.

STEP 1: Pick a follow-up from §4 or any quality improvement worth shipping.
  Option A (workbox nav-fallback scope):
    In vite.config.ts the workbox config uses:
      navigateFallback: '/index.html'
      navigateFallbackAllowlist: [/^\//]
    The allowlist /^\// matches every URL including /api/* and /healthz.
    This means API fetches that fail offline get silently served index.html
    instead of a proper network error, which can confuse callers.
    Fix: tighten the allowlist to only match navigation requests that
    are NOT under /api/, /events, /healthz, /static, /icons, /send, /login, /logout.
    Suggested pattern: /^\/(?!api\/|events|healthz|static|icons|send|login|logout)/
  Option B: any other code quality improvement you can identify.

STEP 2: Build + test (npm run build && npm test -- --run).
  If green, deploy:
    SITE="/Users/allen/.local/pipx/venvs/chatwire/lib/python3.14/site-packages/web"
    ssh mbair "rm -rf $SITE/frontend/dist"
    scp -r web/frontend/dist mbair:"$SITE/frontend/dist"
    ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web"
    ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"

STEP 3: Update HANDOFF.md and push.
```
