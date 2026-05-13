# Handoff — Phase 78: ExportDropdown Vitest tests

> Phase 78 session shipped (2026-05-13, commit 13fcf09).
> 1409 pytest / 271 Vitest / 29 mobile jest — all green.
> mbair running v1.14.0 (git+ssh, Phase 73 code, healthy). No code change — no redeploy needed.

## §1 Current state

- **mbair**: commit e45cdf4 (Phase 73) deployed and healthy (`/healthz` → ok, v1.14.0).
- **chatwire-theme-rosepine**: installed on mbair from git+ssh;
  `GET /api/ui/plugin-themes` returns all 3 variants.
- **chatwire-plugins registry**: 9 plugins live on GitHub (`allenbina/chatwire-plugins`).
- **Tests**: 1409 pytest / 271 Vitest / 29 mobile jest — all green.
- **PyPI**: v1.14.0 (plugins not yet on PyPI).
- **Public repo (allenbina/chatwire)**: synced through Phase 77 (commit 21e947a, 2026-05-13).
  Phase 78 is test-only — public sync deferred (no user-facing change).

## §2 What shipped in Phase 78 (2026-05-13)

### test: ExportDropdown — 21 Vitest tests for export dropdown menu (#78)

Adds `web/frontend/src/components/ExportDropdown.test.tsx` with 21 tests.
No production code changed; no frontend rebuild needed.

**Coverage:**
- Button renders with correct aria attributes (aria-haspopup=menu, aria-expanded=false initially)
- Menu not visible on initial render
- Clicking button opens/closes menu (toggle); aria-expanded tracks state
- All four export menu items visible when open (JSON, TXT, CSV, Photos ZIP)
- 1:1 chat: links use `handle=` query param (URL-encoded)
- Group chat: links use `chat=` query param (URL-encoded)
- JSON/TXT/CSV links include correct `&format=` suffix
- Photos link targets `/api/export/photos`
- All menu items have `download` attribute
- Clicking a menu item closes the menu
- `mousedown` outside the dropdown closes the menu
- `mousedown` inside the dropdown does NOT close the menu

Vitest: 250 → 271 (+21). All 1409 pytest + 29 mobile jest still green.

## §2 What shipped in Phase 77 (2026-05-13)

### test: mobile MessageListScreen + SettingsScreen jest-expo tests (#77)

Sets up the mobile jest-expo test environment (was previously unrunnable
due to missing deps and version mismatches), then adds two new test suites
and fixes a pre-existing bug in ConversationListScreen.

**Package setup** (`packages/mobile/package.json` + `package-lock.json`)
- `workspace:*` → `file:../shared` (npm-compatible local dep, no pnpm needed)
- Fix non-existent versions: `react@18.3.2` → `18.3.1`, `expo-image@~2.2.2` →
  `~2.2.1`, `expo-task-manager@~12.1.0` → `~12.0.6`
- Upgrade `react` + `react-test-renderer` to `19.0.0` (react-native 0.79 requires `^19`)
- Add `babel-plugin-module-resolver` + `react-test-renderer` devDeps
- Commit `package-lock.json` for reproducible installs

**MessageListScreen.tsx** — added `testID` props:
- `testID="loading-indicator"` on initial ActivityIndicator
- `testID="loading-older"` on back-pagination View
- `testID="message-list"` on FlatList

**MessageListScreen.test.tsx — 8 new tests**
- Renders without crashing
- Shows `loading-indicator` before messages load
- Calls `getMessages` on mount with handle + isGroup params
- Renders messages after load
- Shows `loading-older` indicator during back-pagination
- Calls `getOlderMessages` when list reaches end (`has_more=true`)
- Long-press on iOS delegates to `ActionSheetIOS` (spy with mock impl)
- Long-press on Android delegates to `Alert`

**SettingsScreen.test.tsx — 8 new tests**
- Renders without crashing
- Displays server URL from AppState
- Shows `'—'` placeholder when serverUrl is empty
- Renders haptic feedback toggle label
- Renders app version row (1.0.0)
- Renders platform row (Expo / React Native)
- Disconnect row calls `Alert.alert`
- Confirming disconnect calls `AsyncStorage.multiRemove` + navigates to ServerConfig

**ConversationListScreen.test.tsx** — fixed pre-existing failing test
- Mocked `AppStateContext` to provide client immediately; fixes the
  `shows conversation after loading` test which was stuck on
  `ActivityIndicator` (client=null caused `load()` to early-return)

Mobile jest: 13 → 29 (+16). All 1409 pytest + 250 Vitest still green.
Public repo (allenbina/chatwire) synced — commit 21e947a.

## §2 What shipped in Phase 76 (2026-05-13)

### test: UpdateBanner — 16 Vitest tests for release + SW update banners (#76)

Adds `web/frontend/src/components/UpdateBanner.test.tsx` with 16 tests.
Vitest: 234 → 250 (+16). All 1409 pytest pass.
Public repo synced — commit b1ed9c8.

## §2 What shipped in earlier phases

(See git history for Phases 62–75 details.)

## §3 Open bugs

None.

## §4 Follow-ups (Phase 79+ candidates)

**Edited messages — history popover** (research needed):
- Blocker: mbair is macOS 12 — no `date_edited` column. Needs macOS 13+ hardware
  or a chat.db snapshot. Once schema confirmed, add `_fetch_edit_history()` in
  `web/main.py` and wire frontend popover.

**PyPI publishing** (needs `TWINE_TOKEN` or `~/.pypirc`):
- Publish `chatwire-theme-rosepine`, `chatwire-mqtt`, `chatwire-ha`, `chatwire-xmpp`.
  Build: `python3 -m build <plugin-dir>`
  Upload: `TWINE_TOKEN=<token> python3 -m twine upload --non-interactive <dist>/*`

**Untested web frontend components**:
- `LogsPage.tsx` — SSE + virtualizer + filters; no test yet (good next target)
- `ChatPage.tsx` — complex; skip or mock heavily
- `SettingsPage.tsx` — complex; skip or mock heavily

**Public repo sync** (deferred from Phase 78 — test-only change):
- When next code change ships, sync allenbina/chatwire including Phase 78 commit.

**Other features**:
- #41 Demo app on chatwire.app
- #14 Theme plugin registration (registry done; PyPI publish is the remaining blocker)
- #24 Discord server
- #21, #22 Documentation (CHANGELOG and README are current)
- #1 Mac DMG, #2 Custom marketplaces

**Infrastructure**:
- Set up plinux-local test env (chat.db snapshot, separate port)

**Shared libraries for plugins** (post-RC):
- Expose Motion (Framer Motion) on `window.__chatwire` so plugins can use
  animations without bundling their own copy. (Note: framer-motion is not
  currently a dependency — would need to be added first.)

**Visual QA** (requires interactive mbair session):
- Schedule trigger: confirm "Schedule (cron)" option in dropdown + cron input
  + syntax hint render correctly.
- Automations UI — confirm on_send trigger dropdown + To handles / Not to handles
  conditions render correctly in the rule editor dialog.
- Automations UI — confirm DSL mode toggle, reorder ↑/↓ buttons, data exposure
  modal all render correctly in light + dark themes.
- "edited" badge — visible only when macOS 13+ user has edited a message.
- Per-theme custom CSS editor, theme skin ZIP buttons, theme picker with Rose Pine schemes
- Hover action bar, tapback tooltips, mark-all-read icon (Phase 33)
- Reminder contacts picker (Phase 39)
- Hiatus sidebar indicator + End button + countdown (Phases 40–42), SettingsPage countdown (Phase 43)
- Pinnable settings pin icons + sidebar toggle buttons (Phase 44)
- iOS reply ghost bubble sender-name logic (Phase 69) — verify group-vs-1:1 rendering
- Accordion animation (Phase 46)
- Theme picker refresh after install/uninstall (Phase 47)
- HEIC img_cache warmer behavior (Phase 49)
- LockoutTopBanner (Phase 71) — verify it renders correctly on Settings/Plugins/Logs pages.
- CooldownBanner TriangleAlert icon (Phase 71) — verify icon renders in compose area.
- ComposeBox LockoutFooterNote (Phase 73) — verify footer note renders at step 4+ in chat view.
- ChatPage header visibility during lockout (Phase 73) — verify header stays visible.

## §5 Architecture notes

### ExportDropdown test patterns (added Phase 78)

- No mocks needed — component only uses React state + DOM events.
- Outside-click test: `fireEvent.mouseDown(document.body)` triggers the
  `document.addEventListener('mousedown', handler)` cleanup path.
- Inside-click test: `fireEvent.mouseDown(menu)` stays within `ref.current`,
  so the handler short-circuits and the menu stays open.
- Link `href` assertions use `.closest('a')?.href` — jsdom resolves relative
  hrefs to `http://localhost/api/...` so check with `.toContain()` not `.toBe()`.

### Mobile jest-expo setup (added Phase 77)

**Running mobile tests:**
```
cd packages/mobile && npm test
```
Or from repo root:
```
npm --prefix packages/mobile test
```

**Key patterns:**
- `useAppState` is mocked at the module level using `jest.mock('../state/AppStateContext', ...)`
  with `var mockClient = {...}` (not `const`) to avoid temporal-dead-zone issues with
  jest.mock hoisting.
- `useServerEvents` is stubbed as a no-op so tests don't open real SSE connections.
- `ComposeBox` and `MessageBubble` are mocked to keep render trees lightweight.
- `ActionSheetIOS.showActionSheetWithOptions` needs `.mockImplementation(jest.fn())`
  to prevent `ActionSheetManager doesn't exist` invariant in test env.
- `Platform.OS` can be set via `Object.defineProperty(Platform, 'OS', { value: ... })`
  to test platform-specific branches.
- testIDs added to `MessageListScreen`: `loading-indicator`, `loading-older`, `message-list`.

**Version notes:**
- react-native 0.79.x requires react@^19 — use 19.0.0 + react-test-renderer@19.0.0
- `workspace:*` protocol requires pnpm; changed to `file:../shared` for npm compat

### UpdateBanner test setup (added Phase 76)

Key pattern for testing `UpdateBanner`:
- Wrap in `QueryClientProvider` with `retry: false`.
- Mock `globalThis.fetch` to return controlled `/healthz` and GitHub API responses.
- For SW update tests: `Object.defineProperty(navigator, 'serviceWorker', ...)` with
  a manual event-listener Map; `afterEach` restores it to a no-op stub (not `undefined`)
  so the component's `useEffect` cleanup function doesn't throw during unmount.

### ComposeBox lockout states (updated Phase 73)

Three mutually-exclusive compose area states:
1. `isLockedOut` (step >= 4): `LockoutFooterNote` — step 4-5 shows "cooling down", step 6 shows "permanently locked"
2. `isCoolingDown` (step 1-3): `CooldownBanner` — live countdown, "broadcast pattern" messaging
3. Normal: textarea + send button

`LockoutFooterNote` has `data-testid="lockout-footer-note"`.

### ChatPage lockout layout (updated Phase 73)

When `isLockedOut && fuseStatus`:
- Renders: `ConversationHeader` + `LockoutOverlay` (flex-1 message area) + `ComposeBox` (footer note) + `ContactInfoSheet`
- Previously: replaced entire ActiveConversation with only `LockoutOverlay`
- This ensures the conversation header and footer guidance remain visible.

### Deploy pipeline (updated 2026-05-12)

- `dist/` is committed to git — no separate scp step.
- Deploy: `pip install --no-cache-dir --force-reinstall --no-deps 'chatwire @ git+ssh://git@github.com-chatwire/allenbina/chatwire-dev.git@main'`
- Restart: `/bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.bridge`
- Health: `/usr/bin/curl -sf localhost:8723/healthz`

### Frontend build

- After any frontend code change: `npm --prefix /home/mediafront/git/chatwire-dev/web/frontend run build`
- Commit the updated `dist/` with the source changes.

## §6 Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

git pull first — there may be commits from an interactive session.

STATE: Phase 78 shipped (ExportDropdown — 21 Vitest tests).
1409 pytest / 271 Vitest / 29 mobile jest — all green.
mbair running v1.14.0 (git+ssh, Phase 73 code, healthy). No redeploy needed.
Public repo allenbina/chatwire: synced through Phase 77 (commit 21e947a).
Phase 78 was test-only — sync public repo when next code change ships.

Key blockers:
  - Edit history popover (#59 follow-up): mbair is macOS 12 — no date_edited column.
    Needs macOS 13+ hardware or a chat.db snapshot. Cannot verify schema headless.
  - PyPI plugin publishing: requires TWINE_TOKEN env var or ~/.pypirc with API token.
    chatwire-theme-rosepine, chatwire-mqtt, chatwire-ha, chatwire-xmpp not on PyPI.
    Marketplace Install button will fail at pip until published.

Good next candidates (no blockers):
  - LogsPage.tsx — no test yet; has SSE + virtualizer + filters. Good coverage target.
  - Any other untested web component in web/frontend/src/.
  - #41 Demo app on chatwire.app
  - Any other §4 item that fits in one session.

VISUAL QA NOTE: LockoutTopBanner, CooldownBanner icon, LockoutFooterNote,
ChatPage header during lockout, and all prior items — require interactive mbair session.

Run: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
Run: npm --prefix /home/mediafront/git/chatwire-dev/web/frontend test -- --run
Run: npm --prefix /home/mediafront/git/chatwire-dev/packages/mobile test
After frontend changes: npm --prefix /home/mediafront/git/chatwire-dev/web/frontend run build
Commit dist/ with source changes.
All tests must pass before committing.

DEPLOY (only needed if code changed):
  ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir --force-reinstall --no-deps 'chatwire @ git+ssh://git@github.com-chatwire/allenbina/chatwire-dev.git@main'"
  ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.bridge"
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"

After work — commit, push, deploy (if code changed), sync public repo, and notify:
  curl -s -d "Phase 78 complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

Public repo sync (when next code change ships):
  rsync -a --checksum --exclude='dist/' --exclude='node_modules/' --exclude='__pycache__/' --exclude='.git/' --exclude='*.pyc' --exclude='*.egg-info/' /home/mediafront/git/chatwire-dev/ /tmp/chatwire-public/
  git -C /tmp/chatwire-public checkout -- .gitignore
  git -C /tmp/chatwire-public add -A && git -C /tmp/chatwire-public commit -m "..." && git -C /tmp/chatwire-public push origin main

NOTE: Run pytest as: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
NOTE: npm test command works — use: npm --prefix /home/mediafront/git/chatwire-dev/web/frontend test -- --run
NOTE: Mobile jest: npm --prefix /home/mediafront/git/chatwire-dev/packages/mobile test
NOTE: All 1409 pytest tests pass. 271 Vitest tests pass. 29 mobile jest pass.
NOTE: Tests mirror web/main.py helpers locally (never import web.main directly —
  module-level side-effects and Python-3.10+ annotation syntax breaks on Python 3.8).
NOTE: mbair is macOS 12.7.6 — date_edited column does not exist in chat.db there.
  Edit history feature verification requires macOS 13+ hardware or a DB snapshot.
NOTE: Python 3.8 on plinux — use nested with statements (not parenthesized form)
  in test files. No walrus operator (:=), no match statements.
NOTE: Use asyncio.run() in new test files (not asyncio.get_event_loop().run_until_complete).
NOTE: When testing components that mock navigator.serviceWorker, set afterEach to
  restore it to a no-op stub (not undefined) so component cleanup doesn't throw.
NOTE: Mobile jest uses react@19 + react-test-renderer@19 (react-native 0.79 requires ^19).
  Mobile jest mocks: use var (not const) for objects referenced in jest.mock factories
  to avoid temporal-dead-zone issues with hoisting.
NOTE: ExportDropdown test pattern — outside-click: fireEvent.mouseDown(document.body).
  Link href assertions: use .toContain() not .toBe() since jsdom resolves relative hrefs.
```
