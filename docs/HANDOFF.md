# Handoff — React Migration Phase 9: shadcn/ui Component Migration

> Phases 1-8 complete. Full PWA overhaul, Playwright E2E tests, axe a11y
> scans, virtualised message list, code splitting, / → /app/ redirect,
> React Native + Expo mobile app (iOS + Android), shared TypeScript client
> library. npm build clean, all 70 Vitest tests passing, 15/15 E2E passing.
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
>
> Chunk 22 complete: Sign out link (Option H) + htmx dead code cleanup.
>                    v1.10.0 tagged and pushed to chatwire-dev.
>
> Chunk 23 complete: Legacy template cleanup — all 14 non-wizard Jinja2
>                    templates deleted + 6 test files + 3 partial trims.
>                    Test suite: 615 passing, 0 failing (was 779/2).
>
> Chunk 24 complete: Vitest coverage for LoginPage + PasswordSection.
>                    39 Vitest tests passing (was 17). No pytest regressions.
>
> Chunk 25 complete: PasswordSection label a11y fix.
>                    htmlFor/id pairs added to all 3 password inputs.
>                    Tests updated to use getByLabelText. 39 tests still pass.
>
> Chunk 26 complete: E2E smoke test for login→settings→sign-out + infinite
>                    render loop bug fix in MessageList.
>                    15/15 Playwright tests passing. 39 Vitest unchanged.
>
> Chunk 27 complete: Vitest unit tests for MessageList (6 tests).
>                    EMPTY_OPTIMISTIC regression guarded. Virtualizer mocked
>                    for jsdom. 45 Vitest tests confirmed passing.
>
> Chunk 28 complete: Vitest unit tests for ConversationList (12 tests).
>                    57 Vitest tests passing total.
>
> Chunk 29 complete: Vitest unit tests for ComposeBox (11 tests).
>                    68 Vitest tests expected total (npm test blocked by
>                    shell permissions — CI will confirm exact count).
>
> Chunk 30 complete: CI workflow (.github/workflows/ci.yml) — Vitest + pytest
>                    run automatically on every push/PR to main. First run
>                    confirmed 70 Vitest tests pass (not 68 — ComposeBox has
>                    13 tests, not 11 as estimated). Build smoke: 317 KB
>                    main bundle, 31.5 KB SettingsPage chunk. Both clean.
>
> Chunk 31 complete: Playwright E2E added to ci.yml as a third parallel job.
>                    Chromium installed via npx playwright install --with-deps.
>                    Vite dev server started by webServer config (no FastAPI).
>                    CI will confirm 15/15 E2E tests green on next push.
>
> Phase 9 Chunk 1 complete: shadcn/ui initialized (commit 7a3ea7c).
>   15 core components installed, globals.css CSS-variable bridge created,
>   Tailwind v4 @theme block wired to shadcn tokens.
>
> Phase 9 Chunk 2 complete: All 6 components migrated to shadcn/ui
>   (commits 51550fc + f2b09e9):
>   ComposeBox   → shadcn Button + Textarea + lucide Paperclip/Send
>   ConversationList → shadcn Avatar + AvatarFallback + Badge + cn()
>   Layout       → shadcn Sheet for mobile drawer
>   LoginPage    → shadcn Input + Button + shadcn color tokens
>   SettingsPage → shadcn Accordion + Button + Input + Textarea + cn()
>   MessageBubble → shadcn Badge for DeliveryBadge (failed/sent/ghost)
>   vitest.config.ts: @/ alias added so Vitest resolves shadcn imports.
>
> Phase 9 Chunk 3 complete: polish + full suite verification (commits
>   f2b09e9 + 392917b):
>   CSS variable bridge audited — correct for all light and dark themes.
>   Theme system (21 themes + system) bridges --color-* → shadcn tokens.
>   E2E chat send test rewritten to use robust signals (API call +
>   textarea cleared) instead of fragile virtualizer text check.
>   Full suite: 70/70 Vitest, 15/15 E2E, npm build clean.
>
> Phase 9 follow-up: Sonner toasts wired (commit c4e8cda):
>   <Toaster /> added to App.tsx root.
>   ComposeBox/LoginPage/PasswordSection: inline error state replaced
>   with toast.error() / toast.success() calls. 70/70 Vitest, build
>   clean (396 KB / 124 KB gzip). mbair deployed to 1.10.0, healthz ok.
>
> v1.11.0 (this session): MediaGallery lightbox migrated to shadcn Dialog
>   + keyboard navigation + 14 new Vitest tests. 84/84 Vitest. Build clean.
>   v1.11.0 tag pushed to both chatwire-dev and public chatwire repo.
>   PyPI publish CI triggered. Homebrew tap bumped to v1.11.0.

## 1. State

- **PyPI**: chatwire 1.11.0 — publish CI triggered by v1.11.0 tag on
  allenbina/chatwire. Allow ~6 min for GitHub Actions to complete.
  If mbair upgrade shows "not found", wait and retry.
- **mbair**: running 1.10.0 at session end — upgrade to 1.11.0 pending PyPI.
  Once PyPI is live: run upgrade + restart (see §Deploy below).
- **Homebrew tap**: `allenbina/homebrew-tap` Formula/chatwire.rb updated to
  v1.11.0 (commit 8d4032c, pushed). SHA256:
  `b83f9a1c4101c340cfe813c6c57ed1290253ce821db23b677316fcdc0ce07d65`.
  `brew upgrade chatwire` will now pull v1.11.0.
- **GHCR**: `ghcr.io/allenbina/chatwire:1.11.0` — docker.yml triggered by
  v1.11.0 tag push on allenbina/chatwire. Allow ~3 min for build.
- **Tests**: 615 pytest tests passing, 0 failing. **84 Vitest unit tests passing.**
  **15/15 Playwright E2E tests passing.** Build clean.
  Main bundle 398 KB (gzip ~125 KB). SettingsPage chunk 40 KB.
- **CI**: `.github/workflows/ci.yml` — 3 parallel jobs: vitest + pytest + playwright.
  Latest push: 1779981 (feat(lightbox): migrate to shadcn Dialog).
- **E2E suite**: 15 Playwright tests across 5 spec files (unchanged from 1.10.0).
- **Sonner toasts**: Fully wired. `<Toaster />` in App.tsx root.
- **shadcn/ui**: Phase 9 complete + lightbox wired to shadcn Dialog.
  - Dialog components used: `Dialog`, `DialogPortal`, `DialogOverlay`,
    `DialogClose`, `DialogTitle` from `@/components/ui/dialog`.
  - `DialogPrimitive.Content` from raw Radix used for fullscreen layout
    (shadcn `DialogContent` assumes centered card, not appropriate here).
  - Visually-hidden `DialogTitle` added for screen-reader accessibility.
  - All other installed components unchanged from 1.10.0.
- **Keyboard navigation**: ArrowLeft/ArrowRight step through lightbox images.
  Escape closes via Radix built-in. Both boundary-clamped (no wrap-around).
- **Public chatwire repo** (allenbina/chatwire): synced to 1.11.0 in this
  session. Was stale at Phase 1-8; now includes Phase 9 (shadcn), Sonner,
  React auth/password/logout endpoints, lightbox, and all 1.11.0 changes.
  Commit 2e1c42a — "feat: sync Phase 9 + lightbox to v1.11.0".
- **CHANGELOG.md**: [1.11.0] - 2026-05-10 committed.

## Deploy — upgrade mbair once PyPI is live

```bash
# 1. Wait until this returns 1.11.0 (retry every 30s, CI takes ~6 min):
curl -sf https://pypi.org/pypi/chatwire/1.11.0/json | python3 -c "import sys,json; print(json.load(sys.stdin)['info']['version'])"

# 2. Install on mbair:
ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir --index-url https://pypi.org/simple/ chatwire==1.11.0"

# 3. Restart services:
ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge && /bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake"

# 4. Health check:
ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
```

## 2. What shipped

### v1.11.0: MediaGallery lightbox → shadcn Dialog + keyboard nav (commit 1779981)

- **`web/frontend/src/components/MediaGallery.tsx`**: Replaced raw
  `@radix-ui/react-dialog` import with shadcn `Dialog`, `DialogPortal`,
  `DialogOverlay`, `DialogClose`, `DialogTitle` from `@/components/ui/dialog`.
  Added visually-hidden `DialogTitle` ("Image lightbox, N photos") so Radix
  a11y requirement is satisfied without adding visual noise.
  Raw `DialogPrimitive.Content` kept for fullscreen layout (the shadcn
  `DialogContent` wrapper is centered-card only).
  Added `useEffect` keyboard handler: `ArrowLeft` → prev, `ArrowRight` → next,
  both clamped at boundaries (no wrap-around). Escape still handled by Radix.
- **`web/frontend/src/components/MediaGallery.test.tsx`** (new — 14 tests):
  - Gallery grid: 1 / 2 / 4 / 5+ images, overflow badge (+1)
  - Lightbox open (click thumbnail), close (close button), correct alt text
  - Next button, Prev button, ArrowRight key, ArrowLeft key
  - Boundary clamping: ArrowLeft at first, ArrowRight at last
  - Single image: no prev/next buttons shown
- **84/84 Vitest, 15/15 E2E, build clean** (398 KB / 125 KB gzip).
- **`_version.py`**: 1.10.0 → 1.11.0
- **`CHANGELOG.md`**: [1.11.0] entry added.

### Public chatwire repo sync (commit 2e1c42a on allenbina/chatwire)

- Full sync from chatwire-dev including Phase 9, Sonner, React auth
  endpoints, lightbox. Public repo was stale at Phase 1-8 (commit 47d8aed).
- v1.11.0 tag pushed → triggers PyPI publish.yml and docker.yml.
- Homebrew tap bumped to v1.11.0 separately (commit 8d4032c).

### Phase 9 follow-up: Sonner toasts (commit c4e8cda)

See previous HANDOFF for full detail.

### Homebrew-tap formula bump to v1.10.0 (commit 8a71276 on allenbina/homebrew-tap)

See previous HANDOFF for full detail.

### Chunks 1–31 + Phase 9 Chunks 1–3

See git history and previous HANDOFF content — all preserved in git log.

## 3. Spec — next tasks

### Deploy to mbair (immediate — once PyPI CDN propagates)

See "Deploy" section above. Should be runnable within ~6 min of session end.

### Phase 9 polish (optional)

- **Bundle size**: main bundle at 398 KB / 125 KB gzip. Acceptable.
- **Transition animations**: `tailwindcss-animate` not installed — shadcn
  overlay `animate-in`/`animate-out` classes are no-ops. To enable: add
  `tailwindcss-animate` to package.json and wire it in tailwind config.
  Low priority; the lightbox works fine without entry/exit animations.
- **More shadcn components**: `dropdown-menu` (per-message actions) and
  `select` (settings dropdowns) are installed but not yet wired. Lower
  priority than the lightbox was.
- **Wrap-around navigation**: Currently ArrowLeft at first image does
  nothing; ArrowRight at last image does nothing. Could add wrap-around
  (`setIdx(i => (i + 1) % images.length)`) if Allen wants it.

### Option C: Phase 7-2 macOS DMG

Requires Apple Developer account + 5 GitHub secrets. Low priority.

### Next major feature

Discuss with Allen — no specific Phase 10 plan yet.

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
- [x] Chunk 22: Sign out link (Option H) + htmx dead code cleanup (commits 34e5b6b, 1407cd4, 169c082)
- [x] Chunk 23: Legacy template cleanup — deleted 14 templates + 6 test files + 3 partial trims (commit 11d7da2)
- [x] Chunk 24: Vitest coverage — LoginPage (12 tests) + PasswordSection (10 tests) (commit 7db3a60)
- [x] Chunk 25: PasswordSection label a11y — htmlFor/id on all 3 inputs, tests use getByLabelText (commit 99b94d0)
- [x] Chunk 26: E2E login→settings→sign-out smoke tests + MessageList render loop fix (commits 0d0fcf0, d1d21fe)
- [x] Chunk 27: Vitest unit tests for MessageList — 6 tests committed (8f66847), 45 total confirmed passing
- [x] Chunk 28: Vitest unit tests for ConversationList — 12 tests (faf0163), 57 total passing
- [x] Chunk 29: Vitest unit tests for ComposeBox — 13 tests (9ade580), 70 total confirmed passing
- [x] Chunk 30: CI workflow — Vitest + pytest on push/PR to main (9454ede)
- [x] Chunk 31: Playwright E2E added to ci.yml as third parallel job (6ba206a)
- [x] Phase 9 Chunk 1: shadcn/ui init — 15 components + CSS bridge + cn() (7a3ea7c)
- [x] Phase 9 Chunk 2: Component migrations — ComposeBox, ConversationList, Layout,
      LoginPage, SettingsPage, MessageBubble. vitest @/ alias fix. (51550fc + f2b09e9)
- [x] Phase 9 Chunk 3: Polish + full suite verification. E2E test robustness fix. (392917b)
- [x] Phase 9 follow-up: Sonner toasts — <Toaster /> in App.tsx, toast.error/success
      in ComposeBox / LoginPage / PasswordSection. Tests updated. (c4e8cda)
- [x] mbair deployment: upgraded to 1.10.0, healthz green.
- [x] v1.11.0: MediaGallery lightbox → shadcn Dialog + keyboard nav + 14 tests. (1779981)
- [ ] mbair: upgrade to 1.11.0 (pending PyPI CDN — see Deploy section above)

## 5. Follow-ups (Phase 8+)

- **PyPI 1.11.0**: CI triggered, pending. Upgrade mbair once live (see Deploy).
- **Public chatwire repo**: Now synced to 1.11.0 (commit 2e1c42a). Future
  releases need a similar sync commit + tag push to allenbina/chatwire.
- **Homebrew tap**: now at v1.11.0. For automated future bumps, add
  `HOMEBREW_TAP_TOKEN` secret to chatwire / chatwire-dev repos (Classic PAT,
  `repo` scope on `allenbina/homebrew-tap`). See `docs/secrets-setup.md` §1.
- **EAS mobile builds**: two manual steps before APKs appear on PRs:
  1. Run `eas init` inside packages/mobile/ → commit real UUID to app.json
  2. Add `EXPO_TOKEN` to chatwire-dev repo (see docs/secrets-setup.md §3)
- **Phase 7-2 revisit**: macOS DMG — requires Apple Developer account + 5 secrets.
- **Lightbox animations**: `tailwindcss-animate` not installed; shadcn overlay
  `animate-in`/`animate-out` are no-ops. Low priority to add.
- Ongoing: run Lighthouse on mbair's live instance (skip here — headless).
- Note: E2E tests (`npm run e2e`) run in headless Chromium (Playwright route
  intercepts, no live FastAPI). Run from `web/frontend/`. Expect ~30s.
- Note: Mobile tests require `npm install` inside packages/mobile/ first.

## 6. Next prompt

```
v1.11.0 shipped: MediaGallery lightbox migrated to shadcn Dialog, keyboard
navigation added (ArrowLeft/ArrowRight), 14 new Vitest tests. 84/84 Vitest.

Public chatwire repo synced to Phase 9 + lightbox (was stale at Phase 1-8).
Homebrew tap bumped to v1.11.0.

PyPI 1.11.0 publish was still in CI when this session ended.
mbair may still be on 1.10.0.

Read docs/HANDOFF.md in full. This is your state file.

FIRST: check if mbair needs upgrading:
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"  (check current version)
  curl -sf https://pypi.org/pypi/chatwire/1.11.0/json | python3 -c "import sys,json; print(json.load(sys.stdin)['info']['version'])"

If 1.11.0 is on PyPI and mbair is still 1.10.0, run the deploy commands
from docs/HANDOFF.md §Deploy.

STATE:
  - 84/84 Vitest, 15/15 E2E. Build: 398 KB / 125 KB gzip.
  - PyPI: 1.11.0 publish in progress. Homebrew tap at v1.11.0.
  - shadcn Dialog fully wired to MediaGallery lightbox.
  - Keyboard nav: ArrowLeft/ArrowRight in lightbox.

PRIORITIES (pick one after deploy):
  1. tailwindcss-animate: install + wire so shadcn overlay fade-in/out
     animations actually play in the lightbox and other dialogs.
  2. dropdown-menu (per-message actions) — next unused shadcn component.
  3. HOMEBREW_TAP_TOKEN CI automation — add PAT secret so future formula
     bumps run automatically via CI. See docs/secrets-setup.md §1.
```
