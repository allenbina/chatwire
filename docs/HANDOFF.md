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
- **Default UI**: `/` redirects to `/app/` (RedirectResponse 302).
  Legacy Jinja2/htmx UI preserved at `/?legacy=1`.
- **Secrets documented**: `docs/secrets-setup.md` updated (commit adb2894).
  HOMEBREW_TAP_TOKEN and EXPO_TOKEN not yet added — see docs for exact steps.
  Formula/chatwire.rb in allenbina/homebrew-tap is already at v1.7.0.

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

### Chunk 18: Un-stub mobile-preview.yml + EXPO_TOKEN docs (commit adb2894)

- **`.github/workflows/mobile-preview.yml`** rewritten — EAS steps uncommented:
  - Added `pull_request` trigger (branches: [main], paths: packages/mobile/**,
    packages/shared/**) so the job fires on PRs in addition to push to main
  - Job-level `env: EXPO_TOKEN: ${{ secrets.EXPO_TOKEN }}` — reads the secret
    into an env var so it can be used in `if:` conditions
  - EAS Setup, EAS Build, and Upload steps all guarded by `if: env.EXPO_TOKEN != ''`
    — workflow stays green without the token (npm ci + print still run)
  - APK upload changed from `softprops/action-gh-release@v2` (tag-only) to
    `actions/upload-artifact@v4` (every run, named `chatwire-preview-<sha>`,
    30-day retention) — more appropriate for QA previews
  - Added "EAS not configured" step (`if: env.EXPO_TOKEN == ''`) that emits
    a `::notice::` annotation so the skip is visible in the Actions UI
  - `actions/checkout@v4` → `@v6` (matches docker.yml / publish.yml)
  - Commented iOS build-ios job updated with same env guard pattern + @v6
- **`docs/secrets-setup.md`** updated:
  - New §3 `EXPO_TOKEN`: prerequisites (eas init to get real UUID project ID),
    step-by-step token creation, what each step does, iOS note
  - Old §3 Docker renumbered to §4
  - Summary table: EXPO_TOKEN row added as NOT YET ADDED
- **Note**: app.json still has `projectId: "chatwire-mobile"` (placeholder).
  Allen must run `eas init` inside packages/mobile/ to register the project
  on expo.dev and get a real UUID before EAS builds will succeed. The updated
  app.json UUID should be committed (it is not secret).

### Chunk 17: HOMEBREW_TAP_TOKEN documentation (commit 2da3a5a)

- **`docs/secrets-setup.md`** created — step-by-step instructions for all
  required GitHub secrets:
  - `HOMEBREW_TAP_TOKEN`: Classic PAT (repo scope on allenbina/homebrew-tap).
    Explains exactly how to create the token, where to add it, and what the
    `dawidd6/action-homebrew-bump-formula@v3` action does with it (updates
    the GitHub archive URL + sha256 in Formula/chatwire.rb and pushes directly).
  - `PYPI_API_TOKEN`: PyPI project-scoped token. Includes the OIDC alternative
    (no-secret path) with setup instructions.
  - Notes that `GITHUB_TOKEN` covers Docker/GHCR with no extra secret.
- **Homebrew tap verified**: `allenbina/homebrew-tap` Formula/chatwire.rb is
  already at v1.7.0 (tap commit 3e9c8dd — was bumped manually last session).
  The `homebrew-bump` CI job will keep it in sync automatically once the token
  is added.
- **Summary table** in secrets-setup.md makes the "NOT YET ADDED" status of
  `HOMEBREW_TAP_TOKEN` immediately visible.

### Chunk 16: Node.js 24 action bumps (commit fcf875f)

- **`.github/workflows/docker.yml`** — all Docker actions bumped to Node.js 24.
- **`.github/workflows/publish.yml`** — `actions/checkout@v5` → `v6` (3 occurrences)
- Node.js 20 deprecation warnings cleared. Mandatory cutover deadline: 2026-06-02.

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

### ~~Option A: Node.js 20 deprecation in docker.yml~~ — DONE (Chunk 16)
All Docker and checkout actions bumped to Node.js 24-compatible versions (commit fcf875f).

### ~~Option B: HOMEBREW_TAP_TOKEN documentation~~ — DONE (Chunk 17)
`docs/secrets-setup.md` created (commit 2da3a5a). Step-by-step instructions for
HOMEBREW_TAP_TOKEN (Classic PAT, `repo` scope on allenbina/homebrew-tap) and
PYPI_API_TOKEN. Formula/chatwire.rb confirmed at v1.7.0 in the tap.
**Still required**: Allen must add `HOMEBREW_TAP_TOKEN` to both the `chatwire`
and `chatwire-dev` repos before the next release triggers the homebrew-bump job.

### Option C: Phase 7-2 macOS DMG
Requires Apple Developer account + 5 GitHub secrets. Low priority until available.

### Option D: Remove legacy UI
The `/?legacy=1` Jinja2/htmx UI can be removed if React UI is confirmed stable.
Steps:
1. Read web/main.py thoroughly — ~600 lines of Jinja2 TemplateResponse handlers.
   CAUTION: POST /api/settings/* routes return HTML fragments for htmx OOB
   swaps — verify React frontend uses /api/ui/* JSON endpoints instead.
2. Remove Jinja2 template routes (keep FastAPI app, healthz, REST API).
3. Remove `/?legacy=1` redirect branch; simplify GET / to always redirect.
4. Remove `from fastapi.templating import Jinja2Templates` if no templates remain.
5. Run Vitest: npm test --run in web/frontend/.
6. Commit + push.

### ~~Option E: mobile-preview.yml stub~~ — DONE (Chunk 18)
`mobile-preview.yml` un-stubbed (commit adb2894). EAS steps live but guarded
by `if: env.EXPO_TOKEN != ''` — stays green without the secret.
EXPO_TOKEN documented in docs/secrets-setup.md §3.
**Still required** (manual, by Allen):
1. `eas init` inside packages/mobile/ → commit real UUID to app.json
2. Add `EXPO_TOKEN` secret to chatwire-dev repo (see docs/secrets-setup.md §3)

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
- Ongoing: remove `?legacy=1` Jinja2/htmx UI after React UI confirmed stable (Option D)
- Ongoing: run Lighthouse on mbair's live instance (skip here — headless)
- Note: E2E tests (`npm run e2e`) run in headless Chromium (Playwright route
  intercepts, no live FastAPI). Run from `web/frontend/`. Expect ~30s.
- Note: Mobile tests require `npm install` inside packages/mobile/ first.

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Chunk 18 complete. mobile-preview.yml un-stubbed (commit adb2894).
EAS Build steps are live but guarded by `if: env.EXPO_TOKEN != ''` — the
workflow stays green without the secret. docs/secrets-setup.md §3 documents
the full EXPO_TOKEN + eas init setup process.

Two manual steps remain before real APK previews appear on PRs:
  1. Allen runs `eas init` inside packages/mobile/ and commits the real UUID
     to app.json (currently has placeholder "chatwire-mobile").
  2. Allen adds EXPO_TOKEN secret to chatwire-dev repo.
These cannot be done headlessly.

PRIORITY for this session: Pick ONE task from §3:

Option D — Remove legacy UI:
  The /?legacy=1 Jinja2/htmx UI in web/ can be removed if the React UI is
  confirmed stable. Steps:
  1. Read web/main.py thoroughly (~600 lines of Jinja2 TemplateResponse handlers).
     CAUTION: POST /api/settings/* routes return HTML fragments for htmx OOB
     swaps — verify the React frontend uses /api/ui/* JSON endpoints instead
     before deleting these.
  2. Remove Jinja2 template routes (keep FastAPI app, healthz, REST API).
  3. Remove the /?legacy=1 redirect branch; simplify GET / to always redirect.
  4. Remove `from fastapi.templating import Jinja2Templates` and templates=
     instantiation if no templates remain.
  5. Run Vitest: npm test --run in web/frontend/.
  6. Commit + push.

Option C — Phase 7-2 macOS DMG:
  Requires Apple Developer account + 5 GitHub secrets. Low priority until available.

Option D is the highest-value remaining task. Pick it if confident.
```
