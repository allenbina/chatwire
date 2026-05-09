# Handoff — React Migration Chunk 7 Complete → Phase 3 Verification Pending

> Phase 2 source + Chunk 7 feature parity are fully committed and pushed.
> The one remaining manual step is still:
> `cd web/frontend && npm install && npm run build && npm test`
> npm install is blocked in headless sessions by permission settings.
> Allen must run this once to compile the React app before it serves at /app.

## 1. State

- **PyPI**: chatwire 1.6.0 (no version bump until Phase 3 verification passes).
- **mbair**: running 1.6.0, healthz green. No deploy in Phase 2/Chunk 7.
- **Tests**: 781 Python tests passing (confirmed this session).
- **React migration**: Chunk 7 complete (source only; needs `npm install + build`).

### What was committed this session

| Commit | Description |
|--------|-------------|
| `8345d3b` | feat(frontend): Chunk 7 — group chats, photo upload, load-older paging, contact header |

## 2. What Chunk 7 ships

### Backend (`web/api_ui.py`)

| Change | Details |
|--------|---------|
| `GET /api/ui/messages` | New `guid` param (group chats); new `before_date` + `before_rowid` cursor params for reverse paging |
| `POST /api/ui/send` | New `guid` field for group chat text sends (anti-spam guardrails still apply) |
| `POST /api/ui/upload` | New endpoint: receives multipart file ≤50 MB, saves to `~/.chatwire/uploads/`, sends via Messages.app, deletes temp file |

### Frontend (`web/frontend/src/`)

| File | Change |
|------|--------|
| `api.ts` | `Conversation` is now a discriminated union (HandleConversation | GroupConversation); `convRouteKey()`; `Message.sender_handle/name`; `fetchMessages(id, isGroup)`; `fetchOlderMessages`; `sendMessage(id, text, isGroup)`; `sendFile` |
| `ConversationList.tsx` | Group rows: rounded-lg avatar with `##`, `[G]` badge, routing via encoded guid |
| `ComposeBox.tsx` | Paperclip button + hidden file input; `doUpload()` with optimistic placeholder; `isGroup` prop |
| `MessageList.tsx` | `isGroup` prop; "Load older messages" button at top (fetches via `fetchOlderMessages`); sender_name label above incoming group bubbles |
| `ChatPage.tsx` | `isGroupHandle()` detects GUIDs by `;`; `ConversationHeader` shows avatar + name; `isGroup` passed to children |

## 3. Spec — Phase 3: Build, verify, and version bump

### Tasks

1. **Run `npm install && npm run build && npm test`** (Allen must do this manually).
   After this, visiting `/app` serves the compiled React SPA.

2. **Verify the React UI end-to-end on mbair**:
   - `/app` loads the sidebar with 1:1 and group conversations
   - `/app/chat/:handle` shows contact header, messages, ComposeBox
   - Sending a text shows optimistically, SSE confirms
   - Paperclip button opens file picker; upload reaches Messages.app
   - "Load older messages" button appears and prepends messages
   - `/app/settings` theme picker applies themes and reloads
   - Mobile layout: hamburger opens sidebar, closes on selection

3. **Version bump → v2.0.0-alpha.1** once end-to-end verified:
   - Bump `web/_version.py`
   - Commit, tag v2.0.0-alpha.1, push tag
   - Wait for PyPI CDN (~2 min)
   - `ssh mbair` upgrade + restart launchd agents
   - Update brew tap formula
   - Visual QA screenshot (requires mbair GUI tools — note if skipped)

## 4. Task list

- [x] Chunk 1: Phase 1 scaffold (Vite + React + TypeScript + FastAPI serving)
- [x] Chunk 2: Backend /api/ui/* router + package.json deps + Vite proxy
- [x] Chunk 3: api.ts + store.ts + useSSE + Layout + ConversationList
- [x] Chunk 4: MessageBubble + MessageList + ComposeBox
- [x] Chunk 5: ChatPage + SettingsPage + Router wiring + App.tsx + tests
- [ ] Chunk 6: npm install + build + verify on mbair (manual step — blocked headless)
- [x] Chunk 7: Phase 3 feature parity (group chats, photo upload, load-older, contact header)
- [ ] Chunk 8: v2.0.0-alpha.1 — tag + PyPI + mbair deploy (blocked on Chunk 6)

## 5. Follow-ups (Phase 4+)

- Phase 4: Feature parity — all 23 themes applied via CSS injection, media gallery, export, PWA
- Phase 5: Plugin SDK — chatwire-sdk, frontend slots for plugin UIs
- Phase 6: Polish — axe-core accessibility, Playwright E2E
- Phase 7: Mobile — React Native + Expo
- Phase 8: CI/CD — DMG (.app bundle via Briefcase), GitHub Releases

## 6. Next prompt

```
Read docs/HANDOFF.md — Chunk 7 (group chats, photo upload, load-older paging,
contact header) is complete and pushed. React source is feature-complete.

The one remaining blocker is the npm build:
  cd web/frontend && npm install && npm run build && npm test

If Allen has already run this (dist/ directory exists under web/frontend/):
  1. Health-check mbair: ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
  2. Visit http://mbair:8723/app in your browser to confirm the React UI loads.
     Check: sidebar shows conversations, /app/chat/:handle opens with header,
     "Load older messages" button appears, paperclip upload button visible,
     group chats show [G] badge.
  3. If all OK: bump web/_version.py to 2.0.0-alpha.1, commit, tag, push tag,
     wait ~2 min for PyPI CDN, then:
       ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install \
         --no-cache-dir --index-url https://pypi.org/simple/ chatwire==2.0.0a1"
       ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge \
         && /bin/launchctl kickstart -k gui/501/dev.chatwire.web \
         && /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake"
     Update brew tap formula.
  4. Update HANDOFF.md with the final state.

If dist/ does NOT exist: note the blocker in HANDOFF.md and work on
Phase 4 items (CSS theme injection, media gallery) from the task list.

Key paths:
- React source: web/frontend/src/
- Backend UI API: web/api_ui.py (mounted at /api/ui/)
- Deploy: see §Deployment in HANDOFF.md
```
