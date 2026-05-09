# Handoff — React Migration Phase 4: Plugin SDK

> Phases 1-3 complete. Full feature parity between React UI and Jinja2 UI.
> npm build clean, all Vitest tests passing.

## 1. State

- **PyPI**: chatwire 1.6.0 (no version bump until Phase 4+ ships).
- **mbair**: running 1.6.0, healthz green. No deploy needed.
- **Tests**: 781 Python tests + 2 Vitest tests passing.
- **React build**: clean (npm run build succeeds, dist/ generated).
- **React migration**: Phase 3 complete — full feature parity achieved.

## 2. What shipped in Phase 3 (this session)

All 5 chunks committed and pushed to origin main.

### Chunk 1: Theme system (commit f427650)
- `web/frontend/src/themes/index.ts`: all 21 selectable themes as TypeScript
  design-token objects. Colors extracted from `web/static/themes/*.css` and
  mapped to `--color-*` CSS variables used by the React frontend.
- `web/frontend/src/hooks/useTheme.ts`: reads localStorage `chatwire-theme`,
  reconciles with server on mount, applies CSS custom properties on `:root`,
  handles `prefers-color-scheme` changes for the "System" theme.
- `web/frontend/src/main.tsx`: applies saved theme before first render (no FOUC).
- `web/frontend/src/pages/SettingsPage.tsx`: full accordion port of all Jinja2
  settings sections — Self handles (read-only), Whitelist (add/remove/sync),
  Appearance (theme picker with color swatches), Anti-spam, Notifications
  (detail level, hiatus mode, reminder timers), Advanced (port, bind address,
  proxy headers), API key (generate/revoke), About (version, links).
- `web/api_ui.py`: added `POST /api/ui/themes` (persists theme to config) and
  `GET /api/ui/settings/*` read endpoints for all settings sections.

### Chunk 2: Media handling (commit e120f4e)
- `web/frontend/src/components/MediaGallery.tsx`: 1/2/3/4+ image grid with
  +N overflow badge; Radix Dialog lightbox with prev/next navigation.
  `role="group" aria-label="Image gallery, N photos"`.
- `web/frontend/src/components/MessageBubble.tsx`: rewritten with
  `role="article" aria-label="<sender>, <ts>"`, gallery grid for ready images,
  inline `<video>`/`<audio>` players with `aria-label`, file download links
  with file size, sync-pending spinners, link preview, delivery status badges.

### Chunk 3: Settings panel (shipped in Chunk 1 above)

### Chunk 4: Export + popout + update banner (commit 5ee2b57)
- `web/frontend/src/components/ExportDropdown.tsx`: conversation header dropdown
  for JSON/TXT/CSV message export and bulk photos ZIP, all via existing
  `/api/export/*` endpoints.
- `web/frontend/src/components/UpdateBanner.tsx`: dismissible top banner polling
  GitHub Releases API; dismissal persisted per version in localStorage.
- `web/frontend/src/pages/PopoutPage.tsx`: minimal chat view at `/app/popout`
  accepting `?handle=X` or `?chat=X`; matches `_popout.html` behaviour.
- `web/frontend/src/pages/ChatPage.tsx`: adds export dropdown, update banner,
  popout button, focus-management on conversation switch.
- `web/frontend/src/App.tsx`: registers `/app/popout` route.

### Chunk 5: Accessibility (commit 176f4b2)
- `web/frontend/src/index.css`: `.sr-only` utility (position:absolute, clip)
  with `:focus` reveal for keyboard users.
- `web/frontend/src/components/Layout.tsx`: skip-nav link at top targeting
  `#messages`; `<main aria-label="Chat">`; mobile overlay changed from
  div+onClick to `<button>` (no non-semantic clickables).
- `web/frontend/src/components/MessageList.tsx`: scroll container has
  `id="messages"`, `role="log"`, `aria-live="polite"`,
  `aria-label="Conversation messages"`.
- `web/frontend/src/components/ComposeBox.tsx`: textarea
  `aria-label="Type a message"`.
- `web/frontend/src/components/ConversationList.tsx`: `<nav aria-label>`,
  `<ul role="list">`, `<li role="listitem">`,
  `aria-current="page"` on active row.
- `package.json`: `@axe-core/react` devDependency; loaded conditionally in
  dev mode via `main.tsx`.

## 3. Spec — Phase 4 chunks

Phase 4 has 3 chunks. Complete them in order. Each chunk should be committed
and pushed before starting the next.

### Chunk 1: chatwire-sdk Python package

Create a new package `packages/sdk/` (inside this repo for now — split later).

1. Scaffold `packages/sdk/pyproject.toml` as `chatwire-sdk` with setuptools.
2. Create `packages/sdk/chatwire_sdk/__init__.py`:
   - `BaseIntegration` abstract class with hooks:
     `on_message_received(msg)`, `on_message_sent(msg)`, `on_startup()`,
     `on_shutdown()`, `settings_schema() → dict`
   - `PluginManifest` dataclass: `name`, `version`, `author`, `description`,
     `settings_schema`
   - `@chatwire_plugin` decorator that registers a class as a plugin
3. Create `packages/sdk/chatwire_sdk/cli.py`:
   - `chatwire plugin init <name>` command (using argparse or click)
   - Generates a scaffolded plugin directory with:
     - `pyproject.toml`
     - `<name>_plugin/__init__.py` (integration class using SDK)
     - `tests/test_plugin.py` (basic smoke test)
     - `README.md`
4. Add entry point `chatwire-plugin = chatwire_sdk.cli:main`
5. Write unit tests in `packages/sdk/tests/`:
   - test_base_integration.py: verify abstract class contract
   - test_scaffold.py: run `plugin init` in a temp dir, verify files created
6. Verify with `python -m pytest packages/sdk/tests/` — all pass.

Do **not** publish to PyPI yet — that's Phase 7.

### Chunk 2: Frontend plugin slot system

Add a lightweight plugin slot system to the React frontend.

1. Create `web/frontend/src/plugins/registry.ts`:
   ```typescript
   type SlotName = 'message.toolbar' | 'sidebar.panel' | 'settings.page' | 'compose.extension'
   // registerSlot(), getSlots(), clearSlots()
   export const chatwire = { registerSlot, getSlots }
   // Expose on window.chatwire for plugin scripts
   ```
2. Create `web/frontend/src/plugins/SlotRenderer.tsx`:
   - `<SlotRenderer slot="message.toolbar" props={...} />` renders all
     components registered for a slot
   - Wraps each in an error boundary to isolate crashes
3. Wire up slot rendering in:
   - `MessageBubble.tsx`: render `message.toolbar` slot after the timestamp
   - `Layout.tsx` sidebar: render `sidebar.panel` slot below the conversation list
   - `SettingsPage.tsx`: render `settings.page` slot as an extra accordion section
   - `ComposeBox.tsx`: render `compose.extension` slot above the textarea
4. Add `window.chatwire` type declaration in `vite-env.d.ts`
5. Expose the registry in the global scope so plugin bundles loaded via
   `<script>` can call `window.chatwire.registerSlot(...)`.
6. Write Vitest tests for registry.ts: register + retrieve slots.
7. Build must pass, all tests must pass.

### Chunk 3: Port Stats integration to SDK + prove end-to-end

1. Find the Stats integration in the codebase (search for "stats" in
   `integrations/` or `web/`).
2. Refactor it to use `BaseIntegration` from `chatwire-sdk`.
3. Create a minimal React component `StatsWidget.tsx` that fetches stats
   from the existing stats API endpoint and displays a summary.
4. Register the widget in `sidebar.panel` slot by loading it as a bundled
   JS snippet at app startup (read the stats endpoint URL from `/healthz`).
5. Verify the slot renders correctly in the React UI.
6. Write a brief developer guide at `docs/PLUGIN_DEVELOPMENT.md` covering:
   - How to scaffold a plugin with `chatwire plugin init`
   - How to register a frontend slot component
   - The lifecycle hooks available in `BaseIntegration`

## 4. Task list

- [ ] Chunk 1: chatwire-sdk Python package
- [ ] Chunk 2: Frontend plugin slot system
- [ ] Chunk 3: Port Stats integration + end-to-end proof

## 5. Follow-ups (Phase 5+)

- Phase 5: Polish — PWA overhaul (Workbox), Playwright E2E, perf (virtualized
  list, code-splitting), Lighthouse 90+, remove Jinja2
- Phase 6: Mobile — React Native + Expo (iOS + Android)
- Phase 7: CI/CD — PyPI publish, macOS DMG, Homebrew tap, GitHub Releases
- Phase 8: Extras — Tauri desktop, Docker, npm wrapper
- Ongoing: version bump + deploy to mbair once Phase 3 QA complete

## 6. Next prompt

```
Read docs/HANDOFF.md — it describes Phase 4 of the React migration.
Phase 4 is the Plugin SDK: chatwire-sdk Python package, frontend slot
system, and a proof-of-concept port of the Stats integration.

Execute §3 chunks 1 through 3 in order. Key points:

- Chunk 1 is Python only: create packages/sdk/ with BaseIntegration,
  PluginManifest, @chatwire_plugin decorator, and a CLI scaffolding
  command. Run pytest packages/sdk/tests/ — all must pass.
- Chunk 2 is TypeScript only: plugin slot registry (registry.ts),
  SlotRenderer with error boundary, and wire up 4 named slots in
  MessageBubble, Layout, SettingsPage, ComposeBox.
  Run npm run build and npm test — all must pass.
- Chunk 3: find the existing Stats integration, port it to BaseIntegration,
  create a StatsWidget React component, register it in the sidebar.panel
  slot, and write docs/PLUGIN_DEVELOPMENT.md.

Do NOT bump _version.py or deploy to mbair.
Commit each chunk atomically with a descriptive message.
Push to origin main after each commit.

When done with all 3 chunks, update docs/HANDOFF.md:
- Mark all chunks complete in §4
- Update §1 with new state
- Write §6 with the prompt for Phase 5 (Polish). Read
  docs/master-migration-plan.md for the Phase 5 spec.
```
