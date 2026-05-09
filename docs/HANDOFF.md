# Handoff — React Migration Phase 7: CI/CD Pipeline

> Phases 1-6 complete. Full PWA overhaul, Playwright E2E tests, axe a11y
> scans, virtualised message list, code splitting, / → /app/ redirect,
> React Native + Expo mobile app (iOS + Android), shared TypeScript client
> library. npm build clean, all 17 Vitest tests passing.
>
> Phase 7-1 complete: enhanced five-job publish pipeline live in
> `.github/workflows/publish.yml`. CHANGELOG.md created.

## 1. State

- **PyPI**: chatwire 1.6.0 (no version bump — Phases 5-7-1 are internal/CI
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
- **CI/CD pipeline**: Phase 7-1 complete. `.github/workflows/publish.yml`
  has 5 jobs (build-frontend → build-python → publish-pypi →
  github-release → homebrew-bump). CHANGELOG.md created with [Unreleased]
  covering Phases 5-6.
- **Pending secret**: `HOMEBREW_TAP_TOKEN` must be added to the repo's
  GitHub Actions secrets (classic PAT, `repo` scope on allenbina/homebrew-tap)
  before the homebrew-bump job can succeed. The other four jobs work without
  any new secrets (GITHUB_TOKEN covers them; OIDC handles PyPI).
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
- Chunk 11 (Phase 6-5): EAS build config, distribution docs, mobile-preview.yml stub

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
- **`pyproject.toml`**: no change needed — `web/frontend/dist/**/*` already
  included via `[tool.setuptools.package-data]`

## 3. Spec — Phase 7-2: macOS DMG + code signing

Requires Apple Developer account ($99/year). Steps:

1. **`briefcase`** added to dev deps or installed in CI step.
2. **`pyproject.toml`** `[tool.briefcase]` section:
   - `app_id = "dev.chatwire.app"`, `bundle_name = "chatwire"`
   - macOS target: `python-build-standalone` bundled runtime
   - Icons: `resources/icon.icns` (convert from icon-512.png with
     `iconutil` or `sips`)
3. **GH Actions job** (macOS runner added to `publish.yml`):
   - `briefcase build macOS`
   - Code sign with Apple Developer cert (P12 in GitHub secret)
   - `xcrun notarytool submit` for notarization
   - Upload `.dmg` to the GitHub Release (softprops/action-gh-release)
4. **Required secrets**:
   - `APPLE_DEVELOPER_CERT_P12` (base64-encoded P12)
   - `APPLE_DEVELOPER_CERT_PASSWORD`
   - `APPLE_NOTARIZE_APPLE_ID`
   - `APPLE_NOTARIZE_TEAM_ID`
   - `APPLE_NOTARIZE_PASSWORD` (app-specific password)
5. **Note in docs**: Apple Developer account required ($99/year). DMG
   build is optional — PyPI/Homebrew remain the primary install paths.

If the Apple Developer account is not available, skip Phase 7-2 and
move directly to Phase 8 (Tauri desktop, Docker, npm wrapper).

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
- [ ] Chunk 13 (Phase 7-2): macOS DMG + code signing (needs Apple Developer acct)

## 5. Follow-ups (Phase 7+)

- **Add `HOMEBREW_TAP_TOKEN` secret** to the repo before the first tag push.
  Classic PAT, `repo` scope on `allenbina/homebrew-tap`. Without it the
  `homebrew-bump` job will fail (others will still succeed).
- Phase 7-2: macOS DMG — requires Apple Developer account + 5 secrets (see §3)
- Phase 8: Extras — Tauri desktop, Docker, npm wrapper
- **First live test of pipeline**: bump `_version.py` to 1.7.0, update
  CHANGELOG.md ([Unreleased] → [1.7.0]), commit, tag v1.7.0, push tag.
  Verify all 5 CI jobs green and PyPI + GitHub Release + Homebrew tap updated.
- Ongoing: un-stub `.github/workflows/mobile-preview.yml` (add EXPO_TOKEN secret)
- Ongoing: remove `?legacy=1` Jinja2/htmx UI after Phase 7 release cycle
- Ongoing: run Lighthouse on mbair's live instance (skip here — headless)
- Note: E2E tests (`npm run e2e`) run in headless Chromium (Playwright route
  intercepts, no live FastAPI). Run from `web/frontend/`. Expect ~30s.
- Note: Mobile tests require `npm install` inside packages/mobile/ first.

## 6. Next prompt

```
Read docs/HANDOFF.md — Phase 7-1 (enhanced publish workflow) is complete.

This session: execute Phase 7-2 — macOS DMG + code signing.

Context:
- briefcase is the build tool (pip install briefcase)
- pyproject.toml needs a [tool.briefcase] section
- The CI job runs on macos-latest and adds to the existing publish.yml
- The DMG is uploaded to the GitHub Release (already created by the
  github-release job in publish.yml)

Before writing anything:
  1. Check if `resources/icon.icns` exists. If not, check for icon-512.png
     or similar — note what's available (don't create icons in CI, just
     document what the human needs to provide).
  2. Check if `[tool.briefcase]` already exists in pyproject.toml.
  3. Confirm the publish.yml github-release job — the new macos-dmg job
     should upload to the same release (use softprops/action-gh-release
     with `tag_name: ${{ github.ref_name }}`).

Key decisions:
  - If Apple Developer account / secrets are NOT available, skip Chunk 13
    entirely and move to Phase 8 (Tauri desktop app or Docker image).
  - If proceeding: add `macos-dmg` job to publish.yml that runs on
    macos-latest, needs: github-release, builds with briefcase, code-signs,
    notarizes, uploads the .dmg.
  - Required secrets to document (not to create):
      APPLE_DEVELOPER_CERT_P12, APPLE_DEVELOPER_CERT_PASSWORD,
      APPLE_NOTARIZE_APPLE_ID, APPLE_NOTARIZE_TEAM_ID,
      APPLE_NOTARIZE_PASSWORD

Do NOT bump _version.py or deploy to mbair in this session.
Commit atomically with descriptive message. Push to origin main.

After completing the work, update docs/HANDOFF.md:
  - Mark Chunk 13 complete (or skipped with reason) in §4
  - Update §1 with new state
  - Write §6 with prompt for the next session (Phase 8 or first live
    pipeline test: bump _version.py → 1.7.0, tag v1.7.0, verify CI)
```
