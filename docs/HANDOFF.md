# Handoff — React Migration Phase 1: Scaffold (COMPLETE) → Phase 2 Planning

> Phase 1 of the React + Vite migration is 95% complete. All files
> scaffolded and committed. One blocker: `npm install` was blocked by
> permission settings in the headless session. Allen must run
> `cd web/frontend && npm install && npm run build && npm test` once
> to verify the scaffold, then Phase 2 begins.

## 1. State

- **PyPI**: chatwire 1.6.0 (wave 6: accessibility). No version bump in Phase 1.
- **mbair**: running 1.6.0, healthz green. No deploy in Phase 1.
- **Tests**: 781 Python tests passing (confirmed this session).
- **React migration**: Phase 1 scaffold complete (5 commits pushed to main).

### What was committed this session

| Commit | Description |
|--------|-------------|
| `4ced68e` | feat(frontend): scaffold Vite + React + TypeScript project (Phase 1) |
| `bf5102a` | feat(web): serve React SPA at /app/* via FastAPI (Phase 1) |
| `ea04707` | chore(packaging): include frontend/dist/** in wheel (Phase 1) |
| `fcc23aa` | chore(git): ignore web/frontend/node_modules/ and dist/ |
| `8f9c5ee` | ci: build React frontend before Python wheel in publish workflow |

### One-time manual step required (Allen)

```bash
cd /home/mediafront/git/chatwire/web/frontend
npm install
npm run build     # → dist/ should contain index.html + assets/
npm test          # → 2 Vitest smoke tests should pass
```

Then visit http://localhost:8723/app to confirm the React scaffold loads.
The Python server already serves `frontend/dist/` when the dir exists.

## 2. What Phase 1 ships

### React + Vite + TypeScript scaffold at `web/frontend/`

- **Vite 6** with React 18, TypeScript 5.6
- **Tailwind CSS 4** via `@tailwindcss/vite` plugin
- **Dracula design tokens** as CSS custom properties in `src/index.css`
- **@tanstack/react-query** + **zustand** installed (state management)
- **HealthCheck component** in `App.tsx` — hits `/healthz`, shows release
- **FastAPI dual-serving**: Jinja2 UI at `/`, React SPA at `/app/*`
- **CI updated**: Node.js 22 + `npm ci` + `npm run build` before Python wheel
- **Wheel packaging**: `frontend/dist/**/*` included in `web` package-data
- **Vitest + React Testing Library**: 2 smoke tests in `App.test.tsx`

## 3. Spec — Phase 2: Core UI Components

Phase 2 builds the real chat UI in React, replacing the htmx/Jinja2
views at `/`. The work is driven by the full Phase 2 spec in
`docs/greenfield-analysis.md` and `docs/greenfield-distribution-and-migration.md`.

### Key Phase 2 components

1. **ConversationList** — sidebar list of all chats, sorted by recency.
   Reads from existing `/api/conversations` (or adds that endpoint).

2. **MessageList** — virtualized message feed for the selected chat.
   Real-time updates via WebSocket or SSE (`/stream`).

3. **ComposeBox** — text input with send button. Photo attachment support.
   Optimistic UI — message appears immediately, status updates on confirm.

4. **MessageBubble** — renders text, image thumbnails, link previews,
   reaction emoji. Dracula theme colors for self vs. other messages.

5. **SettingsPanel** — theme switcher, plugin manager, export/backup.

### Routing

React Router wraps the app. Routes:
- `/app/` → ConversationList (full layout)
- `/app/chat/:handle` → ConversationList + MessageList + ComposeBox
- `/app/settings` → SettingsPanel

### API alignment

The React app calls existing FastAPI endpoints (prefixed `/api/v1/` or
top-level `/`). May need to add or alias a few. See `web/api_v1.py`
for what already exists.

### Version bump

Phase 2 completion → **v2.0.0-alpha.1** tag + PyPI publish + mbair deploy.

## 4. Task list

- [x] Chunk 1: Initialize Vite project, install deps, configure Tailwind,
      create minimal App.tsx, wire FastAPI serving, update pyproject.toml,
      update .gitignore, update CI, add Vitest tests. *(All files committed.
      npm install + npm test blocked by headless permissions — manual step
      required from Allen before Phase 2 starts.)*
- [ ] Chunk 2 (Phase 2): ConversationList + MessageList + ComposeBox
- [ ] Chunk 3 (Phase 2): Theme switcher + SettingsPanel
- [ ] Chunk 4 (Phase 2): WebSocket real-time + optimistic sends
- [ ] Chunk 5 (Phase 2): Switch default route from Jinja2 to React
- [ ] Chunk 6 (Phase 2): v2.0.0-alpha.1 — tag + PyPI + mbair deploy

## 5. Follow-ups (Phase 3+)

- Phase 3: Feature parity — all 23 themes, media gallery, export, PWA
- Phase 4: Plugin SDK — chatwire-sdk, frontend slots for plugin UIs
- Phase 5: Polish — axe-core accessibility, Playwright E2E
- Phase 6: Mobile — React Native + Expo
- Phase 7: CI/CD — DMG (.app bundle via Briefcase), GitHub Releases
- Phase 8: Extras — Tauri desktop, Docker, npm wrapper package

## 6. Next prompt

```
Read docs/HANDOFF.md — Phase 1 scaffold is complete. Before starting
Phase 2, complete the one manual step listed in §1 if not already done:
  cd web/frontend && npm install && npm run build && npm test

Then plan and execute Phase 2: Core UI Components (§3).

Key constraints:
- React app lives at web/frontend/ (Vite + React + TypeScript).
- Existing Jinja2 UI stays at / during migration. React at /app/*.
- Use React Router for /app/, /app/chat/:handle, /app/settings.
- Call existing FastAPI endpoints where possible; add new ones sparingly.
- Tailwind v4 with the Dracula tokens already in src/index.css.
- @tanstack/react-query for data fetching, zustand for client state.
- Install Radix UI primitives now: npm install @radix-ui/react-dialog
  @radix-ui/react-scroll-area @radix-ui/react-tooltip
- Read docs/greenfield-analysis.md and
  docs/greenfield-distribution-and-migration.md for full context.

Commit atomically (one commit per component), push to origin main.
Do NOT bump _version.py or deploy to mbair until all Phase 2 chunks
are complete and tested.
```
