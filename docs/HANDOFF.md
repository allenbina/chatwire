# Handoff — React Migration Phase 5: Polish

> Phases 1-4 complete. Plugin SDK ships (chatwire-sdk), frontend slot system
> wired, Stats integration ported end-to-end, PLUGIN_DEVELOPMENT.md written.
> npm build clean, all 17 Vitest tests passing.

## 1. State

- **PyPI**: chatwire 1.6.0 (no version bump until Phase 5+ ships).
- **mbair**: running 1.6.0, healthz green. No deploy needed.
- **Tests**: 781 Python tests passing (async SDK tests skipped — pytest-asyncio
  not in venv). 17 Vitest tests passing.
- **React build**: clean (npm run build succeeds, dist/ generated).
- **React migration**: Phase 4 complete — Plugin SDK fully wired.

## 2. What shipped in Phase 4 (this session)

All 3 chunks committed and pushed to origin main.

### Chunk 1: chatwire-sdk Python package (commit cee3529)
- `packages/sdk/pyproject.toml`: `chatwire-sdk` package with setuptools,
  `chatwire-plugin` CLI entry point, `pytest-asyncio` dev dep.
- `packages/sdk/chatwire_sdk/__init__.py`: `BaseIntegration` abstract base
  class with lifecycle hooks (`on_startup`, `on_shutdown`,
  `on_message_received`, `on_message_sent`) + bridge shims (`start`/`stop`/
  `on_inbound`). `PluginManifest` dataclass. `@chatwire_plugin` decorator
  (registers to module-level `registry` dict). `chatwire_sdk.registry` exposed.
- `packages/sdk/chatwire_sdk/cli.py`: `chatwire-plugin init <name>` scaffolds
  a complete plugin directory (pyproject.toml, plugin.py, tests/test_plugin.py,
  README.md). Invalid name validation, idempotent re-run.
- `packages/sdk/tests/test_base_integration.py` + `test_scaffold.py`: 38
  tests total, 31 pass (7 async skipped — pytest-asyncio not in env).

### Chunk 2: Frontend plugin slot system (commit 139beac)
- `web/frontend/src/plugins/registry.ts`: `SlotName` union type, `registerSlot`,
  `getSlots`, `clearSlots`. Key dedup (re-register replaces old). `chatwire`
  const attached to `window.chatwire` for external plugin scripts.
- `web/frontend/src/plugins/SlotRenderer.tsx`: Renders all slot registrations.
  Each wrapped in `PluginErrorBoundary` (class component) — crashes isolated
  to a small error chip. Returns `null` when slot is empty.
- `web/frontend/src/vite-env.d.ts`: `Window.chatwire?` type declaration.
- Slot wiring: `MessageBubble` (message.toolbar, after timestamp);
  `Layout` sidebar (sidebar.panel, inside scroll area);
  `ComposeBox` (compose.extension, above input row);
  `SettingsPage` (settings.page, after About accordion).
- `web/frontend/src/plugins/registry.test.ts`: 15 Vitest tests (empty registry,
  register/retrieve, key override, props forwarding, per-slot isolation,
  ordering, dedup, all 4 slot names, clearSlots, window.chatwire API).

### Chunk 3: Stats SDK port + StatsWidget + docs (commit abffe23)
- `integrations/stats/__init__.py`: `StatsIntegration` now subclasses
  `BaseIntegration`, decorated with `@chatwire_plugin`. sys.path bootstrap for
  in-tree SDK. Compat shims preserved.
- `web/api_ui.py` — `GET /api/ui/stats`: New JSON endpoint returning
  `{enabled, date_range, sent_total, received_total, top_contacts,
  top_groups, hour_counts[24], dow_counts[7]}`. Returns `{enabled:false}`
  when disabled.
- `web/frontend/src/plugins/StatsWidget.tsx`: react-query (staleTime 5 min),
  sent/received progress bar, top-3 contacts, link to full report page,
  returns `null` when `enabled=false`.
- `web/frontend/src/main.tsx`: `registerSlot('sidebar.panel', StatsWidget,
  {key:'stats-widget'})` at app boot.
- `docs/PLUGIN_DEVELOPMENT.md`: Full developer guide (scaffold walkthrough,
  BaseIntegration hook table, all 4 slots with props + examples, Stats
  end-to-end example, publishing roadmap).

## 3. Spec — Phase 5 chunks

Phase 5 has 3 chunks. Complete them in order. Each chunk should be committed
and pushed before starting the next.

### Chunk 1: PWA overhaul

Install and configure Workbox to replace any hand-rolled service worker.

1. Add `vite-plugin-pwa` to devDependencies.
2. Configure `VitePWA` in `vite.config.ts`:
   - `registerType: 'autoUpdate'`
   - `workbox.runtimeCaching` for `/api/ui/conversations`, `/api/ui/messages`,
     static assets (NetworkFirst for API, CacheFirst for assets).
   - Offline fallback page (renders a "You're offline" banner in the React app).
3. Update `web/static/manifest.json` (or create
   `web/frontend/public/manifest.webmanifest`) with:
   - `name: "chatwire"`, `short_name: "chatwire"`
   - `display: "standalone"`, `theme_color` from the Dracula accent token
   - Icons at 192×192 and 512×512 (reuse existing assets or generate)
4. `<link rel="manifest">` in `web/frontend/index.html`.
5. Background sync stub: if a message send fails while offline, store it in
   IndexedDB and retry on reconnect (use Workbox BackgroundSync).
6. Add `<UpdateBanner>` (already exists) to detect the PWA auto-update event
   and prompt a page reload.
7. Verify: `npm run build` must produce a `dist/sw.js`. Run
   `npx lighthouse --output json dist/index.html` and record the score.
8. No new API endpoints needed.

### Chunk 2: E2E tests + accessibility

1. Install Playwright and `@axe-core/playwright`:
   ```bash
   npx playwright install --with-deps chromium
   npm install --save-dev @playwright/test @axe-core/playwright
   ```
2. Create `web/frontend/playwright.config.ts` with:
   - `testDir: 'e2e/'`
   - `baseURL: 'http://localhost:8723'`
   - `webServer` block that starts the FastAPI dev server if not already up
3. Create `web/frontend/e2e/` test files:
   - `auth.spec.ts`: verify `/app/` redirects to login when unauthenticated
   - `chat.spec.ts`: login → select first conversation → verify messages load →
     type a message → verify it appears (mocked SSE response)
   - `settings.spec.ts`: navigate to `/app/settings` → open Appearance accordion
     → change theme → verify CSS variable changes on `:root`
   - `a11y.spec.ts`: run axe scan on `/app/`, `/app/settings`; assert 0
     critical violations
4. Add `npm run e2e` script to `package.json`.
5. The tests should pass in CI headless mode (they don't require macOS).
   Mock the Python backend with `msw` or Playwright route intercepts — do NOT
   require a live mbair connection.
6. `npm run build && npm test` must still pass after this chunk.

### Chunk 3: Performance + cleanup

1. **Virtualized message list**: Replace the `<div>` loop in `MessageList.tsx`
   with `@tanstack/virtual` (already a TanStack dependency family). Measure
   before/after: the list should render at most ~30 DOM nodes regardless of
   conversation length.
2. **Code splitting**: Make `SettingsPage`, `PopoutPage`, and all plugin slot
   components (`StatsWidget`) lazy-loaded via `React.lazy` + `Suspense`.
   Verify the settings chunk is NOT in the main bundle (`dist/assets/index-*.js`
   should be smaller after splitting).
3. **Lighthouse audit**: Run Lighthouse CLI against the built app. Target:
   Performance ≥ 90, Accessibility ≥ 90, Best Practices ≥ 90. Fix whatever
   blocks those scores (image formats, LCP, unused CSS, etc.).
4. **Remove Jinja2 UI**: Make `/` redirect to `/app/` in `web/main.py`. Keep
   the legacy Jinja2 routes behind a `?legacy=1` query param for the next
   release cycle (don't delete templates yet — just change the default).
5. **Clean up htmx**: Remove `<script src="htmx">` from any template that is
   no longer the default UI. Don't delete templates themselves.
6. **Update README**: Add a "React UI" section explaining `/app/*`, PWA
   install, the slot plugin system. Update the architecture diagram if one
   exists.
7. Commit, push. `npm run build` and `npm test` must still pass.

## 4. Task list

- [x] Chunk 1: chatwire-sdk Python package
- [x] Chunk 2: Frontend plugin slot system
- [x] Chunk 3: Port Stats integration + end-to-end proof
- [ ] Chunk 4 (Phase 5-1): PWA overhaul
- [ ] Chunk 5 (Phase 5-2): E2E tests + accessibility
- [ ] Chunk 6 (Phase 5-3): Performance + cleanup

## 5. Follow-ups (Phase 6+)

- Phase 6: Mobile — React Native + Expo (iOS + Android)
- Phase 7: CI/CD — PyPI publish, macOS DMG, Homebrew tap, GitHub Releases
- Phase 8: Extras — Tauri desktop, Docker, npm wrapper
- Ongoing: version bump + deploy to mbair once Phase 5 QA complete
  (run Lighthouse on mbair's live instance, not just the build)

## 6. Next prompt

```
Read docs/HANDOFF.md — it describes Phase 5 of the React migration (Polish).
Phase 5 has 3 chunks: PWA overhaul, E2E tests + accessibility, and
performance + cleanup. Execute §3 chunks 1 through 3 in order.

Key points:

- Chunk 1 (PWA): Install vite-plugin-pwa, configure Workbox runtime caching,
  update manifest, add background sync stub. Verify dist/sw.js is produced
  and npm run build is clean.

- Chunk 2 (E2E): Install Playwright + @axe-core/playwright. Write e2e/ tests
  covering auth redirect, chat flow, settings theme change, and axe a11y
  scan (0 critical violations). Add npm run e2e script. Tests must use
  Playwright route intercepts — do NOT require a live mbair connection.

- Chunk 3 (Perf): Virtualize MessageList with @tanstack/virtual, lazy-load
  SettingsPage + PopoutPage + StatsWidget, run Lighthouse (target 90+ on
  all categories), make / redirect to /app/ (keep legacy behind ?legacy=1),
  remove htmx from active templates, update README.

Do NOT bump _version.py or deploy to mbair.
Commit each chunk atomically with a descriptive message.
Push to origin main after each commit.

When done with all 3 chunks, update docs/HANDOFF.md:
- Mark all chunks complete in §4
- Update §1 with new state
- Write §6 with the prompt for Phase 6 (Mobile). Read
  docs/master-migration-plan.md for the Phase 6 spec.
```
