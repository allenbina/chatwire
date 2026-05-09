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

## 1. State

- **PyPI**: chatwire 1.7.0 — live on PyPI (published via public `chatwire` repo)
- **mbair**: running 1.7.0, healthz green (`{"ok":true,"version":"1778364706","release":"1.7.0"}`)
- **GHCR**: `ghcr.io/allenbina/chatwire:1.7.0` — docker.yml CI passed (run 25612813649)
- **Tests**: 17 Vitest unit tests passing (web). Mobile: 4 Jest test files
  written (ServerConfigScreen, ConversationListScreen, ComposeBox,
  useServerEvents). Mobile tests require `npm install` inside packages/mobile/
  before running — node_modules not committed.
- **React build**: clean. dist/sw.js produced by VitePWA. Code-split chunks:
  SettingsPage (27 KB), PopoutPage (1.4 KB), StatsWidget (2.1 KB) — main
  bundle 315 KB gzip ~100 KB.
- **Mobile app**: Phase 6 complete — all 5 chunks committed and pushed.
  Expo ~53 + React Native 0.79.
- **CI/CD pipeline**: 6 jobs total across 2 workflows:
  - `publish.yml` (5 jobs): build-frontend → build-python → publish-pypi →
    github-release → homebrew-bump (workflow_dispatch only in chatwire-dev;
    auto-triggers on `v*` tags in public `chatwire` repo)
  - `docker.yml` (1 job): builds multi-platform image, pushes to
    `ghcr.io/allenbina/chatwire` (triggers on `v*` tags in chatwire-dev)
- **CHANGELOG.md**: [1.7.0] - 2026-05-09 committed. New [Unreleased] stub above it.
- **Default UI**: `/` redirects to `/app/` (RedirectResponse 302).
  Legacy Jinja2/htmx UI preserved at `/?legacy=1`.

## 2. What shipped

### Phase 6 (Chunks 7-11)

All 5 chunks committed and pushed to origin main.

See previous HANDOFF for full details. Summary:
- Chunk 7 (Phase 6-1): Shared `@chatwire/shared` TypeScript package + Expo scaffold
- Chunk 8 (Phase 6-2): Core mobile UI screens + tests
- Chunk 9 (Phase 6-3): Real-time SSE, push notifications, background fetch
- Chunk 10 (Phase 6-4): ImageViewer, VideoPlayer, haptics, Dracula tokens
- Chunk 11 (Phase 6-5): EAS build config, distribution docs, GH Actions stub

### Phase 7-1 (Chunk 12): Enhanced publish workflow (commit d3964dc)

- **`.github/workflows/publish.yml`** rewritten as a 5-job pipeline:
  1. `build-frontend` — `npm ci && npm run build` in `web/frontend/`;
     uploads `web/frontend/dist/` as artifact `frontend-dist`
  2. `build-python` — downloads `frontend-dist`, runs `python -m build`,
     then `twine check --strict dist/*`; uploads `dist/` artifact
  3. `publish-pypi` — `pypa/gh-action-pypi-publish@release/v1` with OIDC
     trusted publisher; `environment: pypi` gate; `id-token: write` only
  4. `github-release` — `softprops/action-gh-release@v2`; attaches
     `dist/*.whl` and `dist/*.tar.gz`; body extracted from CHANGELOG.md
     (version section → [Unreleased] fallback → placeholder)
  5. `homebrew-bump` — `dawidd6/action-homebrew-bump-formula@v3`;
     pushes updated `Formula/chatwire.rb` to `allenbina/homebrew-tap`;
     requires `HOMEBREW_TAP_TOKEN` secret
- **`CHANGELOG.md`** created at repo root (Keep a Changelog format) with
  [Unreleased] section covering Phases 5-6 changes; stub entries for
  1.6.0 and 1.5.0

### Phase 7-2 (Chunk 13): macOS DMG — SKIPPED

- Apple Developer account ($99/year) not available at time of session.
- No `resources/icon.icns` exists — only `web/static/icons/icon-512.png`
  and `web/frontend/public/icons/icon-512.png`. Would need `iconutil`
  conversion on macOS before `briefcase` can build the DMG.
- No `[tool.briefcase]` was added to pyproject.toml.
- Revisit when Allen has an Apple Developer account and can provide:
  `APPLE_DEVELOPER_CERT_P12`, `APPLE_DEVELOPER_CERT_PASSWORD`,
  `APPLE_NOTARIZE_APPLE_ID`, `APPLE_NOTARIZE_TEAM_ID`,
  `APPLE_NOTARIZE_PASSWORD` (5 GitHub secrets).

### Phase 8-1 (Chunk 14): Docker image

- **`Dockerfile`** — multi-stage build:
  - Stage 1 (`frontend-builder`): `node:22-slim`, runs `npm ci && npm run build`
    in `web/frontend/`, produces `dist/`
  - Stage 2 (`runtime`): `python:3.13-slim`, installs Python deps (excl. rumps
    which is macOS-only), copies source + embeds built frontend dist, exposes 8723
  - Entry point: `python web/main.py` (self-adjusts sys.path via existing code)
  - State/config at `/root/.chatwire` — mount a host directory to persist across restarts
- **`.dockerignore`** — excludes node_modules, git history, test artifacts, dist/ (rebuilt in Docker)
- **`.github/workflows/docker.yml`** — triggers on `v*` tags:
  - QEMU + buildx for multi-platform (linux/amd64 + linux/arm64)
  - Login to `ghcr.io` via `GITHUB_TOKEN` (no extra secret needed)
  - `docker/metadata-action@v5` produces tags: `1.7.0`, `1.7`, `1`, `latest`
  - Layer cache via `type=gha` for fast incremental rebuilds
  - Image URL: `ghcr.io/allenbina/chatwire`
- **`CHANGELOG.md`** updated: Docker image entry added to [Unreleased]
- What works in Docker: web dashboard, REST API, SSE stream, /healthz
- What doesn't: iMessage read/send (no chat.db/AppleScript), menu-bar toolbar (rumps)

### Chunk 15: First live pipeline test — v1.7.0

- `_version.py` bumped to 1.7.0 (commit 919c2c3)
- `CHANGELOG.md` updated: [Unreleased] → [1.7.0] - 2026-05-09, new [Unreleased] added
- Tag v1.7.0 pushed to origin
- `publish.yml` auto-trigger disabled in chatwire-dev (switched to workflow_dispatch,
  commit 7f17607) — PyPI publishing happens from the public `chatwire` repo
- `docker.yml` ran and passed on v1.7.0 tag push (GH run 25612813649, 8m3s)
  GHCR image `ghcr.io/allenbina/chatwire:1.7.0` confirmed published
- chatwire 1.7.0 confirmed on PyPI (published via public repo)
- mbair deployed and health-checked: `{"ok":true,"version":"1778364706","release":"1.7.0"}`

## 3. Spec — next tasks

No immediate required work. Possible next sessions:

### Option A: Node.js 20 deprecation in docker.yml
docker.yml uses Docker actions (build-push-action@v6, login-action@v3, etc.) that
warn about Node.js 20 deprecation. Actions will be forced to Node.js 24 by June 2,
2026. Check if newer action versions (@v7 for build-push-action, etc.) support Node.js 24
and bump them to clear the warnings. Low urgency but good to do before June.

### Option B: Add HOMEBREW_TAP_TOKEN secret
Classic PAT, `repo` scope on allenbina/homebrew-tap. Once added, the homebrew-bump
job in publish.yml will auto-update the brew formula on each release. Required for
the full 5-job pipeline to complete end-to-end.

### Option C: Phase 7-2 macOS DMG
Requires Apple Developer account + 5 GitHub secrets. Low priority until available.

### Option D: Remove legacy UI
The `/?legacy=1` Jinja2/htmx UI can be removed if React UI is confirmed stable.

### Option E: mobile-preview.yml stub
Un-stub `.github/workflows/mobile-preview.yml` — add EXPO_TOKEN secret, wire up
EAS preview builds on PR.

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

## 5. Follow-ups (Phase 8+)

- **Add `HOMEBREW_TAP_TOKEN` secret** to the repo before the next release.
  Classic PAT, `repo` scope on `allenbina/homebrew-tap`. Without it the
  `homebrew-bump` job will fail (others will still succeed).
- **First real PyPI publish** requires tagging v1.7.0 on the public `chatwire`
  repo (not chatwire-dev). The chatwire-dev publish.yml is now workflow_dispatch
  only — it will never auto-publish.
- **Node.js 20 action deprecation**: docker.yml actions (docker/build-push-action@v6,
  login-action@v3, metadata-action@v5, setup-buildx-action@v3, setup-qemu-action@v3)
  warn about Node.js 20 deprecation. Must be updated before June 2, 2026 when
  Node.js 24 becomes mandatory.
- **Phase 7-2 revisit**: macOS DMG — requires Apple Developer account + 5 secrets.
  When available: `pip install briefcase`, add `[tool.briefcase]` to pyproject.toml
  (app_id=dev.chatwire.app), convert icon-512.png to .icns, add macos-dmg job
  to publish.yml after github-release.
- Ongoing: un-stub `.github/workflows/mobile-preview.yml` (add EXPO_TOKEN secret)
- Ongoing: remove `?legacy=1` Jinja2/htmx UI after Phase 7 release cycle
- Ongoing: run Lighthouse on mbair's live instance (skip here — headless)
- Note: E2E tests (`npm run e2e`) run in headless Chromium (Playwright route
  intercepts, no live FastAPI). Run from `web/frontend/`. Expect ~30s.
- Note: Mobile tests require `npm install` inside packages/mobile/ first.

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: All planned work through Chunk 15 is complete. chatwire 1.7.0 is live:
- PyPI: 1.7.0 published (via public chatwire repo)
- GHCR: ghcr.io/allenbina/chatwire:1.7.0 (docker.yml passed)
- mbair: running 1.7.0, healthz green

PRIORITY for this session: Fix the Node.js 20 deprecation warnings in docker.yml.
The docker actions (build-push-action@v6, login-action@v3, metadata-action@v5,
setup-buildx-action@v3, setup-qemu-action@v3) all warn about Node.js 20 being
deprecated. Node.js 24 becomes mandatory on June 2, 2026.

Steps:
1. Check latest versions of each action on GitHub (use gh api or web search):
   - docker/build-push-action (currently @v6)
   - docker/login-action (currently @v3)
   - docker/metadata-action (currently @v5)
   - docker/setup-buildx-action (currently @v3)
   - docker/setup-qemu-action (currently @v3)
2. Update .github/workflows/docker.yml to use the latest versions that support Node.js 24.
3. Commit with message "ci(docker): bump Docker actions for Node.js 24 compatibility"
4. Push to origin main.
5. Check if a new tag push is needed to test, or if the CI warning resolves on next run.
6. Update HANDOFF.md §1 and §6 for the next session.

If the action versions are already at the latest, document that and pick a different
task from §3 (e.g., add HOMEBREW_TAP_TOKEN documentation, or remove legacy UI).
```
