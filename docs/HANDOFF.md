# Handoff — Phase 84: StatsWidget Vitest tests

> Phase 84 session shipped (2026-05-13, commit edab0f1).
> 1409 pytest / 447 Vitest / 29 mobile jest — all green.
> mbair running v1.14.0 (git+ssh, Phase 73 code, healthy). No code change — no redeploy needed.

## §1 Current state

- **mbair**: commit e45cdf4 (Phase 73) deployed and healthy (`/healthz` → ok, v1.14.0).
- **chatwire-theme-rosepine**: installed on mbair from git+ssh;
  `GET /api/ui/plugin-themes` returns all 3 variants.
- **chatwire-plugins registry**: 9 plugins live on GitHub (`allenbina/chatwire-plugins`).
- **Tests**: 1409 pytest / 447 Vitest / 29 mobile jest — all green.
- **PyPI**: v1.14.0 (plugins not yet on PyPI).
- **Public repo (allenbina/chatwire)**: synced through Phase 77 (commit 21e947a, 2026-05-13).
  Phases 78–84 are test-only — public sync deferred (no user-facing change).

## §2 What shipped in Phase 84 (2026-05-13)

### test: StatsWidget — 21 Vitest tests for stats sidebar panel (#84)

Adds `web/frontend/src/plugins/StatsWidget.test.tsx`. No production code changed.

**Tests cover:**
- Returns null while loading (never-resolving fetch)
- Returns null on API error (non-ok response)
- Returns null when enabled is false
- Renders panel with role="complementary" + aria-label when enabled
- Shows "Stats" heading
- Date range label mapping: 30d → "Last 30 days", 90d, 365d, all + raw fallback for unknowns
- Total message count display
- Sent count (↑) and received count (↓)
- Progress bar renders when total > 0; aria-label includes percentage + correct width style
- Progress bar omitted when total is 0
- Top 3 contacts rendered in order with correct counts
- top_contacts clipped to 3 even when more are provided
- Contacts section omitted when top_contacts is empty or absent
- sent_total / received_total default to 0 when absent from response
- Fetch called with `/api/ui/stats` and `credentials: same-origin`

Vitest: 426 → 447 (+21). All 1409 pytest + 29 mobile jest still green.

## §2 What shipped in Phase 83 (2026-05-13)

### test: SlotRenderer + PluginFrame — 35 Vitest tests for plugin slot rendering (#83)

Adds `web/frontend/src/plugins/SlotRenderer.test.tsx` and
`web/frontend/src/plugins/PluginFrame.test.tsx`. No production code changed.

**SlotRenderer.test.tsx (16 tests):**
- Returns null for empty slot (no DOM footprint)
- Renders core/official/default-tier components directly in the React tree
- Forwards extra SlotRenderer props; merges registration props
- Routes ui/notify-tier plugins with a src URL to PluginFrame (sandboxed)
- Falls back to direct render for ui/notify without a src URL
- PluginFrame receives correct pluginKey, src, slot, and slotProps
- Multiple registrations rendered in registration order
- PluginErrorBoundary catches crashes, shows "Plugin error: key" alert
- Crashing plugin does not prevent sibling registrations from rendering

**PluginFrame.test.tsx (19 tests):**
- Renders iframe with sandbox="allow-scripts", correct title and aria-label
- srcDoc embeds the plugin script src URL
- onLoad sends slot-render (with slot + slotProps) and theme-changed messages
- Handles default empty slotProps
- get-theme message triggers a theme-changed reply
- register-css injects `<style>` into document.head with data attributes
- register-css same key replaces textContent (no duplicate elements)
- Ignores register-css with non-string key or css values
- Unknown message type silently ignored; message from wrong source ignored
- Message with no type field ignored
- Injected `<style>` removed from DOM on unmount
- Window message listener cleaned up on unmount

Vitest: 391 → 426 (+35). All 1409 pytest + 29 mobile jest still green.

## §2 What shipped in Phase 82 (2026-05-13)

### test: useSounds — 19 Vitest tests for audio playback utilities (#82)

Adds `web/frontend/src/hooks/useSounds.test.ts`. No production code changed.
Vitest: 372 → 391 (+19). All 1409 pytest + 29 mobile jest still green.

## §2 What shipped in earlier phases

(See git history for Phases 62–81 details.)

## §3 Open bugs

None.

## §4 Follow-ups (Phase 84+ candidates)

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
- `pages/PopoutPage.tsx` — needs MemoryRouter + SSE mock + store setup

**Public repo sync** (deferred from Phases 78–84 — test-only changes):
- When next code change ships, sync allenbina/chatwire including Phase 78–84 commits.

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

### StatsWidget test patterns (added Phase 84)

- Wrap in `QueryClientProvider` with `retry: false` — same pattern as `UpdateBanner`.
- `vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok, json: async () => data }))` for all
  fetch-based tests. Restore via `vi.restoreAllMocks()` in `afterEach`.
- **Loading state**: pass a never-resolving `new Promise(() => {})` as the fetch mock return.
  The component returns null immediately (before any await), so `container.firstChild` is null.
- **Null checks** (`enabled: false`, error): use `await new Promise((r) => setTimeout(r, 50))`
  to let react-query settle, then assert `container.firstChild` is null.
- **Rendered assertions**: use `waitFor` since react-query state updates are async.
- **Progress bar**: assert `screen.getByLabelText(/% sent/)` for presence; check
  `(bar as HTMLElement).style.width` for the computed percentage.
- **Date range labels**: iterate `cases` array with a `for...of` loop, not `it.each`,
  to avoid template literal issues in Vitest test names.

### PluginFrame test patterns (added Phase 83)

- jsdom 25 gives `iframe.contentWindow` a real Window object — `vi.spyOn(cw, 'postMessage')`
  works directly. If `contentWindow` is null, fall back to `Object.defineProperty` with a
  `{ postMessage: vi.fn() }` fake window (the helper `getIframeWithSpy()` handles both).
- Message source check: `event.source !== iframeRef.current.contentWindow`. Dispatch with
  `new MessageEvent('message', { source: iframe.contentWindow as MessageEventSource, data })`.
  Wrapping dispatch in `act()` flushes any React state updates.
- `register-css` creates a `<style data-plugin-key="..." data-plugin-css-key="...">` in
  `document.head`. Use `document.querySelector('style[data-plugin-key="..."]')` to assert.
- `beforeEach` removes leftover style elements from previous tests (safety net, since
  cleanup/unmount also handles this).
- `fireEvent.load(iframe)` triggers the React `onLoad` handler to fire `handleLoad`.

### SlotRenderer test patterns (added Phase 83)

- Mock `./PluginFrame` with a div that exposes props as data attributes:
  `data-plugin-key`, `data-src`, `data-slot`, `data-slot-props` (JSON-stringified).
- Mock trusted components with `makeComp(testId)` that renders `data-props` as JSON.
- Error boundary: `vi.spyOn(console, 'error').mockImplementation(() => {})` suppresses
  React's caught-error logging. The boundary renders `role="alert"` with `textContent`
  containing the plugin key.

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

STATE: Phase 84 shipped (StatsWidget — 21 Vitest tests for stats sidebar panel).
1409 pytest / 447 Vitest / 29 mobile jest — all green.
mbair running v1.14.0 (git+ssh, Phase 73 code, healthy). No redeploy needed.
Public repo allenbina/chatwire: synced through Phase 77 (commit 21e947a).
Phases 78–84 were test-only — sync public repo when next code change ships.

Key blockers:
  - Edit history popover (#59 follow-up): mbair is macOS 12 — no date_edited column.
    Needs macOS 13+ hardware or a chat.db snapshot. Cannot verify schema headless.
  - PyPI plugin publishing: requires TWINE_TOKEN env var or ~/.pypirc with API token.
    chatwire-theme-rosepine, chatwire-mqtt, chatwire-ha, chatwire-xmpp not on PyPI.
    Marketplace Install button will fail at pip until published.

Good next candidates (no blockers):
  - pages/PopoutPage.tsx — popout window tests (needs MemoryRouter + SSE mock + store setup)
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
  curl -s -d "Phase 84 complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

Public repo sync (when next code change ships):
  rsync -a --checksum --exclude='dist/' --exclude='node_modules/' --exclude='__pycache__/' --exclude='.git/' --exclude='*.pyc' --exclude='*.egg-info/' /home/mediafront/git/chatwire-dev/ /tmp/chatwire-public/
  git -C /tmp/chatwire-public checkout -- .gitignore
  git -C /tmp/chatwire-public add -A && git -C /tmp/chatwire-public commit -m "..." && git -C /tmp/chatwire-public push origin main

NOTE: Run pytest as: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
NOTE: npm test command works — use: npm --prefix /home/mediafront/git/chatwire-dev/web/frontend test -- --run
NOTE: Mobile jest: npm --prefix /home/mediafront/git/chatwire-dev/packages/mobile test
NOTE: All 1409 pytest tests pass. 447 Vitest tests pass. 29 mobile jest pass.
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
NOTE: PluginFrame test patterns — jsdom 25 gives iframe.contentWindow a real Window;
  vi.spyOn(cw, 'postMessage') works directly. Dispatch messages with
  new MessageEvent('message', { source: iframe.contentWindow, data }) wrapped in act().
  register-css: assert document.querySelector('style[data-plugin-key="..."]').
  beforeEach removes leftover style elements. fireEvent.load(iframe) triggers onLoad.
NOTE: SlotRenderer test patterns — mock ./PluginFrame with a div exposing data-plugin-key,
  data-src, data-slot, data-slot-props (JSON). makeComp(testId) renders data-props as JSON.
  Error boundary: suppress console.error, check role="alert" textContent for plugin key.
NOTE: StatsWidget test patterns — QueryClientProvider with retry:false. Loading state:
  never-resolving Promise fetch mock, container.firstChild is null immediately.
  Null checks (error/disabled): setTimeout(r, 50) to let react-query settle.
  Rendered assertions: use waitFor. Progress bar: getByLabelText(/% sent/), check style.width.
  Date ranges: for...of loop over cases array (not it.each) to avoid template literal issues.
```
