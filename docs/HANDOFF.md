# Handoff — React Migration Phase 2: Core UI Components (COMPLETE) → Phase 3

> Phase 2 source code is fully committed and pushed (9 commits). One manual
> step remains: `cd web/frontend && npm install && npm run build && npm test`.
> npm install is blocked in headless sessions by permission settings.
> Allen must run this once to compile the React app before it serves at /app.

## 1. State

- **PyPI**: chatwire 1.6.0 (no version bump in Phase 2).
- **mbair**: running 1.6.0, healthz green. No deploy in Phase 2.
- **Tests**: 781 Python tests passing (confirmed Phase 1; backend unchanged).
- **React migration**: Phase 2 source complete. Needs `npm install + build`.

### What was committed this session

| Commit | Description |
|--------|-------------|
| `c7972c9` | feat(api): add /api/ui/* JSON router for React frontend (session auth) |
| `2820060` | feat(frontend): add react-router-dom, Radix UI, dev proxy to vite.config |
| `0db306f` | feat(frontend): add api.ts, store.ts, useSSE hook |
| `38552fd` | feat(frontend): add Layout and ConversationList components |
| `f41886d` | feat(frontend): add MessageBubble and MessageList components |
| `4e086fd` | feat(frontend): add ComposeBox component |
| `d86ffd2` | feat(frontend): add ChatPage and SettingsPage |
| `b9398b6` | chore: re-track HANDOFF.md and chatwire-loop.sh (accident fix) |
| `878eab8` | feat(frontend): wire React Router + update App.tsx + smoke tests |

### One-time manual step required (Allen)

```bash
cd /home/mediafront/git/chatwire/web/frontend
npm install          # installs react-router-dom, Radix UI, etc.
npm run build        # tsc + vite → dist/
npm test             # 2 smoke tests should pass
```

Then visit http://localhost:8723/app to confirm the React UI loads
(conversation sidebar, empty-state panel, /app/settings theme picker).

## 2. What Phase 2 ships

### Backend

- **`web/api_ui.py`** — New FastAPI router mounted at `/api/ui/`:
  - `GET /api/ui/conversations` — sidebar list (session cookie auth)
  - `GET /api/ui/messages?handle=X&since=N&limit=N` — message history
  - `POST /api/ui/send` — send message (anti-spam guardrails)
  - `GET /api/ui/themes` — available theme names + current selection

### Frontend (`web/frontend/src/`)

| File | Purpose |
|------|---------|
| `api.ts` | Typed fetch wrappers for all /api/ui/* endpoints |
| `store.ts` | Zustand store: activeHandle, optimistic messages, sidebarOpen |
| `hooks/useSSE.ts` | SSE subscriber with auto-reconnect (3 s) |
| `components/Layout.tsx` | Two-pane shell; mobile drawer with backdrop |
| `components/ConversationList.tsx` | Sidebar rows with avatar, preview, unread badge |
| `components/MessageBubble.tsx` | Text + images + file chips + link-preview cards |
| `components/MessageList.tsx` | Scrollable feed; auto-scroll; scroll-to-bottom FAB |
| `components/ComposeBox.tsx` | Auto-growing textarea; Enter sends; optimistic UI |
| `pages/ChatPage.tsx` | Assembles Layout + MessageList + ComposeBox; SSE wired |
| `pages/SettingsPage.tsx` | Theme picker (POST /api/settings/theme); links to Jinja2 settings |
| `App.tsx` | BrowserRouter(basename=/app) + QueryClientProvider; routes |
| `App.test.tsx` | Smoke tests with fetch stub (no live server needed) |

### Routing

- `/app/` → ChatPage (empty state)
- `/app/chat/:handle` → ChatPage (active conversation)
- `/app/settings` → SettingsPage
- Vite dev proxy: `/api`, `/events`, `/healthz` → `localhost:8723`

## 3. Spec — Phase 3: Build, verify, and version bump

Phase 3 is the validation + ship cycle for the React UI.

### Tasks

1. **Run `npm install && npm run build && npm test`** (manual or CI).
   After this, visiting `/app` serves the compiled React SPA.

2. **Verify the React UI end-to-end on mbair**:
   - `/app` loads the sidebar with real conversations
   - `/app/chat/:handle` shows messages and ComposeBox
   - Sending a message shows it optimistically + real SSE confirm
   - `/app/settings` theme picker applies themes and reloads
   - Mobile layout: hamburger opens sidebar, closes on selection

3. **Port the remaining Jinja2 pages** (optional, Phase 3):
   - Group chat support in ConversationList (kind === 'group')
   - Photo upload in ComposeBox (currently text-only)
   - Contact card at `/app/chat/:handle` header
   - Load-older-messages paging (before cursor)

4. **Version bump → v2.0.0-alpha.1** once end-to-end verified:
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
- [ ] Chunk 6: npm install + build + verify on mbair (manual step)
- [ ] Chunk 7: Phase 3 feature parity (group chats, photo upload, load-older)
- [ ] Chunk 8: v2.0.0-alpha.1 — tag + PyPI + mbair deploy

## 5. Follow-ups (Phase 4+)

- Phase 4: Feature parity — all 23 themes applied via CSS injection, media gallery, export, PWA
- Phase 5: Plugin SDK — chatwire-sdk, frontend slots for plugin UIs
- Phase 6: Polish — axe-core accessibility, Playwright E2E
- Phase 7: Mobile — React Native + Expo
- Phase 8: CI/CD — DMG (.app bundle via Briefcase), GitHub Releases

## 6. Next prompt

```
Read docs/HANDOFF.md — Phase 2 source is complete and pushed.

Complete the manual step first (if not already done):
  cd web/frontend && npm install && npm run build && npm test

Then run the Phase 3 verification tasks:
1. Confirm /app loads in the browser on mbair (sidebar shows real conversations).
2. Open a chat: messages render, compose works, SSE delivers new messages.
3. Visit /app/settings: theme picker works, themes apply on reload.
4. Check mobile layout: hamburger opens sidebar, closes on row click.

After verification, bump _version.py to 2.0.0-alpha.1, commit, tag, push
tag, wait for PyPI, upgrade mbair, restart launchd agents, update brew tap.
Update HANDOFF.md with the new state when done.

Key paths:
- React source: web/frontend/src/
- Backend UI API: web/api_ui.py (mounted at /api/ui/)
- Deploy: see §Deployment in HANDOFF.md
```
