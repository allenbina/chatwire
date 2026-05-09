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

## 1. State

- **PyPI**: chatwire 1.6.0 (no version bump — Phases 5-8-1 are internal/CI
  only; next bump will be the first live test of the new pipeline).
- **mbair**: running 1.6.0, healthz green. No deploy needed until a new tag
  is pushed.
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
    github-release → homebrew-bump (triggers on `v*` tags)
  - `docker.yml` (1 job): builds multi-platform image, pushes to
    `ghcr.io/allenbina/chatwire` (triggers on same `v*` tags)
- **CHANGELOG.md**: [Unreleased] covers Phases 5-6 + Docker image.
- **Pending secrets** (needed before the first tag push):
  - `HOMEBREW_TAP_TOKEN` — classic PAT, `repo` scope on allenbina/homebrew-tap
  - GHCR push uses `GITHUB_TOKEN` automatically (no extra secret needed).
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

## 3. Spec — next task: First live pipeline test

This is the first end-to-end run of the new CI/CD pipeline.

Steps:
1. Update `CHANGELOG.md`: rename `[Unreleased]` → `[1.7.0] - 2026-MM-DD`.
   Add a new empty `[Unreleased]` section above it.
2. Bump `_version.py` to `1.7.0`.
3. Commit with message `release: v1.7.0`.
4. Tag: `git tag v1.7.0`
5. Push commit + tag: `git push origin main && git push origin v1.7.0`
6. Watch CI — all 6 jobs should go green:
   - publish.yml: build-frontend, build-python, publish-pypi, github-release, homebrew-bump
   - docker.yml: docker (GHCR push)
7. Verify:
   - PyPI: `pip install chatwire==1.7.0` works
   - GitHub Release: exists with .whl + .tar.gz attached, correct changelog body
   - Homebrew tap: `Formula/chatwire.rb` updated
   - GHCR: `docker pull ghcr.io/allenbina/chatwire:1.7.0` works
8. Deploy to mbair:
   ```
   ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install \
     --no-cache-dir --index-url https://pypi.org/simple/ chatwire==1.7.0"
   ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge && \
              /bin/launchctl kickstart -k gui/501/dev.chatwire.web && \
              /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake"
   ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
   ```

Prerequisites before starting this session:
- `HOMEBREW_TAP_TOKEN` must be added to the repo's GitHub Actions secrets.
  (Classic PAT, `repo` scope on allenbina/homebrew-tap. Without it the
  homebrew-bump job will fail — others will still succeed.)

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
- [ ] Chunk 15: First live pipeline test — v1.7.0 tag push + full CI verification

## 5. Follow-ups (Phase 8+)

- **Add `HOMEBREW_TAP_TOKEN` secret** to the repo before the first tag push.
  Classic PAT, `repo` scope on `allenbina/homebrew-tap`. Without it the
  `homebrew-bump` job will fail (others will still succeed).
- **Phase 7-2 revisit**: macOS DMG — requires Apple Developer account + 5 secrets.
  When available: `pip install briefcase`, add `[tool.briefcase]` to pyproject.toml
  (app_id=dev.chatwire.app), convert icon-512.png to .icns, add macos-dmg job
  to publish.yml after github-release.
- **First live test** (Chunk 15): bump `_version.py` → 1.7.0, update CHANGELOG.md
  ([Unreleased] → [1.7.0]), commit, tag v1.7.0, push. Verify all 6 CI jobs green.
- **Deploy to mbair** after v1.7.0 PyPI lands (~2 min after CI completes).
- Ongoing: un-stub `.github/workflows/mobile-preview.yml` (add EXPO_TOKEN secret)
- Ongoing: remove `?legacy=1` Jinja2/htmx UI after Phase 7 release cycle
- Ongoing: run Lighthouse on mbair's live instance (skip here — headless)
- Note: E2E tests (`npm run e2e`) run in headless Chromium (Playwright route
  intercepts, no live FastAPI). Run from `web/frontend/`. Expect ~30s.
- Note: Mobile tests require `npm install` inside packages/mobile/ first.

## 6. Next prompt

```
Read docs/HANDOFF.md — context for this session below.

CONTEXT: The previous session partially completed Chunk 15 (first live pipeline
test) and timed out. Here is what was already done:

- _version.py bumped to 1.7.0
- CHANGELOG.md updated: [Unreleased] → [1.7.0] - 2026-05-09, new [Unreleased] added
- Committed "release: v1.7.0" (commit 919c2c3) and pushed to origin/main
- Discovered: chatwire-dev is the PRIVATE dev repo. PyPI/Homebrew publishing only
  happens from the public `chatwire` repo (separate repo, same author).
- publish.yml auto-trigger DISABLED (switched to workflow_dispatch) — commit 7f17607
- Tag v1.7.0 created and pushed (visible at origin refs/tags/v1.7.0)

WHAT TIMED OUT BEFORE COMPLETING:
1. docker.yml may have auto-triggered on the v1.7.0 tag push — check its CI status
   via `gh run list --workflow=docker.yml --limit 5`
2. mbair deploy was not done
3. HANDOFF.md was not updated

THIS SESSION — do these steps:

1. Check docker.yml CI status:
   gh run list --workflow=docker.yml --limit 5
   If it ran and passed: note it. If it failed: investigate and fix.
   If it never triggered (possible if GHCR push is also gated): note it.

2. Deploy to mbair (once docker.yml status is known — proceed regardless):
   ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install \
     --no-cache-dir --index-url https://pypi.org/simple/ chatwire==1.7.0"
   ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge && \
              /bin/launchctl kickstart -k gui/501/dev.chatwire.web && \
              /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake"
   ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
   NOTE: mbair deploy requires chatwire==1.7.0 to be on PyPI. The public chatwire
   repo must tag v1.7.0 for that to happen. If not yet on PyPI, skip this step and
   note it in HANDOFF.md.

3. Update HANDOFF.md §1 State, §4 task list, and §6 for the next session.
   Mark Chunk 15 complete (or note what remains).
   Add a note in §5 Follow-ups: "First real PyPI publish requires tagging v1.7.0
   on the public `chatwire` repo (not chatwire-dev)."

Key facts:
- docker.yml STILL auto-triggers on v* tags in chatwire-dev (only publish.yml was disabled)
- GITHUB_TOKEN handles GHCR auth — no extra secret needed for docker.yml
```
