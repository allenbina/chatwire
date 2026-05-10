# Handoff — Multi-instance PID lock shipped

> Phase 11 complete (all 6 chunks). Multi-instance verification (#17) shipped 2026-05-10.
> 624 pytest (9 new) / 105 Vitest — all passing.

---

## 1. State

- **mbair**: v1.11.0 — deployed 2026-05-10. No frontend changes this session.
  - `/healthz` green.
- **Tests**: 105 Vitest, 624 pytest. All green.
- **Last commit**: `42ed631` — single-instance PID lock (feat(bridge)).

---

## 2. What shipped this session

### Single-instance PID lock — `42ed631`

`bridge.py` now prevents two bridge processes from running simultaneously.

**How it works:**
- `acquire_pid_lock(lock_path)` — called at the top of `amain()`.
  1. If no lock file: write current PID, register `atexit` cleanup, proceed.
  2. If lock file holds a dead PID: overwrite silently (stale lock).
  3. If lock file holds a live PID: `SystemExit` with a human-readable message
     pointing to `~/.chatwire/bridge.pid` and the conflicting PID.
  4. `PermissionError` from `os.kill` is treated as "alive" (process belongs
     to another user — shouldn't happen in normal use, but handled safely).
  5. Corrupt / non-numeric lock content is treated as stale and overwritten.
- `release_pid_lock(lock_path)` — removes the file if it still holds our PID
  (guards against races where a new process has already taken over the lock).
- Lock file lives at `~/.chatwire/bridge.pid` (`STATE_DIR / "bridge.pid"`).

**Own-PID re-entrancy**: if the lock already holds our PID (e.g., `amain()` is
called twice in the same process), the alive check is skipped entirely, so
tests and unusual startup paths don't self-deadlock.

**Files changed:**
- `bridge.py`: added `import atexit`, `_PID_LOCK_PATH`, `acquire_pid_lock()`,
  `release_pid_lock()`; `amain()` calls `acquire_pid_lock()` first.
- `tests/test_multi_instance.py` (new): 9 tests covering all branches.

---

## 3. Follow-ups (not yet done)

- Custom favicon — needs user-provided design (#9)
- Accent color layer — expose `--color-accent` as a user-configurable setting
- Per-theme custom CSS scoping
- Custom color picker UI
- Plugin sandbox Chunk 2 (frontend iframe sandbox + CSP headers)
- Plugin sandbox Chunk 3 (consent UI + audit log)
- Media grid "Show all" / pagination — currently capped at 30 items

---

## 4. Backlog / known gaps

- Visual QA of the contact info sheet and auto-redirect is headless-blocked
  (no mbair GUI tools). Allen should open a conversation, remove it, and
  verify the app redirects to the next one.
- Media grid shows up to 30 items. A "Show all" / pagination path is not yet built.

---

## 5. Architecture notes

- The PID lock is process-level only — it guards against two launchd agents or
  two manual invocations racing. It does NOT guard against the web server
  (`web/main.py`) being double-started; that's a separate service with its own
  launchd label.
- `atexit` covers normal exit and most unhandled-exception exits. If the
  process is `kill -9`'d the lock file remains. On the next startup the dead
  PID is detected via `os.kill` → `ProcessLookupError` and silently cleared.
- The own-PID guard (`old_pid == pid`) makes `acquire_pid_lock` safe to call
  from tests that import `bridge` (which runs module-level code) and from any
  future `amain()` restart logic.

---

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 11 complete + PID lock shipped (42ed631, 2026-05-10).
  mbair is on v1.11.0, no frontend changes, /healthz green.
  105 Vitest, 624 pytest — all passing.

PRIORITY: Pick one item from §3 follow-ups.
  Suggested options (smallest first):
    A. Accent color layer — expose --color-accent as a user-configurable
       setting so themes can be tinted without editing raw CSS.
       Look for where theme CSS variables are applied
       (web/themes.py, web/frontend/src/hooks/useTheme.ts); add an
       `accent_color` field to the settings schema, inject it as a CSS
       custom property override on <body> or :root.
    B. Plugin sandbox Chunk 2 — frontend PluginFrame iframe + CSP headers.
       Files: web/frontend/src/plugins/PluginFrame.tsx (new),
              web/frontend/src/plugins/SlotRenderer.tsx (update),
              web/main.py (add CSP headers).
    C. Media grid pagination — "Show all" button / paginated view beyond
       the current 30-item cap.

STEP 1 (VERIFY): Run test suite before any new work.
  pytest --rootdir=/home/mediafront/git/chatwire-dev --tb=short -q
  npm test --prefix /home/mediafront/git/chatwire-dev/web/frontend -- --run

STEP 2: Implement, test, commit, push.

STEP 3: Deploy frontend if UI changed:
  SITE="/Users/allen/.local/pipx/venvs/chatwire/lib/python3.14/site-packages/web"
  ssh mbair "rm -rf $SITE/frontend/dist"
  scp -r web/frontend/dist mbair:"$SITE/frontend/dist"
  ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web"
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"

STEP 4: Update HANDOFF.md. Commit. Push.
```
