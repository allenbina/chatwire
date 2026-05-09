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

## 1. State

- **PyPI**: chatwire 1.7.0 — live. **1.8.0 NOT YET published** (see §3 below).
- **mbair**: running 1.7.0 (healthz green). Deploy 1.8.0 after PyPI publishes.
- **GHCR**: `ghcr.io/allenbina/chatwire:1.8.0` — docker.yml triggered by tag
  push (allow ~3 min for the build to complete).
- **Tests**: 17 Vitest unit tests passing (web). Mobile: 4 Jest test files
  written (ServerConfigScreen, ConversationListScreen, ComposeBox,
  useServerEvents). Mobile tests require `npm install` inside packages/mobile/
  before running — node_modules not committed.
- **React build**: clean. SettingsPage chunk 31.26 KB (was 27 KB after
  PasswordSection added). dist/sw.js produced by VitePWA. Main bundle
  314 KB gzip ~100 KB.
- **Mobile app**: Phase 6 complete — all 5 chunks committed and pushed.
  Expo ~53 + React Native 0.79.
- **CI/CD pipeline**: 7 jobs total across 3 workflows:
  - `publish.yml` (5 jobs): build-frontend → build-python → publish-pypi →
    github-release → homebrew-bump (workflow_dispatch only in chatwire-dev;
    auto-triggers on `v*` tags in public `chatwire` repo)
  - `docker.yml` (1 job): builds multi-platform image, pushes to
    `ghcr.io/allenbina/chatwire` (triggers on `v*` tags in chatwire-dev)
  - `mobile-preview.yml` (1 job): EAS Android APK preview build; triggers
    on PRs and pushes to main that touch packages/mobile/** or packages/shared/**
- **Actions (Node.js 24-ready)**: all GH Actions in docker.yml and publish.yml
  bumped to Node.js 24-compatible versions (commit fcf875f). mobile-preview.yml
  also uses checkout@v6. Node.js 20 deprecation warnings cleared; mandatory
  cutover is 2026-06-02.
- **CHANGELOG.md**: [1.8.0] - 2026-05-09 committed.
- **Default UI**: `/` always redirects to `/app/` (302). Legacy Jinja2/htmx UI
  removed (commit 1c99484). Only login form + setup wizard templates remain.
- **Secrets documented**: `docs/secrets-setup.md` updated (commit adb2894).
  HOMEBREW_TAP_TOKEN and EXPO_TOKEN not yet added — see docs for exact steps.
  Formula/chatwire.rb in allenbina/homebrew-tap is still at v1.7.0.

## 2. What shipped

### Chunk 20: React password change UI + JSON endpoint (Option E) (commits e87b21f, 968a6d2)

- **`web/api_ui.py`** — two new endpoints under `/api/ui/settings/password`:
  - `GET` → `{"auth_enabled": bool}` — lets the React UI show the right fields
  - `POST` (JSON body: `{current_password, new_password, clear}`) — set/change/clear.
    Same rate-limit bucket and current-password verification as `/login` and
    `/api/auth/password`. On password change, the response issues a fresh
    session cookie so the caller stays logged in with the new secret.
    On clear, the cookie is deleted.
- **`web/frontend/src/pages/SettingsPage.tsx`** — new `PasswordSection` component:
  - When auth is disabled: shows new + confirm fields only.
  - When auth is enabled: shows current + new + confirm fields, plus a
    "Remove password" button (also requires current password).
  - Inline success/error flash message (3 s auto-dismiss).
  - Added `LockIcon` SVG; new "Password" accordion entry between API and About.
- **Vitest**: 17/17 passing. Build clean (31.26 KB SettingsPage chunk).
- **v1.8.0**: `_version.py` bumped, CHANGELOG.md updated, tagged and pushed.
  GHCR docker.yml triggered automatically by tag push.

### Chunk 19: Remove legacy Jinja2/htmx UI (commit 1c99484)

- **`web/main.py`** — 617 lines removed, React SPA is now the only UI.
- **`web/frontend/src/plugins/StatsWidget.tsx`** — removed orphaned anchor link.
- **Vitest**: 17/17 passing. React build clean.

### Phase 6 (Chunks 7-11) through Chunk 18

See previous HANDOFF content — all details preserved in git history.

### Phase 7-1 (Chunk 12): Enhanced publish workflow (commit d3964dc)

- **`.github/workflows/publish.yml`** rewritten as a 5-job pipeline.
- **`CHANGELOG.md`** created at repo root (Keep a Changelog format).

### Phase 8-1 (Chunk 14): Docker image

- **`Dockerfile`** — multi-stage build (node:22-slim → python:3.13-slim).
- **`.github/workflows/docker.yml`** — multi-platform GHCR publish on `v*` tags.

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

### IMMEDIATE: Ship v1.8.0 to PyPI + mbair (Option G — partial, manual step needed)

The v1.8.0 tag is on `chatwire-dev`. To ship to PyPI and mbair:

1. **Allen must tag v1.8.0 on the public `chatwire` repo** — this triggers
   `publish.yml` automatically (build-frontend → build-python → publish-pypi
   → github-release → homebrew-bump).
2. Once 1.8.0 is live on PyPI (~2 min after workflow completes), deploy to mbair:
   ```
   ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install \
     --no-cache-dir --index-url https://pypi.org/simple/ chatwire==1.8.0"
   ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge && \
     /bin/launchctl kickstart -k gui/501/dev.chatwire.web && \
     /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake"
   ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
   ```
3. Update homebrew-tap formula chatwire.rb to version 1.8.0 (if homebrew-bump
   job didn't run automatically — it requires HOMEBREW_TAP_TOKEN secret).

### Option F: Template cleanup (login → React)
Replace the Jinja2 login page with a React route at `/login`.
- Add `/login` React route in App.tsx (username/password form).
- Remove `GET /login` and `POST /login` Jinja2 routes from `main.py`.
- Add `POST /api/auth/login` JSON endpoint (returns JSON + sets cookie).
- Medium complexity; auth flow works fine as-is — low priority.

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

## 5. Follow-ups (Phase 8+)

- **IMMEDIATE: Publish v1.8.0 to PyPI** — Allen must tag v1.8.0 on the public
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
  When available: `pip install briefcase`, add `[tool.briefcase]` to pyproject.toml
  (app_id=dev.chatwire.app), convert icon-512.png to .icns, add macos-dmg job
  to publish.yml after github-release.
- ~~**Remove `?legacy=1` Jinja2/htmx UI**~~: **DONE** (Chunk 19).
- ~~**React Settings password change UI**~~: **DONE** (Chunk 20).
- Ongoing: run Lighthouse on mbair's live instance (skip here — headless)
- Note: E2E tests (`npm run e2e`) run in headless Chromium (Playwright route
  intercepts, no live FastAPI). Run from `web/frontend/`. Expect ~30s.
- Note: Mobile tests require `npm install` inside packages/mobile/ first.

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Chunk 20 complete. React password change UI shipped (Option E).
v1.8.0 tagged on chatwire-dev; GHCR docker.yml triggered.

IMMEDIATE ACTION NEEDED: v1.8.0 is NOT yet on PyPI. Allen must tag v1.8.0
on the public `chatwire` repo to trigger publish.yml → PyPI. Once that
completes (~2 min), deploy to mbair:

  ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install \
    --no-cache-dir --index-url https://pypi.org/simple/ chatwire==1.8.0"
  ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge && \
    /bin/launchctl kickstart -k gui/501/dev.chatwire.web && \
    /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake"
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"

If PyPI now has 1.8.0, complete the deploy + health check, then pick
a follow-on task from §3:

Option F — Template cleanup (login → React):
  Replace Jinja2 /login with a React route + POST /api/auth/login JSON
  endpoint. Medium complexity, low priority.

Option G-remainder — homebrew-tap formula bump:
  Update allenbina/homebrew-tap chatwire.rb to 1.8.0 if the homebrew-bump
  CI job didn't run automatically (requires HOMEBREW_TAP_TOKEN secret).
  Clone homebrew-tap on plinux, edit formula, commit, push.
```
