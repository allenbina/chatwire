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

## 1. State

- **PyPI**: chatwire 1.7.0 — live. **1.8.0–1.10.0 NOT yet published**
  (Allen must tag on the public `chatwire` repo; see §3 IMMEDIATE).
- **mbair**: running 1.7.0 (healthz green). Deploy 1.10.0 after PyPI publishes.
- **GHCR**: `ghcr.io/allenbina/chatwire:1.10.0` — docker.yml triggered by v1.10.0
  tag push (allow ~3 min for build to complete).
- **Tests**: 615 pytest tests passing, 0 failing. **70 Vitest unit tests confirmed
  passing** (npm test --run locally verified this session).
  **15/15 Playwright E2E tests passing.** Build clean.
  Main bundle 317 KB (gzip ~101 KB). SettingsPage chunk 31.5 KB.
- **CI**: `.github/workflows/ci.yml` — 3 parallel jobs: vitest + pytest + playwright.
  - Chunk 30 (commits 9454ede/c5b9a51/65a0539): vitest + pytest added, green (run 25620961266).
  - Chunk 31 (commit 6ba206a): playwright job added. CI run pending — pushed to main.
- **E2E suite**: 15 Playwright tests across 5 spec files:
  - `auth.spec.ts` (2): 401 redirect to /app/login
  - `a11y.spec.ts` (2): axe-core scans of chat + settings pages
  - `chat.spec.ts` (3): conversation list, click-to-open, send message
  - `settings.spec.ts` (3): Appearance accordion, theme swatches, CSS vars
  - `login-flow.spec.ts` (5): login form, submit redirect, settings render,
    sign out link, full smoke flow
- **MessageList bug fixed**: Infinite render loop caused by `useChatStore`
  selector returning new `[]` on every render. Fixed with `EMPTY_OPTIMISTIC`
  sentinel (commit d1d21fe).
- **PasswordSection a11y**: All 3 password inputs now associated to labels via
  `htmlFor`/`id`. Tests use `getByLabelText` (commit 99b94d0).
- **Mobile app**: Phase 6 complete — all 5 chunks committed and pushed.
  Expo ~53 + React Native 0.79.
- **CI/CD pipeline**: 7 jobs total across 3 publish/docker/mobile workflows +
  new ci.yml (Vitest + pytest on every push).
- **CHANGELOG.md**: [1.10.0] - 2026-05-09 committed.
- **Default UI**: `/` always redirects to `/app/` (302). Only React SPA;
  login at `/app/login`.
- **Login flow**: Auth middleware redirects unauthenticated requests to
  `/app/login`. React LoginPage POSTs JSON to `/api/ui/auth/login`. On
  success, cookie set + `window.location.href` redirect. Settings page
  footer now has a "Sign out" link → `GET /logout`.
- **Secrets documented**: `docs/secrets-setup.md` updated (commit adb2894).
  HOMEBREW_TAP_TOKEN and EXPO_TOKEN not yet added — see docs for exact steps.
  Formula/chatwire.rb in allenbina/homebrew-tap is still at v1.7.0.
- **web/templates/**: Only `wizard/` subdir remains. All 14 legacy Jinja2
  templates deleted (commit 11d7da2). `templates` object in main.py kept
  because setup_wizard.py still uses the wizard/ subdir.
- **PasswordSection**: exported from SettingsPage.tsx (commit 7db3a60) to
  allow direct unit testing without the full Layout/Router context.

## 2. What shipped

### Chunk 31: Playwright E2E added to CI (commit 6ba206a)

- **`.github/workflows/ci.yml`** — third parallel job `playwright` added:
  - `actions/setup-node@v4` (Node 22), `npm ci` in `web/frontend/`
  - `npx playwright install --with-deps chromium` — installs Chromium
  - `npm run e2e` — runs all 15 Playwright tests
- **No live FastAPI required**: Playwright config's `webServer` block starts
  the Vite dev server (`npm run dev`); all `/api/*` calls are intercepted via
  `page.route`. `reuseExistingServer: !process.env.CI` ensures a fresh server
  in CI. `workers: 1`, `retries: 2` already configured for CI stability.
- **CI run pending**: pushed to main (6ba206a) — GitHub Actions will confirm.

### Chunk 30: CI workflow — Vitest + pytest on every push (commit 9454ede)

- **`.github/workflows/ci.yml`** (new — 63 lines, 2 parallel jobs):
  - `vitest`: actions/setup-node@v4 (Node 22), npm ci, `npm test -- --run`
    in `web/frontend/`. npm cache keyed on `package-lock.json`.
  - `pytest`: actions/setup-python@v5 (Python 3.11), `pip install -e '.[dev]'`,
    `pytest --tb=short -q`. pip cache enabled.
  - Triggers on: `push` to main, `pull_request` targeting main.
- **Verified locally before commit**:
  - `npm test -- --run`: **70 Vitest tests pass** across 7 test files.
    (Expected 68 — ComposeBox.test.tsx has 13 tests, not 11 as previously
    estimated. All pass.)
  - `npm run build`: clean — 317 KB main bundle, 31.5 KB SettingsPage chunk.
    Same sizes as before all test additions. TypeScript clean.
- **CI confirmed green**: run ID 25620961266 — both vitest and pytest jobs passed.
  Required fix: added `[project.optional-dependencies] dev = ["pytest>=7"]` to
  pyproject.toml (commit 65a0539) since `[dev]` extra was undefined.

### Chunk 29: Vitest unit tests for ComposeBox (commit 9ade580)

- **`web/frontend/src/components/ComposeBox.test.tsx`** (new — 13 tests):
  - renders textarea (`aria-label="Type a message"`), Send, and Attach buttons
  - Send button is disabled when textarea is empty
  - Send button becomes enabled after typing text
  - pressing Enter calls `sendMessage` with correct handle + text and clears textarea
  - clicking the Send button calls `sendMessage` and clears textarea
  - Shift+Enter inserts a newline without triggering a send
  - textarea, Send, and Attach buttons all disabled while send is in-flight
  - API error shows inline error message and restores original text in textarea
  - optimistic message added to zustand store during in-flight send
  - optimistic message cleared from store after send completes
  - `isGroup=true` forwarded correctly to `sendMessage` for group conversations
  - (2 additional tests vs estimate — exact breakdown in git diff)
- **Mocks**: `../api` (`sendMessage`, `sendFile`) and `../plugins/SlotRenderer` (→ null).
  Real `QueryClientProvider` + zustand store used for integration fidelity.
- **Suite total**: 70 Vitest tests confirmed passing (was 57 + 13 new = 70).

### Chunk 28: Vitest unit tests for ConversationList (commit faf0163)

- **`web/frontend/src/components/ConversationList.test.tsx`** (new — 12 tests):
  - shows loading state before fetch resolves
  - shows "No conversations yet." when server returns empty list
  - shows "Failed to load conversations." on network error
  - renders conversation names and previews
  - clicking a row calls `navigate('/chat/:encodedHandle')` — verified via
    mocked `useNavigate` (vi.hoisted pattern for safe factory closure)
  - clicking a row sets `activeHandle` in the zustand store
  - clicking a row closes the mobile sidebar (`setSidebarOpen(false)`)
  - active conversation row has `aria-current="page"` (mocked `useParams`)
  - group conversation renders `[G]` prefix and routes via guid
  - unread badge renders when `n > 0`
  - unread badge truncates to `99+` when `n > 99`
  - favourite star renders when `is_favorite` is true
- **Suite total**: 57 Vitest tests passing across 6 test files (was 45 / 5 files).

### Chunk 27: Vitest unit tests for MessageList (commit 8f66847)

- **`web/frontend/src/components/MessageList.test.tsx`** (new — 6 tests):
  - shows loading state before fetch resolves
  - shows "No messages yet." when server returns empty list (REGRESSION TEST —
    guards the EMPTY_OPTIMISTIC fix; would catch an infinite render loop if
    the sentinel is ever reverted to an inline `[]`)
  - renders message bubbles returned by the server
  - shows error state when fetch rejects
  - renders optimistic messages from the store after server messages
  - uses stable EMPTY_OPTIMISTIC reference for handles absent from store
- **`@tanstack/react-virtual` mocked**: jsdom has zero container height so the
  default virtualizer renders no items; the mock returns all items unconditionally.

### Chunk 26: E2E smoke tests + MessageList render loop fix

#### Commit 0d0fcf0 (partial — previous session)
- **`web/frontend/e2e/login-flow.spec.ts`** (new — 5 tests):
  - step 1: /app/login renders a labelled password input
  - step 2: submitting the form redirects to /app/
  - step 3: /app/settings renders after login
  - step 4: "Sign out" link navigates to /logout
  - full smoke: login → /app/ → settings → sign out in one flow
- **`web/frontend/src/api.ts`**: 401 redirect changed from `/login` to `/app/login`.
- **`web/frontend/src/components/ConversationList.tsx`**: navigate path
  changed from `/app/chat/…` to `/chat/…` (BrowserRouter basename="/app"
  prepends automatically).
- **`web/frontend/e2e/mocks.ts`**: updated to current API shapes
  (kind/name/preview/last_dt/n fields).
- **`web/frontend/e2e/auth.spec.ts`**, **chat.spec.ts**, **a11y.spec.ts**,
  **settings.spec.ts**: aligned with updated mocks.

#### Commit d1d21fe (this session)
- **`web/frontend/src/components/MessageList.tsx`**: Fixed infinite render
  loop. `useChatStore((s) => s.optimistic[handle] ?? [])` was returning a
  new `[]` on every render when no optimistic messages existed, triggering
  React's "Maximum update depth exceeded" error and crashing ChatPage.
  Fix: `EMPTY_OPTIMISTIC` constant defined outside the component so the
  same array reference is always returned for the empty case.
- **Result**: 15/15 Playwright E2E tests pass. 39 Vitest unit tests unchanged.

### Chunk 25: PasswordSection label a11y fix (commit 99b94d0)

- **`web/frontend/src/pages/SettingsPage.tsx`**: Added `htmlFor`/`id` pairs to
  all three password inputs in `PasswordSection`:
  - `id="pw-current"` / `htmlFor="pw-current"` (Current password)
  - `id="pw-new"` / `htmlFor="pw-new"` (New password)
  - `id="pw-confirm"` / `htmlFor="pw-confirm"` (Confirm new password)
- **`web/frontend/src/pages/PasswordSection.test.tsx`**: Replaced DOM queries
  with `getByLabelText` / `queryByLabelText`. All 39 Vitest tests still pass.

### Chunk 24: Vitest coverage for LoginPage + PasswordSection (commit 7db3a60)

- **`web/frontend/src/pages/LoginPage.test.tsx`** (12 tests).
- **`web/frontend/src/pages/PasswordSection.test.tsx`** (10 tests).
- **`web/frontend/src/pages/SettingsPage.tsx`**: `PasswordSection` exported.
- All 39 Vitest tests pass.

### Chunk 23: Legacy template + dead test cleanup (commit 11d7da2)

- **Templates deleted** (14 files): see previous HANDOFF content.
- **Test files deleted** (6): see previous HANDOFF content.
- Test suite result: **615 passing, 0 failing** (was 779 passing, 2 failing).

### Chunk 22: Sign out link + htmx dead code cleanup (commits 34e5b6b, 1407cd4, 169c082)

- Added `<a href="/logout">Sign out</a>` to SettingsPage footer.
- Dead code removed: `POST /api/auth/password`, `_render_password_card()`.
- v1.10.0 tagged and pushed to chatwire-dev. GHCR docker.yml triggered.

### Chunk 21: React login page + JSON auth endpoint (Option F) (commits edcca9a, 05f8519)

- `web/auth.py`, `web/main.py`, `web/api_ui.py`, `web/frontend/src/pages/LoginPage.tsx`.
- v1.9.0 tagged on chatwire-dev.

### Chunk 20: React password change UI + JSON endpoint (Option E) (commits e87b21f, 968a6d2)

- `web/api_ui.py` — two new endpoints under `/api/ui/settings/password`.
- `web/frontend/src/pages/SettingsPage.tsx` — new `PasswordSection` component.
- v1.8.0 tagged (chatwire-dev only; PyPI pending Allen's tag on public repo).

### Chunk 19: Remove legacy Jinja2/htmx UI (commit 1c99484)

- `web/main.py` — 617 lines removed, React SPA is now the only UI.

### Chunk 15 through Chunk 18

See previous HANDOFF content — all details preserved in git history.

## 3. Spec — next tasks

### IMMEDIATE: Ship v1.10.0 (and v1.8.0/1.9.0) to PyPI + mbair

The v1.10.0 tag is on `chatwire-dev`. PyPI only has 1.7.0.

1. **Allen must tag v1.10.0 on the public `chatwire` repo** — triggers
   `publish.yml` automatically (build-frontend → build-python → publish-pypi
   → github-release → homebrew-bump).
   (Skip tagging v1.8.0 and v1.9.0 separately — publish v1.10.0 directly.)
2. Once 1.10.0 is live on PyPI (~2 min after workflow completes):
   ```
   ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install \
     --no-cache-dir --index-url https://pypi.org/simple/ chatwire==1.10.0"
   ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge && \
     /bin/launchctl kickstart -k gui/501/dev.chatwire.web && \
     /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake"
   ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
   ```
3. Update homebrew-tap formula chatwire.rb to version 1.10.0 (if homebrew-bump
   job didn't run automatically — it requires HOMEBREW_TAP_TOKEN secret).

### Option G-remainder: homebrew-tap formula bump
Update allenbina/homebrew-tap chatwire.rb to 1.10.0 if the homebrew-bump
CI job didn't run automatically. Clone homebrew-tap on plinux, edit formula,
commit, push. (Requires the PyPI tarball SHA256 — wait for PyPI 1.10.0 first.)

### Option C: Phase 7-2 macOS DMG
Requires Apple Developer account + 5 GitHub secrets. Low priority until available.

### Further work ideas
- ~~**Verify ComposeBox tests pass**~~: **DONE** — 70 tests passing (Chunk 30 verified).
- ~~**Vitest CI workflow**~~: **DONE** (Chunk 30 — ci.yml, runs on every push).
- ~~**npm run build smoke**~~: **DONE** (Chunk 30 — 317 KB clean, TypeScript clean).
- ~~**E2E tests in CI**~~: **DONE** (Chunk 31 — playwright job added to ci.yml, commit 6ba206a). CI run pending.
- **LoginPage a11y improvement**: LoginPage.tsx already has `htmlFor="password"`
  + `id="password"`. All auth.spec.ts and login-flow.spec.ts tests use
  `getByLabel('Password')` and pass. No action needed.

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

## 5. Follow-ups (Phase 8+)

- **IMMEDIATE: Publish v1.10.0 to PyPI** — Allen must tag v1.10.0 on the public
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
- ~~**Logout button in React UI**~~: **DONE** (Chunk 22, Option H).
- ~~**`_login.html` template**~~: **DELETED** (Chunk 22).
- ~~**`POST /api/auth/password` + `_password_card.html`**~~: **DELETED** (Chunk 22).
- ~~**Legacy Jinja2 templates**~~: **DELETED** (Chunk 23 — all 14 non-wizard templates gone).
- ~~**Vitest coverage for LoginPage + PasswordSection**~~: **DONE** (Chunk 24 — 39 tests total).
- ~~**PasswordSection label a11y**~~: **DONE** (Chunk 25 — `htmlFor`/`id` added to all 3 inputs).
- ~~**E2E smoke test for login→settings→logout**~~: **DONE** (Chunk 26 — 5 tests in login-flow.spec.ts).
- ~~**MessageList infinite render loop**~~: **FIXED** (Chunk 26 — EMPTY_OPTIMISTIC sentinel).
- ~~**Vitest coverage for MessageList**~~: **DONE** (Chunk 27 — 6 tests confirmed passing).
- ~~**Vitest coverage for ConversationList**~~: **DONE** (Chunk 28 — 12 tests, 57 total passing).
- ~~**Vitest coverage for ComposeBox**~~: **DONE** (Chunk 29 — 13 tests, 70 total confirmed passing).
- ~~**Vitest CI workflow**~~: **DONE** (Chunk 30 — ci.yml, runs on every push/PR).
- ~~**Playwright E2E in CI**~~: **DONE** (Chunk 31 — playwright job in ci.yml, commit 6ba206a). Pending CI confirmation.
- Ongoing: run Lighthouse on mbair's live instance (skip here — headless).
- Note: E2E tests (`npm run e2e`) run in headless Chromium (Playwright route
  intercepts, no live FastAPI). Run from `web/frontend/`. Expect ~30s.
- Note: Mobile tests require `npm install` inside packages/mobile/ first.

## 6. Next prompt

```
CONTINUE Phase 9 Chunk 2 — shadcn/ui component migration (partial commit 51550fc already exists).

Read docs/HANDOFF.md in full. This is your state file.

STATE:
  - Chunks 1-31 complete + Phase 9 Chunk 1 (shadcn init, commit 7a3ea7c).
  - Phase 9 Chunk 2 was IN PROGRESS when the previous session timed out (20 min).
  - Doctor committed partial Chunk 2 work as commit 51550fc:
      ComposeBox   → shadcn Button + Textarea + lucide Paperclip/Send  (likely complete)
      ConversationList → shadcn Avatar + AvatarFallback + Badge + cn()  (likely complete)
      Layout       → shadcn Sheet for mobile drawer                     (likely complete)
      LoginPage    → shadcn Input + Button + shadcn color tokens         (likely complete)
      SettingsPage → shadcn Accordion + Button + Input + Textarea + cn() (VERIFY — may be incomplete)

YOUR FIRST TASK — triage 51550fc:
  cd web/frontend
  npm run build 2>&1 | tail -30
  npm test -- --run 2>&1 | tail -20

If build/tests are clean: Chunk 2 is done. Commit HANDOFF update, push, send ntfy.
If there are errors: fix them, then re-run. Common issues to check:
  - SettingsPage.tsx: AccordionSection was removed — verify Accordion components are
    wired correctly with <Accordion>, <AccordionItem>, <AccordionTrigger>, <AccordionContent>.
    Check each section that previously used <AccordionSection title="..."> and replace
    with shadcn Accordion primitives.
  - LoginPage: uses shadcn semantic tokens (bg-card, text-foreground). Verify these
    map correctly through the CSS variable bridge in globals.css.
  - ConversationList tests (ConversationList.test.tsx): Avatar/Badge are now shadcn —
    check that aria queries still work (AvatarFallback renders text content).
  - ComposeBox tests: Button/Textarea are now shadcn — verify aria-label queries still work.

REMAINING Chunk 2 items (check if still needed after build):
  - MessageBubble: shadcn Badge for delivery status (if not yet done)
  - ScrollArea in ConversationList (optional — check if hand-rolled overflow-y-auto suffices)

After Chunk 2 is green, proceed to Chunk 3 (polish + verify):
  - Light theme audit (shadcn defaults dark — verify light mode themes)
  - CSS variable bridge compatibility (globals.css --app-color-* → shadcn tokens)
  - Transition animations
  - Full test suite: npm run build && npm test -- --run && npm run e2e
  - Update HANDOFF.md with results, commit, push.

IMPORTANT: After each chunk is confirmed clean, commit, push, and send ntfy:
  curl -s -d "Phase 9 Chunk 2 complete — shadcn migration verified" ntfy.sh/p9SKpYzY70LlyK1N
```
