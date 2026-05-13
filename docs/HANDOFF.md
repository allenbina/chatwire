# Handoff — Phase 79: LogsPage Vitest tests

> Phase 79 session shipped (2026-05-13, commit 545fc29).
> 1409 pytest / 296 Vitest / 29 mobile jest — all green.
> mbair running v1.14.0 (git+ssh, Phase 73 code, healthy). No code change — no redeploy needed.

## §1 Current state

- **mbair**: commit e45cdf4 (Phase 73) deployed and healthy (`/healthz` → ok, v1.14.0).
- **chatwire-theme-rosepine**: installed on mbair from git+ssh;
  `GET /api/ui/plugin-themes` returns all 3 variants.
- **chatwire-plugins registry**: 9 plugins live on GitHub (`allenbina/chatwire-plugins`).
- **Tests**: 1409 pytest / 296 Vitest / 29 mobile jest — all green.
- **PyPI**: v1.14.0 (plugins not yet on PyPI).
- **Public repo (allenbina/chatwire)**: synced through Phase 77 (commit 21e947a, 2026-05-13).
  Phases 78 and 79 are test-only — public sync deferred (no user-facing change).

## §2 What shipped in Phase 79 (2026-05-13)

### test: LogsPage — 25 Vitest tests for structured log viewer (#79)

Adds `web/frontend/src/pages/LogsPage.test.tsx` with 25 tests.
No production code changed; no frontend rebuild needed.

**Coverage:**
- Renders "Logs" heading and connecting status indicator
- Shows "No log entries yet." when no history is loaded
- Fetches history from `/api/ui/logs?limit=500` on mount
- Renders history entries returned by the API
- SSE `onopen` fires → `"● live"` status indicator
- SSE `onerror` fires (with entries present) → `"○ history"` status
- SSE `onmessage` appends a new entry to the list
- EventSource created with `withCredentials: true`
- EventSource closed on unmount (cleanup)
- Pause/Resume toggle: paused notice banner, button label change
- SSE messages are ignored while the stream is paused
- Resume hides the paused notice banner
- Source selector shows "All sources" by default
- Level selector shows "All levels" by default
- Text search filters entries; shows "No entries match the current filter."
- Level min-filter hides entries below the selected threshold
- Export button disabled when no entries; enabled when entries present
- Export triggers blob URL creation + anchor click + URL revocation
- Footer shows total entry count; filtered count with "of N" when active

**Key mock patterns:**
- `vi.mock('@tanstack/react-virtual', ...)` — returns all virtual items regardless
  of jsdom's zero-height scroll element, so entries render in the DOM.
- `vi.mock('../components/Layout', ...)` — renders children directly; avoids Layout's
  sidebar fetches and sidebar state updates.
- `globalThis.EventSource = MockEventSource` — captures the instance so tests can
  fire `onopen`, `onerror`, and `onmessage` callbacks manually.
- Wrap SSE callback calls in `act()` so React processes state updates synchronously.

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

## §4 Follow-ups (Phase 80+ candidates)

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

**Public repo sync** (deferred from Phases 78–79 — test-only changes):
- When next code change ships, sync allenbina/chatwire including Phase 78 + 79 commits.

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

### LogsPage test patterns (added Phase 79)

- **Virtualizer mock**: `vi.mock('@tanstack/react-virtual', ...)` returns all `count` items
  as virtual items with estimated size. jsdom has no layout engine (clientHeight=0) so the
  real virtualizer would render nothing; this mock ensures entries appear in the DOM.
- **Layout mock**: `vi.mock('../components/Layout', ...)` renders children directly. Avoids
  Layout's sidebar fetches and `act()` warnings from uncontrolled state updates.
- **EventSource mock**: `globalThis.EventSource = MockEventSource` captures the latest
  instance in `lastEs`. Tests call `lastEs?.onopen?.()`, `lastEs?.onmessage?.(ev)`, etc.
  Wrap in `act()` to flush React state updates synchronously.
- **Paused SSE test**: set pause, fire SSE event, then `await setTimeout(50)` before
  asserting `queryByText` is null. The `pausedRef.current` check is synchronous so no
  entry reaches state; the 50ms wait confirms React has settled.
- **Export test**: spy `document.createElement('a')` to intercept anchor click; mock
  `URL.createObjectURL` / `URL.revokeObjectURL` directly on `URL`.
- **Footer count**: rendered as `{count} entries` or `{filtered} of {total} entries`;
  match with `/2 entries/i` and `/1 of 2/i` respectively.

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

STATE: Phase 79 shipped (LogsPage — 25 Vitest tests).
1409 pytest / 296 Vitest / 29 mobile jest — all green.
mbair running v1.14.0 (git+ssh, Phase 73 code, healthy). No redeploy needed.
Public repo allenbina/chatwire: synced through Phase 77 (commit 21e947a).
Phases 78 and 79 were test-only — sync public repo when next code change ships.

Key blockers:
  - Edit history popover (#59 follow-up): mbair is macOS 12 — no date_edited column.
    Needs macOS 13+ hardware or a chat.db snapshot. Cannot verify schema headless.
  - PyPI plugin publishing: requires TWINE_TOKEN env var or ~/.pypirc with API token.
    chatwire-theme-rosepine, chatwire-mqtt, chatwire-ha, chatwire-xmpp not on PyPI.
    Marketplace Install button will fail at pip until published.

Good next candidates (no blockers):
  - Any other untested web component in web/frontend/src/pages/ or src/components/.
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
  curl -s -d "Phase 79 complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

Public repo sync (when next code change ships):
  rsync -a --checksum --exclude='dist/' --exclude='node_modules/' --exclude='__pycache__/' --exclude='.git/' --exclude='*.pyc' --exclude='*.egg-info/' /home/mediafront/git/chatwire-dev/ /tmp/chatwire-public/
  git -C /tmp/chatwire-public checkout -- .gitignore
  git -C /tmp/chatwire-public add -A && git -C /tmp/chatwire-public commit -m "..." && git -C /tmp/chatwire-public push origin main

NOTE: Run pytest as: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
NOTE: npm test command works — use: npm --prefix /home/mediafront/git/chatwire-dev/web/frontend test -- --run
NOTE: Mobile jest: npm --prefix /home/mediafront/git/chatwire-dev/packages/mobile test
NOTE: All 1409 pytest tests pass. 296 Vitest tests pass. 29 mobile jest pass.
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
```
