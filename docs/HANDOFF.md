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

## 1. State

- **PyPI**: chatwire 1.7.0 — live on PyPI (published via public `chatwire` repo)
- **mbair**: running 1.7.0, healthz green (`{"ok":true,"version":"1778364706","release":"1.7.0"}`)
- **GHCR**: `ghcr.io/allenbina/chatwire:1.7.0` — docker.yml CI passed (run 25612813649)
- **Tests**: 17 Vitest unit tests passing (web). Mobile: 4 Jest test files
  written (ServerConfigScreen, ConversationListScreen, ComposeBox,
  useServerEvents). Mobile tests require `npm install` inside packages/mobile/
  before running — node_modules not committed.
- **React build**: clean. dist/sw.js produced by VitePWA. Code-split chunks:
  SettingsPage (27 KB), PopoutPage (1.4 KB), StatsWidget (1.9 KB) — main
  bundle 315 KB gzip ~100 KB.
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
- **CHANGELOG.md**: [1.7.0] - 2026-05-09 committed. New [Unreleased] stub above it.
- **Default UI**: `/` always redirects to `/app/` (302). Legacy Jinja2/htmx UI
  removed (commit 1c99484). Only login form + setup wizard templates remain.
- **Secrets documented**: `docs/secrets-setup.md` updated (commit adb2894).
  HOMEBREW_TAP_TOKEN and EXPO_TOKEN not yet added — see docs for exact steps.
  Formula/chatwire.rb in allenbina/homebrew-tap is already at v1.7.0.

## 2. What shipped

### Chunk 19: Remove legacy Jinja2/htmx UI (commit 1c99484)

- **`web/main.py`** — 617 lines removed, React SPA is now the only UI:
  - `GET /`: always redirects → `/app/` (removed `?legacy=1` branch)
  - **Deleted htmx-serving routes**: `/conversations`, `/conversation`,
    `/popout`, `/history`, `/contact`, `/settings`, `/plugins/browse`,
    `/plugins/stats/report`, `/whitelist_fragment`, `/api/favorites/{add,remove}`,
    `POST /api/settings/{theme,time_format,history_limit,thumbnail_max_size}`,
    `POST /api/plugins/{name}/{toggle,settings}`
  - **Converted to JSON** (React calls these; now return `{"ok": true}`):
    `POST /whitelist/add`, `POST /whitelist/remove`, `POST /refresh_contacts`
  - `POST /whitelist/remove`: refactored to accept `input` field (matching
    what the React SettingsPage actually sends) and use `_resolve_whitelist_input`
    like `/whitelist/add` — this also fixed a latent bug where React was sending
    `input` but the backend expected `handle`/`guid`
  - **Added** `contact_names_for_autocomplete = _contact_names` public alias —
    fixes a pre-existing `ImportError` in `web/api_ui.py` when React fetches
    `GET /api/ui/settings/whitelist`
  - **Deleted orphaned helpers**: `_whitelist_rows`, `_schema_fields`,
    `_paging_meta`, `_render_favorites_response`
  - Remaining template usage: `GET /login` (login form), `POST /login`,
    `POST /api/auth/password` (password card fragment), setup wizard routes.
    `Jinja2Templates` import stays until these are converted.
- **`web/frontend/src/plugins/StatsWidget.tsx`** — removed `href="/plugins/stats/report"`
  anchor link (route deleted). Widget still shows compact stats via `/api/ui/stats`.
- **Vitest**: 17/17 passing. React build clean (8.83s, same chunk sizes).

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

No immediate required work. Possible next sessions:

### ~~Option A: Node.js 20 deprecation in docker.yml~~ — DONE (Chunk 16)
### ~~Option B: HOMEBREW_TAP_TOKEN documentation~~ — DONE (Chunk 17)
### ~~Option D: Remove legacy UI~~ — DONE (Chunk 19)

### Option C: Phase 7-2 macOS DMG
Requires Apple Developer account + 5 GitHub secrets. Low priority until available.

### Option E: React Settings — password change UI
The legacy `POST /api/auth/password` route still returns an HTML fragment
(`_password_card.html`). The React SettingsPage has no password change section.
If Allen wants to set/change the web password from the React UI, a new
`POST /api/ui/settings/password` JSON endpoint is needed and the React
SettingsPage needs a new PasswordSection component.

### Option F: Template cleanup
The only remaining Jinja2 templates used at runtime are:
- `web/templates/_login.html` — login form
- `web/templates/_password_card.html` — htmx OOB swap for password change
- Setup wizard templates (registered in `web/setup_wizard.py`)
These could be replaced with a React login page + JSON API if desired.
Low priority — auth flow works fine as-is.

### Option G: Next version bump + ship cycle
When feature work is ready: bump `_version.py`, update CHANGELOG.md,
tag vX.Y.Z, push tag (triggers GHCR docker.yml). Manually trigger
publish.yml on public `chatwire` repo for PyPI. Deploy to mbair.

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

## 5. Follow-ups (Phase 8+)

- **Add `HOMEBREW_TAP_TOKEN` secret** to both `chatwire` and `chatwire-dev`
  repos. See `docs/secrets-setup.md` §1 for exact steps. Classic PAT, `repo`
  scope on `allenbina/homebrew-tap`. Without it the `homebrew-bump` job will
  fail (others will still succeed).
- **EAS mobile builds**: two manual steps before APKs appear on PRs:
  1. Run `eas init` inside packages/mobile/ → commit real UUID to app.json
  2. Add `EXPO_TOKEN` to chatwire-dev repo (see docs/secrets-setup.md §3)
- **First real PyPI publish** requires tagging v1.7.0 on the public `chatwire`
  repo (not chatwire-dev). The chatwire-dev publish.yml is now workflow_dispatch
  only — it will never auto-publish.
- ~~**Node.js 20 action deprecation**~~: **RESOLVED** (Chunk 16).
- **Phase 7-2 revisit**: macOS DMG — requires Apple Developer account + 5 secrets.
  When available: `pip install briefcase`, add `[tool.briefcase]` to pyproject.toml
  (app_id=dev.chatwire.app), convert icon-512.png to .icns, add macos-dmg job
  to publish.yml after github-release.
- ~~**Remove `?legacy=1` Jinja2/htmx UI**~~: **DONE** (Chunk 19).
- Ongoing: run Lighthouse on mbair's live instance (skip here — headless)
- Note: E2E tests (`npm run e2e`) run in headless Chromium (Playwright route
  intercepts, no live FastAPI). Run from `web/frontend/`. Expect ~30s.
- Note: Mobile tests require `npm install` inside packages/mobile/ first.

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Chunk 19 complete. Legacy Jinja2/htmx UI removed (commit 1c99484).
617 lines of template-serving routes deleted from web/main.py. The React
SPA at /app/ is now the only UI. GET / always redirects to /app/.

What remains of Jinja2 templates:
- web/templates/_login.html (GET /login — needed for auth)
- web/templates/_password_card.html (POST /api/auth/password — htmx OOB swap)
- Setup wizard templates (web/setup_wizard.py)

Bug fixed: POST /whitelist/remove now accepts 'input' field matching what
the React SettingsPage sends (previously accepted 'handle'/'guid' — mismatch
meant React whitelist remove was silently a no-op).

Bug fixed: added contact_names_for_autocomplete = _contact_names alias in
web/main.py — fixes ImportError that made GET /api/ui/settings/whitelist
fail in the React SettingsPage.

Vitest: 17/17 passing. React build clean (dist/sw.js produced by VitePWA).
mbair is still running 1.7.0; no version bump this session.

PRIORITY for this session: Pick ONE task from §3:

Option E — React Settings password change UI:
  POST /api/auth/password still returns HTML. The React SettingsPage
  has no password section. To add it:
  1. Add POST /api/ui/auth/password JSON endpoint in web/api_ui.py
     (same logic as api_auth_password but returns JSON).
  2. Add PasswordSection component to web/frontend/src/pages/SettingsPage.tsx.
  3. Run Vitest + npm run build.
  4. Commit + push.

Option F — Template cleanup (login → React):
  Replace the Jinja2 login page with a React page at /login.
  The React SPA already handles auth via cookie (same-origin).
  - Add a /login React route in App.tsx that shows username/password form.
  - Remove GET /login and POST /login Jinja2 routes from main.py.
  - Add POST /api/auth/login JSON endpoint.
  - This is medium complexity; skip if low ROI.

Option G — Next version bump + ship:
  Bump _version.py, update CHANGELOG.md [Unreleased] → [1.8.0],
  tag v1.8.0, push tag (docker.yml triggers automatically). Then
  manually trigger publish.yml on public chatwire repo for PyPI.
  Deploy to mbair via pip install + launchctl restart. Health check.
```
