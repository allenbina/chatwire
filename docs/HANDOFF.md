# Handoff — React Migration Phase 3: Feature Parity

> Phases 1-2 complete. React scaffold + core UI committed and building.
> npm install/build/test verified manually — all passing.
> Phase 3 goal: the React UI at /app does everything the Jinja2 UI does.

## 1. State

- **PyPI**: chatwire 1.6.0 (no version bump until Phase 3 complete).
- **mbair**: running 1.6.0, healthz green. No deploy until Phase 3 done.
- **Tests**: 781 Python tests + 2 Vitest tests passing.
- **React build**: clean (npm run build succeeds, dist/ generated).
- **React migration**: Phase 3 starting.

## 2. What shipped in Phases 1-2

- Vite 6 + React 18 + TypeScript scaffold at `web/frontend/`
- Tailwind CSS 4 with Dracula design tokens
- FastAPI dual-serving: Jinja2 at `/`, React SPA at `/app/*`
- `/api/ui/*` JSON endpoints (conversations, messages, send, upload, themes)
- ConversationList, MessageList, MessageBubble, ComposeBox, Layout
- Zustand store, SSE hook with auto-reconnect, React Router
- Group chats, photo upload, load-older pagination, contact header
- CI updated for Node.js 22 + frontend build

## 3. Spec — Phase 3 chunks

Phase 3 has 5 chunks. Complete them in order. Each chunk should be
committed and pushed before starting the next.

### Chunk 1: Theme system — all 23 themes as design tokens

Convert the existing 23 CSS theme files in `web/static/themes/` into
TypeScript theme token files.

1. Create `web/frontend/src/themes/` directory.
2. For each `.css` file in `web/static/themes/` (except `_bridge.css`
   and `system.css`), extract the CSS custom property values and create
   a corresponding `.ts` file. Structure:
   ```typescript
   export const dracula = {
     name: 'dracula',
     label: 'Dracula',
     colors: {
       'bg-primary': '#282a36',
       'bg-secondary': '#44475a',
       // ... all --app-color-* values from the CSS file
     },
   }
   ```
3. Create `web/frontend/src/themes/index.ts` that exports all themes
   as an array and a lookup map.
4. Create a `useTheme` hook or zustand slice that:
   - Reads the current theme from localStorage (key: `chatwire-theme`)
   - Falls back to the server setting via `GET /api/ui/themes`
   - Applies theme colors as CSS custom properties on `:root`
   - Handles "System" theme (prefers-color-scheme → default/dracula)
5. Update the SettingsPage theme picker to use the new theme system.
   Show theme name + color preview swatch for each option.
6. Persist theme choice to server via `POST /api/ui/themes` (add this
   endpoint if it doesn't exist — it should call the existing
   `set_theme()` function in `web/themes.py`).

**Read the existing CSS files** to get the exact color values. Don't
guess — extract them from the source.

### Chunk 2: Media handling

Enhance MessageBubble to properly handle all media types:

1. **Image gallery grid**: Match the existing Jinja2 layout from
   `_messages.html`. 1 image = full width. 2 images = side by side.
   3 images = 2+1 grid. 4+ images = 2x2 grid with +N overlay.
   Add `role="group" aria-label="Image gallery, N photos"`.
2. **Image lightbox**: Click an image to open full-size in a Radix
   Dialog. Include navigation arrows for multi-image galleries.
3. **Video player**: Inline HTML5 `<video>` with controls.
   Add `aria-label` with filename.
4. **Audio player**: Inline HTML5 `<audio>` with controls.
   Add `aria-label` with filename.
5. **File attachment**: Download link with filename + file size.
6. **Attachment sync status**: Show a spinner overlay on images/files
   where `attachment.ready === false`.
7. **Thumbnail URLs**: Images should use `/thumb/<path>` for list view
   and `/attachment/<path>` for full-size lightbox. Check the existing
   API routes in `web/main.py` for the exact paths.

### Chunk 3: Settings panel (full port)

Port all settings from the Jinja2 accordion UI (`_settings.html`) to
the React SettingsPage. Read `_settings.html` to understand every
setting and its current UI.

Required settings (all must work):
- Theme selection (from Chunk 1)
- Whitelist management (add/remove contacts & groups by name/number)
- Self handles configuration (list of own phone numbers/emails)
- API key generation and revocation
- Notification settings (mute toggle, mode selector, detail level)
- Port & bind address configuration
- Proxy headers toggle
- ntfy topic configuration
- Hiatus mode (suppress notifications during time ranges)
- Reminder settings (auto-check intervals per contact)
- Spam whitelist management
- History limit (pagination size)
- Thumbnail max size selector
- Time format selection
- Custom CSS injection (textarea)

Add any missing API endpoints to `web/api_ui.py`. The existing
settings are stored via `config.py` — read that file to understand
the getter/setter pattern.

### Chunk 4: Export + special features

1. **Export**: Add export buttons per conversation. Formats: JSON, TXT,
   CSV. Also add bulk photo ZIP download. The existing endpoints are
   in `web/api_v1.py` — use those directly (they return files, not
   JSON). Add a dropdown menu on the conversation header.
2. **Popout window**: Add route `/app/popout` that renders a minimal
   chat view (no sidebar, no settings). Accept `?handle=X` or
   `?chat=X` query params. Match the existing `_popout.html` behavior.
3. **Update banner**: Poll GitHub Releases API for new versions.
   Show a dismissible banner at the top. Persist dismissal per version
   in localStorage. Use the existing logic from `web/version_check.py`
   as reference.
4. **Version display**: Show current version in settings footer. Read
   from `/healthz` response.
5. **Contact sync**: Add a "Refresh contacts" button in settings that
   hits the existing contacts sync endpoint.

### Chunk 5: Accessibility (port wave 6)

Port all accessibility features from wave 6. Read
`tests/test_accessibility.py` for the exact assertions.

1. Message container: `role="log" aria-live="polite"
   aria-label="Conversation messages"`
2. Each message bubble: `role="article"
   aria-label="{{ sender }}, {{ timestamp }}"`
3. Sidebar: use `<nav aria-label="Conversations">`
   (ConversationList already does this — verify)
4. Main content: `<main aria-label="Chat">`
5. Skip-nav link: `<a href="#messages" class="sr-only">Skip to
   messages</a>` at top of Layout, visible on focus
6. Compose box: `aria-label="Type a message"`
7. Send button: `aria-label="Send message"`
8. Active conversation: `aria-current="page"` on the active row
9. Focus management: move focus to compose box after conversation
   switch
10. Gallery images: `alt="Image sent by {{ sender }}"`
11. No div/span with onClick — all interactive elements must be
    `<button>` or `<a>` (audit all components)
12. Add `.sr-only` CSS utility (Tailwind's `sr-only` class works)
13. Add `@axe-core/react` for development-time accessibility warnings:
    ```bash
    npm install -D @axe-core/react
    ```
    In `main.tsx`, conditionally import and run in dev mode only.

After all 5 chunks: run `npm run build` and `npm test` to verify
everything compiles and tests pass.

## 4. Task list

- [ ] Chunk 1: Theme system — 23 themes as TS tokens + useTheme hook
- [ ] Chunk 2: Media handling — gallery grid, lightbox, video, audio
- [ ] Chunk 3: Settings panel — full port of all 16+ settings
- [ ] Chunk 4: Export + popout + update banner + version display
- [ ] Chunk 5: Accessibility — port wave 6, add axe-core

## 5. Follow-ups (Phase 4+)

- Phase 4: Plugin SDK — chatwire-sdk, frontend slots, scaffolding
- Phase 5: Polish — PWA overhaul, Playwright E2E, performance, remove Jinja2
- Phase 6: Mobile — React Native + Expo (iOS + Android)
- Phase 7: CI/CD — PyPI + DMG + Homebrew + GitHub Releases
- Phase 8: Extras — Tauri desktop, Docker, npm wrapper

## 6. Next prompt

```
Read docs/HANDOFF.md — it describes Phase 3 of the React migration.
Phase 3 is about FEATURE PARITY: making the React UI at /app do
everything the Jinja2 UI at / currently does.

Execute §3 chunks 1 through 5 in order. Each chunk has detailed
instructions. Key points:

- npm/node are available. Run `npm install` if node_modules is missing.
- Run `npm run build` after each chunk to verify TypeScript compiles.
- Run `npm test` to verify Vitest tests still pass.
- Read the existing Jinja2 templates and CSS files when porting features.
  Don't guess at colors, layouts, or behavior — extract from source.
- Read `web/static/themes/*.css` for exact theme color values.
- Read `web/templates/_settings.html` for all settings UI.
- Read `web/templates/_messages.html` for media gallery layout.
- Read `tests/test_accessibility.py` for accessibility assertions.
- Add new API endpoints to `web/api_ui.py` as needed.
- Commit each chunk atomically with a descriptive message.
- Push to origin main after each commit.
- Do NOT bump _version.py or deploy to mbair.

When done with all 5 chunks, update this HANDOFF.md:
- Mark all chunks complete in §4
- Update §1 with new state
- Write §6 with the prompt for Phase 4 (Plugin SDK). Read
  docs/master-migration-plan.md for the Phase 4 spec.
```
