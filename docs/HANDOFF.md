# Handoff — Phase 82: useSounds Vitest tests

> Phase 82 session shipped (2026-05-13, commit ad289b4).
> 1409 pytest / 391 Vitest / 29 mobile jest — all green.
> mbair running v1.14.0 (git+ssh, Phase 73 code, healthy). No code change — no redeploy needed.

## §1 Current state

- **mbair**: commit e45cdf4 (Phase 73) deployed and healthy (`/healthz` → ok, v1.14.0).
- **chatwire-theme-rosepine**: installed on mbair from git+ssh;
  `GET /api/ui/plugin-themes` returns all 3 variants.
- **chatwire-plugins registry**: 9 plugins live on GitHub (`allenbina/chatwire-plugins`).
- **Tests**: 1409 pytest / 391 Vitest / 29 mobile jest — all green.
- **PyPI**: v1.14.0 (plugins not yet on PyPI).
- **Public repo (allenbina/chatwire)**: synced through Phase 77 (commit 21e947a, 2026-05-13).
  Phases 78–82 are test-only — public sync deferred (no user-facing change).

## §2 What shipped in Phase 82 (2026-05-13)

### test: useSounds — 19 Vitest tests for audio playback utilities (#82)

Adds `web/frontend/src/hooks/useSounds.test.ts`. No production code changed.

**playSentSound (9 tests):**
- Silent when `document.hidden` or sent mode is `'none'`
- Creates `sentAudio` with `/static/sounds/sent.wav` (default) or `/api/ui/sounds/custom-sent` (custom)
- Volume set to 0.4; `currentTime` reset to 0 before each `play()`
- Audio element reused when URL unchanged; new element created after `configureSounds`
- `play()` rejection caught silently (autoplay-blocked path)

**playReceivedSound (8 tests):**
- Silent when `document.hidden` or received mode is `'none'`
- Creates `receivedAudio` with `/static/sounds/received.wav` (default) or custom URL
- Volume set to 0.5; `currentTime` reset to 0 before each `play()`
- Audio element reused / recreated after `configureSounds` mirrors sent behaviour

**configureSounds (2 tests):**
- Both modes `'none'` → zero Audio elements created
- Nulls cached elements; subsequent play reinitialises both `sentAudio` + `receivedAudio`

Vitest: 372 → 391 (+19). All 1409 pytest + 29 mobile jest still green.

## §2 What shipped in Phase 81 (2026-05-13)

### test: hooks — 40 Vitest tests for useOnline, usePinnedSettings, useSSE (#81)

Adds three new hook test suites. No production code changed; no frontend rebuild needed.
Vitest: 332 → 372 (+40). All 1409 pytest + 29 mobile jest still green.

## §2 What shipped in earlier phases

(See git history for Phases 62–80 details.)

## §3 Open bugs

None.

## §4 Follow-ups (Phase 83+ candidates)

**Edited messages — history popover** (research needed):
- Blocker: mbair is macOS 12 — no `date_edited` column. Needs macOS 13+ hardware
  or a chat.db snapshot. Once schema confirmed, add `_fetch_edit_history()` in
  `web/main.py` and wire frontend popover.

**PyPI publishing** (needs `TWINE_TOKEN` or `~/.pypirc`):
- Publish `chatwire-theme-rosepine`, `chatwire-mqtt`, `chatwire-ha`, `chatwire-xmpp`.
  Build: `python3 -m build <plugin-dir>`
  Upload: `TWINE_TOKEN=<token> python3 -m twine upload --non-interactive <dist>/*`

**Untested web frontend components**:
- `SettingsPage.tsx` — complex; skip or mock heavily
- `ChatPage.tsx` — complex; skip or mock heavily
- `AutomationsDslMode.test.tsx` already exists — check coverage gaps
- `plugins/PluginFrame.tsx`, `plugins/SlotRenderer.tsx`, `plugins/StatsWidget.tsx`
- `pages/PopoutPage.tsx`

**Public repo sync** (deferred from Phases 78–82 — test-only changes):
- When next code change ships, sync allenbina/chatwire including Phase 78–82 commits.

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

### useSounds test patterns (added Phase 82)

- `MockAudio` class captures all constructed instances in a static array; cleared
  in `beforeEach`. Constructor sets `this.src = new URL(url, location.href).href`
  to match browser absolute-URL behaviour used in `ensureLoaded` comparisons.
- `globalThis.Audio = MockAudio as unknown as typeof Audio` in `beforeEach`.
- **Critical**: `ensureLoaded()` eagerly initialises **both** `sentAudio` and
  `receivedAudio` in a single call. After any first `play*()` call, `instances`
  has 2 elements: `instances[0]=sentAudio`, `instances[1]=receivedAudio`.
- `document.hidden` overridden via `Object.defineProperty` with `configurable:true`.
- `configureSounds({ sent: 'default', received: 'default' })` in `beforeEach`
  resets module-level config and nulls both cached audio references.

### useSSE test patterns (added Phase 81)

- `MockEventSource` class captures all constructed instances in a static array; cleared
  in `beforeEach`. Exposes `simulateMessage(data)` and `simulateError()` helpers.
- `vi.useFakeTimers()` / `vi.useRealTimers()` for reconnect timer control.
- Set `globalThis.EventSource = MockEventSource` in `beforeEach`.
- `enabled` transitions tested by passing prop to `renderHook` and calling `rerender`.
- `onEvent` ref tests: use `renderHook` with `initialProps` + `rerender` to swap callback.

### useOnline test patterns (added Phase 81)

- `navigator.onLine` is read-only in jsdom; override via
  `Object.defineProperty(navigator, 'onLine', { get: () => value, configurable: true })`.
- Fire events via `window.dispatchEvent(new Event('offline'))` / `new Event('online')`.
- Wrap dispatches in `act()` to flush React state updates.

### usePinnedSettings test patterns (added Phase 81)

- `localStorage.clear()` in `beforeEach` ensures isolation between tests.
- Pre-populate localStorage with `localStorage.setItem(LS_KEY, JSON.stringify([...]))`.
- Test invalid/non-array/null JSON to exercise the `load()` catch branch.
- `PINNABLE_LABELS` is a named export — import and assert values directly.

### api.test.ts patterns (added Phase 80)

- No component rendering needed — import functions directly from `./api`.
- `window.location` mock: `Object.defineProperty(window, 'location', ...)` in `beforeEach`
  to intercept `window.location.href` assignments (jsdom blocks direct assignment).
- `vi.stubGlobal('fetch', vi.fn().mockResolvedValue({...}))` for all fetch-based tests.
  Restore via `vi.restoreAllMocks()` in `afterEach`.
- For `sendFile`: pass a real `File` object; assert `FormData.get('handle')` /
  `FormData.get('guid')` / `FormData.get('file')`.
- For URL param assertions: capture `fetchMock.mock.calls[0][0]` as a string and use
  `.toContain('param=value')` — avoids URL encoding surprises.
- For POST body assertions: `JSON.parse(fetchMock.mock.calls[0][1].body)`.

### LogsPage test patterns (added Phase 79)

- **Virtualizer mock**: `vi.mock('@tanstack/react-virtual', ...)` returns all `count` items
  as virtual items with estimated size. jsdom has no layout engine (clientHeight=0) so the
  real virtualizer would render nothing; this mock ensures entries appear in the DOM.
- **Layout mock**: `vi.mock('../components/Layout', ...)` renders children directly. Avoids
  Layout's sidebar fetches and `act()` warnings from uncontrolled state updates.
- **EventSource mock**: `globalThis.EventSource = MockEventSource` captures the latest
  instance in `lastEs`. Tests call `lastEs?.onopen?.()`, `lastEs?.onmessage?.(ev)`, etc.
  Wrap in `act()` to flush React state updates synchronously.

### ExportDropdown test patterns (added Phase 78)

- No mocks needed — component only uses React state + DOM events.
- Outside-click test: `fireEvent.mouseDown(document.body)`.
- Link `href` assertions: use `.toContain()` (jsdom resolves relative hrefs to absolute).

### Mobile jest-expo setup (added Phase 77)

**Running mobile tests:**
```
npm --prefix packages/mobile test
```

**Key patterns:**
- `useAppState` mocked with `var mockClient` (not `const`) to avoid TDZ issues.
- `useServerEvents` stubbed as a no-op.
- `ActionSheetIOS.showActionSheetWithOptions` needs `.mockImplementation(jest.fn())`.
- `Platform.OS` set via `Object.defineProperty`.
- testIDs on `MessageListScreen`: `loading-indicator`, `loading-older`, `message-list`.

### UpdateBanner test setup (added Phase 76)

- Wrap in `QueryClientProvider` with `retry: false`.
- Mock `globalThis.fetch` for `/healthz` and GitHub API.
- `navigator.serviceWorker` mock: `afterEach` restores to no-op stub (not `undefined`).

### ComposeBox lockout states (updated Phase 73)

Three mutually-exclusive compose area states:
1. `isLockedOut` (step >= 4): `LockoutFooterNote`
2. `isCoolingDown` (step 1-3): `CooldownBanner`
3. Normal: textarea + send button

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

STATE: Phase 82 shipped (useSounds — 19 Vitest tests for audio playback utilities).
1409 pytest / 391 Vitest / 29 mobile jest — all green.
mbair running v1.14.0 (git+ssh, Phase 73 code, healthy). No redeploy needed.
Public repo allenbina/chatwire: synced through Phase 77 (commit 21e947a).
Phases 78–82 were test-only — sync public repo when next code change ships.

Key blockers:
  - Edit history popover (#59 follow-up): mbair is macOS 12 — no date_edited column.
    Needs macOS 13+ hardware or a chat.db snapshot. Cannot verify schema headless.
  - PyPI plugin publishing: requires TWINE_TOKEN env var or ~/.pypirc with API token.
    chatwire-theme-rosepine, chatwire-mqtt, chatwire-ha, chatwire-xmpp not on PyPI.
    Marketplace Install button will fail at pip until published.

Good next candidates (no blockers):
  - plugins/PluginFrame.tsx or SlotRenderer.tsx — plugin slot rendering tests
  - pages/PopoutPage.tsx — popout window tests
  - Any §4 item that fits in one session.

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
  curl -s -d "Phase 82 complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

Public repo sync (when next code change ships):
  rsync -a --checksum --exclude='dist/' --exclude='node_modules/' --exclude='__pycache__/' --exclude='.git/' --exclude='*.pyc' --exclude='*.egg-info/' /home/mediafront/git/chatwire-dev/ /tmp/chatwire-public/
  git -C /tmp/chatwire-public checkout -- .gitignore
  git -C /tmp/chatwire-public add -A && git -C /tmp/chatwire-public commit -m "..." && git -C /tmp/chatwire-public push origin main

NOTE: Run pytest as: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
NOTE: npm test command works — use: npm --prefix /home/mediafront/git/chatwire-dev/web/frontend test -- --run
NOTE: Mobile jest: npm --prefix /home/mediafront/git/chatwire-dev/packages/mobile test
NOTE: All 1409 pytest tests pass. 391 Vitest tests pass. 29 mobile jest pass.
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
NOTE: LogsPage test patterns — virtualizer mock: vi.mock('@tanstack/react-virtual') returns
  all items. Layout mock: vi.mock('../components/Layout') renders children directly.
  EventSource mock: globalThis.EventSource = MockEventSource, captures lastEs instance.
  Wrap SSE callbacks in act(). Export: spy document.createElement('a') + mock URL methods.
NOTE: api.test.ts patterns — no component rendering. window.location mocked via
  Object.defineProperty in beforeEach. vi.stubGlobal('fetch', vi.fn().mockResolvedValue(...))
  for fetch mocks. URL param assertions: fetchMock.mock.calls[0][0].toContain('param=val').
  POST body assertions: JSON.parse(fetchMock.mock.calls[0][1].body). FormData assertions:
  fd.get('handle') / fd.get('guid') / fd.get('file').
NOTE: useSSE test patterns — MockEventSource class with static instances array + helpers
  simulateMessage(data) and simulateError(). vi.useFakeTimers() for reconnect timer control.
  Set globalThis.EventSource = MockEventSource in beforeEach. enabled transitions tested
  via renderHook initialProps + rerender.
NOTE: useOnline test patterns — navigator.onLine override via Object.defineProperty with
  configurable:true. Fire events via window.dispatchEvent(new Event('offline'|'online')).
  Wrap dispatches in act().
NOTE: usePinnedSettings test patterns — localStorage.clear() in beforeEach for isolation.
  PINNABLE_LABELS is a named export; LS_KEY = 'chatwire-pinned-settings'. Test invalid/
  non-array/null JSON to exercise load() catch branch.
NOTE: useSounds test patterns — MockAudio class with static instances array; constructor
  sets this.src = new URL(url, location.href).href to match browser absolute-URL behaviour.
  globalThis.Audio = MockAudio in beforeEach. CRITICAL: ensureLoaded() creates BOTH
  sentAudio and receivedAudio — instances[0]=sentAudio, instances[1]=receivedAudio after
  any first play* call. configureSounds() in beforeEach resets config and nulls cache.
  document.hidden via Object.defineProperty. play() rejection: set rejecting mock on
  instance.play, call play function again, await Promise.resolve() to drain microtask.
```
