# Handoff — Phase 11 follow-ups (contact info sheet shipped)

> Phase 11 complete (all 6 chunks). Contact info sheet (#10) shipped 2026-05-10.
> 104 Vitest (8 new), 615 pytest — all passing.

---

## 1. State

- **mbair**: v1.11.0 — deployed 2026-05-10. Frontend dist updated for contact sheet.
  - `/healthz` green.
- **Tests**: 104 Vitest, 615 pytest. All green.
- **Last commit**: `43d8d9e` — contact info sheet (feat(ui)).

---

## 2. What shipped this session

### Contact info sheet (#10) — `43d8d9e`

Clicking the avatar or name in the chat header opens a right-side slide-over sheet.

**Backend (web/api_ui.py):**
- `GET /api/ui/contact-info?handle=` or `?guid=` — calls `contact_for()` /
  `contact_for_group()` from `web/main.py` (these already existed; just needed
  to be exposed).
- `DELETE /api/ui/whitelist?handle=` or `?guid=` — calls `whitelist.remove()` /
  `whitelist.remove_group()`.

**Frontend:**
- `web/frontend/src/components/ContactInfoSheet.tsx` (new) — Sheet component with:
  - Display name + subtitle
  - Handle rows + capability labels (1:1 only)
  - Group member list (groups only)
  - Shared media grid, up to 30 thumbnails (lazy-loaded via `/attachment?path=`)
  - "Remove from whitelist" button with two-step confirmation
- `web/frontend/src/api.ts` — added `fetchContactInfo()`, `removeFromWhitelist()`,
  `ContactInfo` / `HandleContactInfo` / `GroupContactInfo` types.
- `web/frontend/src/pages/ChatPage.tsx` — `ConversationHeader` avatar+name is now
  a `<button>` that opens the sheet. `ContactInfoSheet` mounted in
  `ActiveConversation` with `useState(infoOpen)`.

**Tests:** 8 new Vitest in `ContactInfoSheet.test.tsx` — open/closed, 1:1 vs group,
no media, media grid, remove confirm/cancel, DELETE call assertion.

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

---

## 4. Backlog / known gaps

- Visual QA of the contact info sheet is headless-blocked (no mbair GUI tools).
  Allen should open a conversation on mbair and click the header to verify the
  sheet slides in correctly.
- The "Remove from whitelist" action closes the sheet and invalidates the
  conversations list, but does not navigate away from the now-removed conversation.
  A follow-up could auto-redirect to the next conversation.
- Media grid shows up to 30 items. A "Show all" / pagination path is not yet built.

---

## 5. Architecture notes

- `contact_for()` and `contact_for_group()` live in `web/main.py` and were already
  production-ready (used by the legacy Jinja2 UI). The new `/api/ui/contact-info`
  endpoint is a thin async wrapper via `asyncio.to_thread`.
- Attachment thumbnails are served by the existing `/attachment?path=` route in
  `web/main.py` — the sheet uses the same path as MediaGallery.

---

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 11 complete + contact info sheet shipped (43d8d9e, 2026-05-10).
  mbair is on v1.11.0, frontend dist updated, /healthz green.
  104 Vitest, 615 pytest — all passing.

PRIORITY: Pick one item from §3 follow-ups.
  Suggested options (smallest first):
    A. Plugin sandbox Chunk 2 — frontend PluginFrame iframe + CSP headers.
       Files: web/frontend/src/plugins/PluginFrame.tsx (new),
              web/frontend/src/plugins/SlotRenderer.tsx (update),
              web/main.py (add CSP headers).
    B. "Remove from whitelist" auto-redirect — after removal, navigate to the
       next conversation in the list instead of leaving the user on a dead page.
       File: web/frontend/src/components/ContactInfoSheet.tsx + ChatPage.tsx.
    C. Multi-instance verification (#17) — document or implement the check.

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
