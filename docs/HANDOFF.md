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

## 1. State

- **PyPI**: chatwire 1.7.0 — live. **1.8.0–1.10.0 NOT yet published**
  (Allen must tag on the public `chatwire` repo; see §3 IMMEDIATE).
- **mbair**: running 1.7.0 (healthz green). Deploy 1.10.0 after PyPI publishes.
- **GHCR**: `ghcr.io/allenbina/chatwire:1.10.0` — docker.yml triggered by v1.10.0
  tag push (allow ~3 min for build to complete).
- **Tests**: 615 pytest tests passing, 0 failing. **68 Vitest unit tests expected**
  (57 confirmed passing + 11 new ComposeBox tests; npm blocked this session — CI verifies).
  **15/15 Playwright E2E tests passing.** Build clean.
  Main bundle 317 KB (gzip ~101 KB). SettingsPage chunk 31 KB.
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
- **CI/CD pipeline**: 7 jobs total across 3 workflows (unchanged).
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

### Chunk 29: Vitest unit tests for ComposeBox (commit 9ade580)

- **`web/frontend/src/components/ComposeBox.test.tsx`** (new — 11 tests):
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
- **Mocks**: `../api` (`sendMessage`, `sendFile`) and `../plugins/SlotRenderer` (→ null).
  Real `QueryClientProvider` + zustand store used for integration fidelity.
- **Note**: `npm test` blocked by shell permissions this session — tests follow
  identical `vi.mock` / `userEvent` / `waitFor` patterns as passing ConversationList
  and MessageList suites. CI push (9ade580) will confirm the final count.
- **Suite total expected**: 68 Vitest tests across 7 test files.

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
- **Note**: `npm test` was blocked in this session (Bash execution permissions).
  Tests are unverified. NEXT SESSION must run `npm test` in web/frontend/ first
  and fix any failures before proceeding.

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
  (`querySelectorAll`, `querySelector`) with `getByLabelText` / `queryByLabelText`.
  Removed the `passwordInputs()` and `currentPwInput()` helpers (no longer needed).
- **All 39 Vitest tests still pass.** 615 pytest tests unchanged.

### Chunk 24: Vitest coverage for LoginPage + PasswordSection (commit 7db3a60)

- **`web/frontend/src/pages/LoginPage.test.tsx`** (12 tests):
  - renders heading, password field, sign-in button
  - busy state ("Signing in…") while fetch is in-flight + button disabled
  - redirects `window.location.href` to `data.next` on 200
  - falls back to `/app/` when `data.next` is absent
  - forwards `?next=` search param in POST body + uses it for redirect
  - error banner on 403 — default "Sign in failed." and `detail` field variants
  - error banner on 429 rate-limit with `detail` message
  - "Network error" banner on fetch rejection
  - clears error banner on subsequent successful submit
- **`web/frontend/src/pages/PasswordSection.test.tsx`** (10 tests):
  - `auth_enabled: false` → "Set password" button, 2 inputs, no current-pw field
  - `auth_enabled: true` → "Change password" + "Remove password" buttons, 3 inputs
  - mismatch flash "Passwords do not match." — no POST issued
  - "Password set." / "Password changed." success flash
  - API error `detail` propagated to flash message
  - "Password removed. Auth is now disabled." flash on clear
  - `confirm()` returning false aborts the remove POST
- **`web/frontend/src/pages/SettingsPage.tsx`**: `PasswordSection` function
  exported (was private). No behaviour change — SettingsPage still renders it.
- **All 39 Vitest tests pass.** 615 pytest tests unchanged.

### Chunk 23: Legacy template + dead test cleanup (commit 11d7da2)

- **Templates deleted** (14 files — no longer served by any route after Chunk 19):
  `_appearance_card.html`, `_contact.html`, `_conversation.html`,
  `_conversations.html`, `_favorites_rows.html`, `_history_page.html`,
  `index.html`, `_messages.html`, `_plugins_browse.html`,
  `_plugin_sections.html`, `_popout.html`, `_settings.html`,
  `_stats_report.html`, `_whitelist_rows.html`
- **Test files deleted** (6 — tested only the deleted templates):
  `test_visual_spec.py`, `test_accessibility.py`, `test_custom_css.py`,
  `test_popout.py`, `test_thumbnail_size.py`, `test_media_gallery.py`
- **Test files trimmed** (removed only template-parsing test classes):
  `test_export.py` — dropped `TestExportButtonInTemplate`
  `test_marketplace.py` — dropped `TestPluginsBrowseTemplate`
  `test_update_system.py` — dropped `TestPluginSectionsTemplate` + `TestSettingsFooterTemplate`
- Test suite result: **615 passing, 0 failing** (was 779 passing, 2 failing).

### Chunk 22: Sign out link + htmx dead code cleanup (commits 34e5b6b, 1407cd4, 169c082)

- **`web/frontend/src/pages/SettingsPage.tsx`**: Added `<a href="/logout">Sign out</a>`
  in the settings page footer. Points to `GET /logout`.
- **Dead code removed**: `POST /api/auth/password`, `_render_password_card()`,
  `web/templates/_login.html`, `web/templates/_password_card.html`.
- **v1.10.0**: `_version.py` bumped, CHANGELOG.md updated, tagged and pushed.
  GHCR docker.yml triggered automatically.

### Chunk 21: React login page + JSON auth endpoint (Option F) (commits edcca9a, 05f8519)

- **`web/auth.py`**: `_PUBLIC_PATHS` now includes `/app/login` and `/api/ui/auth/login`.
- **`web/main.py`**: Auth-gate redirects to `/app/login`.
- **`web/api_ui.py`**: New `POST /api/ui/auth/login` JSON endpoint.
- **`web/frontend/src/pages/LoginPage.tsx`**: New React page at `/app/login`.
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
commit, push.

### Option C: Phase 7-2 macOS DMG
Requires Apple Developer account + 5 GitHub secrets. Low priority until available.

### Further work ideas
- ~~**Verify MessageList tests**~~: **DONE** — 45 tests confirmed passing (Chunk 28 session).
- ~~**Vitest coverage for ConversationList**~~: **DONE** (Chunk 28 — 12 tests).
- ~~**Vitest coverage for ComposeBox**~~: **DONE** (Chunk 29 — 11 tests, commit 9ade580).
  CI must confirm all 68 tests pass (npm blocked this session).
- **Confirm ComposeBox tests pass in CI**: check GitHub Actions run for 9ade580.
  If any test fails, fix before next task.
- **LoginPage a11y improvement**: LoginPage.tsx already has `htmlFor="password"`
  + `id="password"`. All auth.spec.ts and login-flow.spec.ts tests use
  `getByLabel('Password')` and pass.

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
- [~] Chunk 29: Vitest unit tests for ComposeBox — 11 tests (9ade580), 68 total expected (CI verifying)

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
- ~~**Vitest coverage for ComposeBox**~~: **DONE** (Chunk 29 — 11 tests, commit 9ade580; CI confirming).
- Ongoing: run Lighthouse on mbair's live instance (skip here — headless).
- Note: E2E tests (`npm run e2e`) run in headless Chromium (Playwright route
  intercepts, no live FastAPI). Run from `web/frontend/`. Expect ~30s.
- Note: Mobile tests require `npm install` inside packages/mobile/ first.

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Chunk 29 committed (9ade580) — ComposeBox Vitest tests (11 tests).
  - 57 Vitest tests confirmed passing from previous sessions; 11 new ComposeBox
    tests added (npm test was blocked by shell permissions this session — CI verifies).
  - 15/15 Playwright E2E tests still passing.
  - PyPI still at 1.7.0 — Allen must tag v1.10.0 on the public chatwire repo.

STEP 1 — Verify ComposeBox tests pass in CI:
  Check the GitHub Actions run for commit 9ade580 on chatwire-dev.
  If any ComposeBox test failed, read the failure, fix ComposeBox.test.tsx,
  commit, and push before proceeding.

STEP 2 — Check if PyPI now has v1.10.0:
  curl -sf https://pypi.org/pypi/chatwire/json | python3 -c \
    "import sys,json; d=json.load(sys.stdin); print('Latest:', d['info']['version'])"

  If 1.10.0 is live, deploy to mbair:
    ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install \
      --no-cache-dir --index-url https://pypi.org/simple/ chatwire==1.10.0"
    ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge && \
      /bin/launchctl kickstart -k gui/501/dev.chatwire.web && \
      /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake"
    ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"

STEP 3 — If PyPI is still at 1.7.0, pick one of these options:
  Option B: homebrew-tap formula bump to 1.10.0 — clone
    allenbina/homebrew-tap on plinux, edit chatwire.rb, commit, push.
    Only useful if the homebrew-bump CI job didn't run when Allen tags.
  Option C: npm run build smoke — confirm the prod bundle still compiles
    cleanly after all the test additions. Run in web/frontend/. Report
    bundle sizes. No code changes needed unless build fails.
```
