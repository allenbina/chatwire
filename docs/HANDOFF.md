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

## 1. State

- **PyPI**: chatwire 1.10.0 — live.
- **mbair**: running 1.10.0 (healthz green — deployed this session).
- **Homebrew tap**: `allenbina/homebrew-tap` Formula/chatwire.rb updated to
  v1.10.0 (commit 8a71276, pushed). GitHub tarball SHA256:
  `2e8ce6917f71c943015077c1c17d8450b224c2ce6d733e4679f10ba960d8c8cd`.
  `brew upgrade chatwire` will now pull v1.10.0 on mbair.
- **GHCR**: `ghcr.io/allenbina/chatwire:1.10.0` — docker.yml triggered by v1.10.0
  tag push (allow ~3 min for build to complete).
- **Tests**: 615 pytest tests passing, 0 failing. **70 Vitest unit tests passing.**
  **15/15 Playwright E2E tests passing.** Build clean.
  Main bundle 396 KB (gzip ~124 KB). SettingsPage chunk 40 KB.
  (Bundle grew ~79 KB raw / ~23 KB gzip vs pre-shadcn due to shadcn/ui + sonner.)
- **CI**: `.github/workflows/ci.yml` — 3 parallel jobs: vitest + pytest + playwright.
  Pushed c4e8cda.
- **E2E suite**: 15 Playwright tests across 5 spec files:
  - `auth.spec.ts` (2): 401 redirect to /app/login
  - `a11y.spec.ts` (2): axe-core scans of chat + settings pages
  - `chat.spec.ts` (3): conversation list, click-to-open, send (textarea cleared + API called)
  - `settings.spec.ts` (3): Appearance accordion, theme swatches, CSS vars
  - `login-flow.spec.ts` (5): login form, submit redirect, settings render,
    sign out link, full smoke flow
- **Sonner toasts**: Fully wired. `<Toaster />` in App.tsx root. All inline
  error/success state removed from ComposeBox, LoginPage, PasswordSection.
  Tests assert `toast.error`/`toast.success` calls via `vi.mock('sonner')`.
- **shadcn/ui**: Phase 9 complete. All components migrated.
  - Components installed: accordion, avatar, badge, button, dialog,
    dropdown-menu, input, scroll-area, select, separator, sheet,
    sonner, tabs, textarea, tooltip.
  - CSS variable bridge: globals.css maps --color-* app tokens → shadcn
    --background/--foreground/--primary/etc. 21 themes + system theme all
    route through this bridge. No hard-coded colors in shadcn components.
  - vitest.config.ts has resolve.alias @/ → src/ (matches vite.config.ts).
- **MessageList bug fixed**: Infinite render loop caused by `useChatStore`
  selector returning new `[]` on every render. Fixed with `EMPTY_OPTIMISTIC`
  sentinel (commit d1d21fe).
- **PasswordSection a11y**: All 3 password inputs now associated to labels via
  `htmlFor`/`id`. Tests use `getByLabelText` (commit 99b94d0).
- **Mobile app**: Phase 6 complete — all 5 chunks committed and pushed.
  Expo ~53 + React Native 0.79.
- **CI/CD pipeline**: 7 jobs total across 3 publish/docker/mobile workflows +
  ci.yml (Vitest + pytest + playwright on every push).
- **CHANGELOG.md**: [1.10.0] - 2026-05-09 committed.
- **Default UI**: `/` always redirects to `/app/` (302). Only React SPA;
  login at `/app/login`.
- **Login flow**: Auth middleware redirects unauthenticated requests to
  `/app/login`. React LoginPage POSTs JSON to `/api/ui/auth/login`. On
  success, cookie set + `window.location.href` redirect. Settings page
  footer now has a "Sign out" link → `GET /logout`.
- **Secrets documented**: `docs/secrets-setup.md` updated (commit adb2894).
  HOMEBREW_TAP_TOKEN and EXPO_TOKEN not yet added — see docs for exact steps.
  Formula/chatwire.rb in allenbina/homebrew-tap is now at **v1.10.0** (bumped
  this session via manual push).
- **web/templates/**: Only `wizard/` subdir remains. All 14 legacy Jinja2
  templates deleted (commit 11d7da2). `templates` object in main.py kept
  because setup_wizard.py still uses the wizard/ subdir.
- **PasswordSection**: exported from SettingsPage.tsx (commit 7db3a60) to
  allow direct unit testing without the full Layout/Router context.

## 2. What shipped

### Homebrew-tap formula bump to v1.10.0 (commit 8a71276 on allenbina/homebrew-tap)

- Cloned `allenbina/homebrew-tap` on plinux.
- Updated `Formula/chatwire.rb`: URL bumped from v1.7.0 → v1.10.0; SHA256
  updated to GitHub archive tarball hash
  `2e8ce6917f71c943015077c1c17d8450b224c2ce6d733e4679f10ba960d8c8cd`.
- Committed and pushed to origin main. `brew upgrade chatwire` on mbair
  (or any fresh `brew install chatwire`) will now resolve 1.10.0.
- No HOMEBREW_TAP_TOKEN CI automation was needed — manual clone + push
  with existing SSH key was sufficient.

### Phase 9 follow-up: Sonner toasts (commit c4e8cda)

- **`web/frontend/src/App.tsx`**: Added `<Toaster />` at root (inside
  QueryClientProvider, outside BrowserRouter) so toasts work on every page
  including LoginPage which doesn't use Layout.
- **`web/frontend/src/components/ComposeBox.tsx`**: Removed `error` state,
  inline `<p>` error element, and the render-side `setTimeout` hack. Now calls
  `toast.error(message)` on send/upload failure. Error messages still restore
  the textarea text on send failure.
- **`web/frontend/src/pages/LoginPage.tsx`**: Removed `error` state and the
  `role="alert"` inline banner. Now calls `toast.error(message)` for wrong
  password, rate-limit, and network errors.
- **`web/frontend/src/pages/SettingsPage.tsx`** (`PasswordSection`): Removed
  `msg`/`setMsg` state, `flash()` helper, and inline `<span>`. Now calls
  `toast.error()` for mismatch/API errors and `toast.success()` for password
  set/changed/removed success events.
- **3 test files updated**: `vi.mock('sonner', () => ({ toast: { error: vi.fn(),
  success: vi.fn() } }))` added. Error/success assertions changed from
  `findByText()/findByRole('alert')` to `expect(vi.mocked(toast.error)).toHaveBeenCalledWith(...)`.
- **70/70 Vitest, build clean** (396 KB / 124 KB gzip).

### Phase 9 Chunk 3: Full suite verification + E2E robustness (commit 392917b)

- **`web/frontend/e2e/chat.spec.ts`**: Rewrote the "typing and submitting a
  message" test to use robust signals:
  - `page.waitForRequest('/api/ui/send')` — verifies the send API was called
  - `expect(compose).toHaveValue('')` — verifies textarea was cleared after send
  - Removed check for optimistic bubble text in virtual list (fragile: mock
    resolves instantly, window between addOptimistic/clearOptimistic is sub-ms)
  - Test description updated to match new assertions.
- **CSS variable bridge audit**: globals.css `--color-*` → shadcn tokens
  mapping verified. 21 themes (7 light, 14 dark) + system theme all route
  through the bridge. Light themes (catppuccin-latte, default, github-light,
  gruvbox-light, one-light, rose-pine-dawn, solarized-light, system.colors)
  are explicitly defined and will apply correctly to shadcn components.
- **Full suite**: 70/70 Vitest, 15/15 E2E, build clean.

### Phase 9 Chunk 2 completion: vitest alias + MessageBubble (commit f2b09e9)

- **`web/frontend/vitest.config.ts`**: Added `resolve.alias: { '@': src/ }`.
  Vitest has its own bundled vite and doesn't inherit vite.config.ts's resolve
  settings. Without this, all 5 test files importing `@/components/ui/*`
  failed with "Does the file exist?" errors. All 70 tests now resolve correctly.
- **`web/frontend/src/components/MessageBubble.tsx`**: Migrated `DeliveryBadge`
  from hand-rolled `<span>` elements to shadcn `Badge` component:
  - `failed` → `variant="destructive"`
  - `sent` → `variant="secondary"`
  - `ghost`/other → `variant="outline"` with `text-[--color-warning]` override

### Phase 9 Chunk 2 partial: 5 component migrations (commit 51550fc)

- **ComposeBox.tsx**: shadcn `Button` (ghost icon variant for attach, default
  for send) + `Textarea`. lucide-react `Paperclip` + `Send` icons.
- **ConversationList.tsx**: shadcn `Avatar` + `AvatarFallback` + `Badge` + `cn()`.
- **Layout.tsx**: shadcn `Sheet` + `SheetContent` + `SheetTitle` for mobile
  sidebar drawer (replaces hand-rolled absolute-positioned overlay).
- **LoginPage.tsx**: shadcn `Input` + `Button`. Color tokens use shadcn
  semantic vars (`bg-card`, `text-foreground`) bridged to app tokens.
- **SettingsPage.tsx**: shadcn `Accordion` + `AccordionItem` + `AccordionTrigger`
  + `AccordionContent` + `Button` + `Input` + `Textarea` + `cn()`.

### Phase 9 Chunk 1: shadcn/ui initialized (commit 7a3ea7c)

- **15 shadcn components installed**: accordion, avatar, badge, button, dialog,
  dropdown-menu, input, scroll-area, select, separator, sheet, sonner, tabs,
  textarea, tooltip.
- **`web/frontend/src/index.css`**: CSS variable bridge + Tailwind v4 `@theme`
  block mapping app `--color-*` tokens to shadcn semantic token names.
- **`web/frontend/src/lib/utils.ts`**: `cn()` helper (clsx + tailwind-merge).
- **`components.json`**: shadcn config (Tailwind v4 + CSS vars mode).

### Chunk 31: Playwright E2E added to CI (commit 6ba206a)

See previous HANDOFF for full detail.

### Chunks 1–31

See git history and previous HANDOFF content — all preserved in git log.

## 3. Spec — next tasks

### ~~Option G-remainder: homebrew-tap formula bump~~ DONE
`allenbina/homebrew-tap` Formula/chatwire.rb is now at v1.10.0 (commit
8a71276, pushed). Done this session via manual clone + push.

### Phase 9 polish (optional)

- **Bundle size**: main bundle at 396 KB / 124 KB gzip. Acceptable. If it grows
  past 400 KB gzip, tree-shake unused lucide icons or lazy-load heavy shadcn
  components.
- **Transition animations**: Additional CSS transitions on message bubbles or
  navigation beyond what Radix UI Sheet/Accordion already provide.
- **More shadcn components**: dialog (for lightbox), dropdown-menu (for per-message
  actions), select (for settings dropdowns), tabs (for settings sections) are
  installed but not yet wired to any component. Pick up as needed.

### Option C: Phase 7-2 macOS DMG
Requires Apple Developer account + 5 GitHub secrets. Low priority until available.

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

## 5. Follow-ups (Phase 8+)

- **PyPI 1.10.0**: Live. mbair deployed and healthz green. Done.
- **Homebrew tap**: now at v1.10.0 via manual push. For future automated bumps,
  add `HOMEBREW_TAP_TOKEN` secret to chatwire / chatwire-dev repos (Classic PAT,
  `repo` scope on `allenbina/homebrew-tap`). See `docs/secrets-setup.md` §1.
- **EAS mobile builds**: two manual steps before APKs appear on PRs:
  1. Run `eas init` inside packages/mobile/ → commit real UUID to app.json
  2. Add `EXPO_TOKEN` to chatwire-dev repo (see docs/secrets-setup.md §3)
- **Phase 7-2 revisit**: macOS DMG — requires Apple Developer account + 5 secrets.
- **Phase 9 polish** (optional): Sonner toasts, dialog lightbox, bundle trimming.
- Ongoing: run Lighthouse on mbair's live instance (skip here — headless).
- Note: E2E tests (`npm run e2e`) run in headless Chromium (Playwright route
  intercepts, no live FastAPI). Run from `web/frontend/`. Expect ~30s.
- Note: Mobile tests require `npm install` inside packages/mobile/ first.

## 6. Next prompt

```
Phase 9 + Sonner toasts complete. mbair running 1.10.0. Homebrew tap
bumped to v1.10.0. All pushed to origin main.

Read docs/HANDOFF.md in full. This is your state file.

STATE:
  - Phase 9 (shadcn/ui migration) fully complete.
  - Sonner toasts: <Toaster /> in App.tsx root; ComposeBox / LoginPage /
    PasswordSection all use toast.error()/toast.success() — no inline state.
  - 70/70 Vitest, 15/15 E2E. Build: 396 KB / 124 KB gzip, clean TypeScript.
  - PyPI: 1.10.0 live. mbair: 1.10.0, healthz green.
  - Homebrew tap: allenbina/homebrew-tap Formula/chatwire.rb at v1.10.0.

PRIORITIES (pick one):
  1. Phase 9 polish — more shadcn wiring:
     dialog (lightbox for images), dropdown-menu (per-message actions),
     or select (settings dropdowns) are installed but unused.
     Start with one: dialog lightbox is the most user-visible.

  2. Next major feature (discuss with Allen via ntfy if needed).

  3. HOMEBREW_TAP_TOKEN CI automation — add the PAT secret to chatwire and
     chatwire-dev repos so future formula bumps run automatically via CI.
     See docs/secrets-setup.md §1 for steps.
```
