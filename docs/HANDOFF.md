# Handoff — React Migration Phase 8: Distribution + First Live Pipeline Test

> Phases 1-7-1 complete. Full PWA overhaul, Playwright E2E tests, axe a11y
> scans, virtualised message list, code splitting, / → /app/ redirect,
> React Native + Expo mobile app (iOS + Android), shared TypeScript client
> library. npm build clean, all 17 Vitest tests passing.
>
> Phase 7-1 complete: enhanced five-job publish pipeline live in
> `.github/workflows/publish.yml`. CHANGELOG.md created.
>
> Phase 7-2 (macOS DMG / briefcase): SKIPPED — Apple Developer account
> ($99/yr) not available. No .icns icon exists (resources/ dir absent);
> icon-512.png is at web/static/icons/icon-512.png. Revisit if/when Allen
> acquires a Developer account.
>
> Phase 8-1 complete: Docker image. Dockerfile + .github/workflows/docker.yml
> committed. GHCR image publishes on every v* tag push.
>
> Chunk 15 complete: First live pipeline test — v1.7.0 shipped end-to-end.
>
> Chunk 19 complete: Legacy Jinja2/htmx UI removed (Option D).
>
> Chunk 20 complete: React password change UI + JSON endpoint (Option E).
>                    v1.8.0 tagged and pushed; docker.yml triggered on GHCR.
>                    PyPI publish pending — Allen must tag v1.8.0 on the
>                    public `chatwire` repo to trigger PyPI via publish.yml.
>
> Chunk 21 complete: React login page + POST /api/ui/auth/login (Option F).
>                    v1.9.0 tagged and pushed to chatwire-dev.

## 1. State

- **PyPI**: chatwire 1.7.0 — live. **1.8.0 and 1.9.0 NOT yet published**
  (Allen must tag on the public `chatwire` repo; see §3 IMMEDIATE).
- **mbair**: running 1.7.0 (healthz green). Deploy 1.9.0 after PyPI publishes.
- **GHCR**: `ghcr.io/allenbina/chatwire:1.9.0` — docker.yml triggered by v1.9.0
  tag push (allow ~3 min for build to complete).
- **Tests**: 17 Vitest unit tests passing (web). Build clean.
  Main bundle 317 KB (gzip ~101 KB). LoginPage absorbed into main bundle
  (small — no lazy split needed for a single-form page).
- **Mobile app**: Phase 6 complete — all 5 chunks committed and pushed.
  Expo ~53 + React Native 0.79.
- **CI/CD pipeline**: 7 jobs total across 3 workflows (unchanged).
- **CHANGELOG.md**: [1.9.0] - 2026-05-09 committed.
- **Default UI**: `/` always redirects to `/app/` (302). Only React SPA;
  login at `/app/login`.
- **Login flow**: Jinja2 login handlers removed. Auth middleware redirects
  unauthenticated requests to `/app/login`. React LoginPage POSTs JSON to
  `/api/ui/auth/login`. On success, cookie set + `window.location.href` redirect.
- **Secrets documented**: `docs/secrets-setup.md` updated (commit adb2894).
  HOMEBREW_TAP_TOKEN and EXPO_TOKEN not yet added — see docs for exact steps.
  Formula/chatwire.rb in allenbina/homebrew-tap is still at v1.7.0.

## 2. What shipped

### Chunk 21: React login page + JSON auth endpoint (Option F) (commits edcca9a, 05f8519)

- **`web/auth.py`**:
  - `_PUBLIC_PATHS` now includes `/app/login` (SPA login route) and
    `/api/ui/auth/login` (JSON endpoint).
  - `_PUBLIC_PREFIXES` now includes `/app/assets/` so the SPA JavaScript
    and CSS load correctly for unauthenticated users (the login page would
    be a blank screen without this).
  - Removed `/login` from `_PUBLIC_PATHS` (old Jinja2 route no longer exists).
- **`web/main.py`**:
  - Auth-gate middleware redirects to `/app/login` (was `/login`); removed
    htmx `HX-Redirect` logic.
  - `GET /logout` redirects to `/app/login` (was `/login`).
  - Removed `GET /login` Jinja2 handler, `POST /login` Jinja2 handler,
    and `_safe_next()` helper.
- **`web/api_ui.py`**:
  - New `POST /api/ui/auth/login` JSON endpoint: verifies password against
    the existing `LoginRateLimiter` (shared with settings/password), sets
    a session cookie on success, returns `{"ok": true, "next": "<safe url>"}`.
    Returns 403 (wrong password) or 429 (rate-locked). Auth-disabled → 200
    with no cookie.
- **`web/frontend/src/pages/LoginPage.tsx`**: New React page at `/app/login`
  (React Router route `"/login"`, `basename="/app"`). Reads `?next=` from
  URL search params, POSTs JSON, follows redirect on success. Styled with
  `--color-*` CSS variables to match the app theme.
- **`web/frontend/src/App.tsx`**: Added `<Route path="/login" element={<LoginPage />} />`.
- **Vitest**: 17/17 passing. Build clean.
- **v1.9.0**: `_version.py` bumped, CHANGELOG.md updated, tagged and pushed.
  GHCR docker.yml triggered automatically.

### Chunk 20: React password change UI + JSON endpoint (Option E) (commits e87b21f, 968a6d2)

- `web/api_ui.py` — two new endpoints under `/api/ui/settings/password`.
- `web/frontend/src/pages/SettingsPage.tsx` — new `PasswordSection` component.
- v1.8.0 tagged (chatwire-dev only; PyPI pending Allen's tag on public repo).

### Chunk 19: Remove legacy Jinja2/htmx UI (commit 1c99484)

- `web/main.py` — 617 lines removed, React SPA is now the only UI.

### Phase 6 (Chunks 7-11) through Chunk 18

See previous HANDOFF content — all details preserved in git history.

### Phase 7-1 (Chunk 12): Enhanced publish workflow (commit d3964dc)

- `.github/workflows/publish.yml` rewritten as a 5-job pipeline.
- `CHANGELOG.md` created at repo root (Keep a Changelog format).

### Phase 8-1 (Chunk 14): Docker image

- `Dockerfile` — multi-stage build (node:22-slim → python:3.13-slim).
- `.github/workflows/docker.yml` — multi-platform GHCR publish on `v*` tags.

### Chunk 15: First live pipeline test — v1.7.0

- `_version.py` bumped to 1.7.0, tag v1.7.0 pushed, docker.yml green,
  chatwire 1.7.0 on PyPI, mbair deployed and health-checked.

### Chunk 16: Node.js 24 action bumps (commit fcf875f)

- All Docker + checkout actions bumped to Node.js 24-compatible versions.

### Chunk 17: HOMEBREW_TAP_TOKEN documentation (commit 2da3a5a)

- `docs/secrets-setup.md` created with step-by-step secrets instructions.

### Chunk 18: Un-stub mobile-preview.yml + EXPO_TOKEN docs (commit adb2894)

- `mobile-preview.yml` rewritten with live EAS steps guarded by
  `if: env.EXPO_TOKEN != ''` — stays green without the secret.

## 3. Spec — next tasks

### IMMEDIATE: Ship v1.9.0 (and v1.8.0) to PyPI + mbair

The v1.9.0 tag is on `chatwire-dev`. PyPI only has 1.7.0.

1. **Allen must tag v1.9.0 on the public `chatwire` repo** — triggers
   `publish.yml` automatically (build-frontend → build-python → publish-pypi
   → github-release → homebrew-bump).
   (Skip tagging v1.8.0 separately — publish v1.9.0 directly.)
2. Once 1.9.0 is live on PyPI (~2 min after workflow completes):
   ```
   ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install \
     --no-cache-dir --index-url https://pypi.org/simple/ chatwire==1.9.0"
   ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge && \
     /bin/launchctl kickstart -k gui/501/dev.chatwire.web && \
     /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake"
   ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
   ```
3. Update homebrew-tap formula chatwire.rb to version 1.9.0 (if homebrew-bump
   job didn't run automatically — it requires HOMEBREW_TAP_TOKEN secret).

### Option G-remainder: homebrew-tap formula bump
Update allenbina/homebrew-tap chatwire.rb to 1.9.0 if the homebrew-bump
CI job didn't run automatically. Clone homebrew-tap on plinux, edit formula,
commit, push.

### Option H: Logout button in React UI
Add a "Sign out" link/button to the app UI (e.g., in SettingsPage or the
sidebar header). Currently `/logout` exists as a GET endpoint — a simple
`<a href="/logout">` or `window.location.href = '/logout'` would work.
Low complexity.

### Option C: Phase 7-2 macOS DMG
Requires Apple Developer account + 5 GitHub secrets. Low priority until available.

## 4. Task list

- [x] Chunk 1: chatwire-sdk Python package
- [x] Chunk 2: Frontend plugin slot system
- [x] Chunk 3: Port Stats integration + end-to-end proof
- [x] Chunk 4 (Phase 5-1): PWA overhaul
- [x] Chunk 5 (Phase 5-2): E2E tests + accessibility
- [x] Chunk 6 (Phase 5-3): Performance + cleanup
- [x] Chunk 7 (Phase 6-1): Mobile scaffold + shared package
- [x] Chunk 8 (Phase 6-2): Core mobile UI
- [x] Chunk 9 (Phase 6-3): Real-time + notifications
- [x] Chunk 10 (Phase 6-4): Media + polish
- [x] Chunk 11 (Phase 6-5): Build + distribute
- [x] Chunk 12 (Phase 7-1): Enhanced publish workflow + CHANGELOG.md
- [~] Chunk 13 (Phase 7-2): macOS DMG — SKIPPED (needs Apple Developer account)
- [x] Chunk 14 (Phase 8-1): Docker image (Dockerfile + GHCR CI workflow)
- [x] Chunk 15: First live pipeline test — v1.7.0 shipped, GHCR green, mbair deployed
- [x] Chunk 16: Node.js 24 action bumps — docker.yml + publish.yml (commit fcf875f)
- [x] Chunk 17: HOMEBREW_TAP_TOKEN documentation — docs/secrets-setup.md (commit 2da3a5a)
- [x] Chunk 18: Un-stub mobile-preview.yml + EXPO_TOKEN docs (commit adb2894)
- [x] Chunk 19: Remove legacy Jinja2/htmx UI — Option D (commit 1c99484)
- [x] Chunk 20: React password change UI — Option E (commits e87b21f, 968a6d2)
- [x] Chunk 21: React login page + JSON auth endpoint — Option F (commits edcca9a, 05f8519)

## 5. Follow-ups (Phase 8+)

- **IMMEDIATE: Publish v1.9.0 to PyPI** — Allen must tag v1.9.0 on the public
  `chatwire` repo. See §3 "IMMEDIATE" for exact steps.
- **Add `HOMEBREW_TAP_TOKEN` secret** to both `chatwire` and `chatwire-dev`
  repos. See `docs/secrets-setup.md` §1 for exact steps. Classic PAT, `repo`
  scope on `allenbina/homebrew-tap`. Without it the `homebrew-bump` job will
  fail (others will still succeed).
- **EAS mobile builds**: two manual steps before APKs appear on PRs:
  1. Run `eas init` inside packages/mobile/ → commit real UUID to app.json
  2. Add `EXPO_TOKEN` to chatwire-dev repo (see docs/secrets-setup.md §3)
- ~~**Node.js 20 action deprecation**~~: **RESOLVED** (Chunk 16).
- **Phase 7-2 revisit**: macOS DMG — requires Apple Developer account + 5 secrets.
- ~~**Remove `?legacy=1` Jinja2/htmx UI**~~: **DONE** (Chunk 19).
- ~~**React Settings password change UI**~~: **DONE** (Chunk 20).
- ~~**React login page**~~: **DONE** (Chunk 21, Option F).
- **Option H**: Logout button in React UI — add `<a href="/logout">Sign out</a>`
  or equivalent to the settings page / sidebar header. Very low complexity.
- **`_login.html` template**: still on disk (unused). Safe to delete in a
  future cleanup commit.
- **`POST /api/auth/password` + `_password_card.html`**: dead code left from
  the htmx era (removed in Chunk 19). Safe to delete in a future cleanup.
- Ongoing: run Lighthouse on mbair's live instance (skip here — headless).
- Note: E2E tests (`npm run e2e`) run in headless Chromium (Playwright route
  intercepts, no live FastAPI). Run from `web/frontend/`. Expect ~30s.
- Note: Mobile tests require `npm install` inside packages/mobile/ first.

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Chunk 21 complete. React login page shipped (Option F).
v1.9.0 tagged on chatwire-dev; GHCR docker.yml triggered.
PyPI still has only 1.7.0 — Allen must tag v1.9.0 on the public
`chatwire` repo (skip 1.8.0 tagging; publish 1.9.0 directly).

STEP 1 — Check PyPI for v1.9.0:
  curl -sf https://pypi.org/pypi/chatwire/json | python3 -c \
    "import sys,json; d=json.load(sys.stdin); print('Latest:', d['info']['version'])"

If 1.9.0 is live, deploy to mbair and health-check:
  ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install \
    --no-cache-dir --index-url https://pypi.org/simple/ chatwire==1.9.0"
  ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge && \
    /bin/launchctl kickstart -k gui/501/dev.chatwire.web && \
    /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake"
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"

Then pick a follow-on task from §3:

Option G-remainder — homebrew-tap formula bump to 1.9.0 (if not auto-bumped):
  Clone allenbina/homebrew-tap on plinux, edit chatwire.rb, commit, push.

Option H — Logout button in React UI:
  Add "Sign out" link in SettingsPage (or sidebar). One anchor pointing
  to /logout. Very low complexity.

Dead code cleanup:
  Remove unused _login.html template, POST /api/auth/password endpoint,
  and _password_card.html template (htmx era leftovers from Chunk 19).
```
