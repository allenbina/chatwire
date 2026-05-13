# Handoff — Phase 80: api.ts Vitest tests

> Phase 80 session shipped (2026-05-13, commit 46b56de).
> 1409 pytest / 332 Vitest / 29 mobile jest — all green.
> mbair running v1.14.0 (git+ssh, Phase 73 code, healthy). No code change — no redeploy needed.

## §1 Current state

- **mbair**: commit e45cdf4 (Phase 73) deployed and healthy (`/healthz` → ok, v1.14.0).
- **chatwire-theme-rosepine**: installed on mbair from git+ssh;
  `GET /api/ui/plugin-themes` returns all 3 variants.
- **chatwire-plugins registry**: 9 plugins live on GitHub (`allenbina/chatwire-plugins`).
- **Tests**: 1409 pytest / 332 Vitest / 29 mobile jest — all green.
- **PyPI**: v1.14.0 (plugins not yet on PyPI).
- **Public repo (allenbina/chatwire)**: synced through Phase 77 (commit 21e947a, 2026-05-13).
  Phases 78, 79, and 80 are test-only — public sync deferred (no user-facing change).

## §2 What shipped in Phase 80 (2026-05-13)

### test: api.ts — 36 Vitest tests for pure utilities and fetch wrappers (#80)

Adds `web/frontend/src/api.test.ts` with 36 tests.
No production code changed; no frontend rebuild needed.

**Coverage:**
- `convRouteKey`: handle with/without display name, group with/without name,
  accented characters stripped (André → andre), special characters → hyphens,
  whitespace-only name treated as absent, empty slug falls back to "conversation"
- `resolveConvoHandle`: empty param → null, raw phone (+)/email (@)/group-GUID (;)
  returned as-is without a list lookup, slug matched → handle or guid, no match → null,
  empty conversations list → null
- `fetchJson` (via wrappers): 401 → redirects `window.location.href` to `/login?next=...`
  and throws `Unauthenticated`, non-ok → throws Error with status, ok → parsed JSON
- `fetchConversations`: calls `GET /api/ui/conversations`, returns conversations array
- `fetchMessages`: `handle` vs `guid` query param for 1:1 vs group, `since` + `limit`
- `fetchOlderMessages`: `before_date` + `before_rowid` + `limit` params
- `sendMessage`: 1:1 sends `handle` + `text`; group sends `guid` + `handle: ''` + `text`
- `markSeen`: `conversation_id` + `last_rowid` in POST body to `/api/ui/read-state`
- `markAllSeen`: POST to `/api/ui/read-state/all`
- `sendTapback`: `rowid` + `type` to `/api/ui/tapback`
- `editMessage`: `rowid` + `text` to `/api/ui/edit`
- `unsendMessage`: `rowid` to `/api/ui/unsend`
- `sendFile` (handle path): `handle` in FormData, file attached
- `sendFile` (group path): `guid` in FormData, no `handle`
- `sendFile` 401 → redirects to `/login?next=...` and throws
- `sendFile` non-ok → throws Error with status code

Vitest: 296 → 332 (+36). All 1409 pytest + 29 mobile jest still green.

## §2 What shipped in Phase 79 (2026-05-13)

### test: LogsPage — 25 Vitest tests for structured log viewer (#79)

Adds `web/frontend/src/pages/LogsPage.test.tsx` with 25 tests.
Vitest: 271 → 296 (+25). All 1409 pytest + 29 mobile jest still green.

## §2 What shipped in Phase 78 (2026-05-13)

### test: ExportDropdown — 21 Vitest tests for export dropdown menu (#78)

Adds `web/frontend/src/components/ExportDropdown.test.tsx` with 21 tests.
Vitest: 250 → 271 (+21). All 1409 pytest + 29 mobile jest still green.

## §2 What shipped in Phase 77 (2026-05-13)

### test: mobile MessageListScreen + SettingsScreen jest-expo tests (#77)

Sets up the mobile jest-expo test environment and adds two new test suites.
Mobile jest: 13 → 29 (+16). All 1409 pytest + 250 Vitest still green.
Public repo (allenbina/chatwire) synced — commit 21e947a.

## §2 What shipped in earlier phases

(See git history for Phases 62–76 details.)

## §3 Open bugs

None.

## §4 Follow-ups (Phase 81+ candidates)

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
- `hooks/useSSE.ts` — reconnect logic testable with mocked EventSource
- `hooks/useOnline.ts` — simple online/offline event tracking
- `hooks/usePinnedSettings.ts` — localStorage-backed pinned settings
- `useSounds.ts` — audio playback utilities
- `plugins/PluginFrame.tsx`, `plugins/SlotRenderer.tsx`, `plugins/StatsWidget.tsx`
- `pages/PopoutPage.tsx`

**Public repo sync** (deferred from Phases 78–80 — test-only changes):
- When next code change ships, sync allenbina/chatwire including Phase 78–80 commits.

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

STATE: Phase 80 shipped (api.ts — 36 Vitest tests).
1409 pytest / 332 Vitest / 29 mobile jest — all green.
mbair running v1.14.0 (git+ssh, Phase 73 code, healthy). No redeploy needed.
Public repo allenbina/chatwire: synced through Phase 77 (commit 21e947a).
Phases 78, 79, and 80 were test-only — sync public repo when next code change ships.

Key blockers:
  - Edit history popover (#59 follow-up): mbair is macOS 12 — no date_edited column.
    Needs macOS 13+ hardware or a chat.db snapshot. Cannot verify schema headless.
  - PyPI plugin publishing: requires TWINE_TOKEN env var or ~/.pypirc with API token.
    chatwire-theme-rosepine, chatwire-mqtt, chatwire-ha, chatwire-xmpp not on PyPI.
    Marketplace Install button will fail at pip until published.

Good next candidates (no blockers):
  - hooks/useSSE.ts — reconnect logic, enabled flag (~15 tests, mocked EventSource)
  - hooks/useOnline.ts — online/offline events (~6 tests)
  - hooks/usePinnedSettings.ts — localStorage-backed state (~10 tests)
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
  curl -s -d "Phase 80 complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

Public repo sync (when next code change ships):
  rsync -a --checksum --exclude='dist/' --exclude='node_modules/' --exclude='__pycache__/' --exclude='.git/' --exclude='*.pyc' --exclude='*.egg-info/' /home/mediafront/git/chatwire-dev/ /tmp/chatwire-public/
  git -C /tmp/chatwire-public checkout -- .gitignore
  git -C /tmp/chatwire-public add -A && git -C /tmp/chatwire-public commit -m "..." && git -C /tmp/chatwire-public push origin main

NOTE: Run pytest as: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
NOTE: npm test command works — use: npm --prefix /home/mediafront/git/chatwire-dev/web/frontend test -- --run
NOTE: Mobile jest: npm --prefix /home/mediafront/git/chatwire-dev/packages/mobile test
NOTE: All 1409 pytest tests pass. 332 Vitest tests pass. 29 mobile jest pass.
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
```
