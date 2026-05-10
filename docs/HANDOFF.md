# Handoff — Phase 11 follow-ups (auto-redirect on remove)

> Phase 11 complete (all 6 chunks). Contact info sheet (#10) shipped 2026-05-10.
> Auto-redirect after "Remove from whitelist" shipped 2026-05-10.
> 105 Vitest (9 new total from last two sessions), 615 pytest — all passing.

---

## 1. State

- **mbair**: v1.11.0 — deployed 2026-05-10. Frontend dist updated for auto-redirect.
  - `/healthz` green.
- **Tests**: 105 Vitest, 615 pytest. All green.
- **Last commit**: `b49a9d5` — auto-redirect after "Remove from whitelist" (feat(ui)).

---

## 2. What shipped this session

### Auto-redirect on "Remove from whitelist" — `b49a9d5`

After the user confirms removal, the app now navigates to the next available
conversation instead of leaving them on a dead route.

**Frontend changes:**

- `web/frontend/src/components/ContactInfoSheet.tsx`:
  - Added optional `onRemoved?: () => void` prop.
  - On successful DELETE, calls `onRemoved()` in preference to `onClose()`,
    so the caller can drive navigation. Falls back to `onClose()` if
    `onRemoved` is absent (e.g. standalone test renders).
- `web/frontend/src/pages/ChatPage.tsx`:
  - Imports `useNavigate` and `useCallback`.
  - `ActiveConversation` now defines a `handleRemoved` callback:
    finds the first conversation in the list that isn't the removed one,
    navigates to it (`replace: true`), or falls back to `/`.
  - Passes `onRemoved={handleRemoved}` to `ContactInfoSheet`.
- `web/frontend/src/components/ContactInfoSheet.test.tsx`:
  - 1 new test: verifies `onRemoved` is called and `onClose` is NOT called
    when `onRemoved` is provided and DELETE succeeds.

---

## 3. Follow-ups (not yet done)

- Custom favicon — needs user-provided design (#9)
- Multi-instance verification (#17)
- Accent color layer
- Per-theme custom CSS scoping
- Custom color picker UI
- Plugin sandbox Chunk 2 (frontend iframe sandbox + CSP) — planned in Phase 11 but
  skipped; still on backlog
- Plugin sandbox Chunk 3 (consent UI + audit log) — same
- Media grid "Show all" / pagination — currently capped at 30 items

---

## 4. Backlog / known gaps

- Visual QA of the contact info sheet and auto-redirect is headless-blocked (no
  mbair GUI tools). Allen should open a conversation, remove it, and verify the
  app redirects to the next one.
- Media grid shows up to 30 items. A "Show all" / pagination path is not yet built.

---

## 5. Architecture notes

- `handleRemoved` uses `conversations` snapshot from the React Query cache at
  the time of removal (before the `invalidateQueries` refetch settles). This is
  intentional: we need to know the *current* list to pick a redirect target.
  After navigation, the query refetches naturally on the new route.
- `onRemoved` falls back to `onClose` when absent — no breaking change for any
  existing render that omits the prop.

---

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 11 complete + auto-redirect on remove shipped (b49a9d5, 2026-05-10).
  mbair is on v1.11.0, frontend dist updated, /healthz green.
  105 Vitest, 615 pytest — all passing.

PRIORITY: Pick one item from §3 follow-ups.
  Suggested options (smallest first):
    A. Multi-instance verification (#17) — document or implement the check.
       Look for existing lock-file / PID logic in the codebase; if absent,
       add a startup check that errors out if another instance is running.
    B. Plugin sandbox Chunk 2 — frontend PluginFrame iframe + CSP headers.
       Files: web/frontend/src/plugins/PluginFrame.tsx (new),
              web/frontend/src/plugins/SlotRenderer.tsx (update),
              web/main.py (add CSP headers).
    C. Accent color layer — expose --color-accent as a user-configurable
       setting so themes can be tinted without editing raw CSS.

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
