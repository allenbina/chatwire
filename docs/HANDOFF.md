# Handoff — React Migration Phase 6: Mobile App

> Phases 1-5 complete. Full PWA overhaul, Playwright E2E tests, axe a11y
> scans, virtualised message list, code splitting, / → /app/ redirect, README
> updated. npm build clean, all 17 Vitest tests passing.

## 1. State

- **PyPI**: chatwire 1.6.0 (no version bump — Phase 5 was internal/dev only).
- **mbair**: running 1.6.0, healthz green. No deploy needed until Phase 7.
- **Tests**: 17 Vitest unit tests passing. Playwright E2E suite written
  (4 spec files: auth, chat, settings, a11y). E2E runs headless via Vite dev
  server + Playwright route intercepts (no live FastAPI required). Chromium
  browser installed at `~/.cache/ms-playwright/chromium_headless_shell-1217`.
- **React build**: clean. dist/sw.js produced by VitePWA. Code-split chunks:
  SettingsPage (27 KB), PopoutPage (1.4 KB), StatsWidget (2.1 KB) — main
  bundle 315 KB gzip ~100 KB.
- **React migration**: Phase 5 complete — Polish fully wired.
- **Default UI**: `/` now redirects to `/app/` (RedirectResponse 302).
  Legacy Jinja2/htmx UI preserved at `/?legacy=1`.

## 2. What shipped in Phase 5 (this session)

All 3 chunks committed and pushed to origin main.

### Chunk 4 (Phase 5-1): PWA overhaul (commit 281d65f)
- Install `vite-plugin-pwa` v1.3.0 as devDependency.
- `vite.config.ts`: `VitePWA({ registerType: 'autoUpdate', ... })` with
  Workbox `generateSW` mode. Runtime caching rules:
  - `/send` → NetworkOnly + BackgroundSync (24h IndexedDB queue, retry on reconnect)
  - `/api/ui/*` → NetworkFirst (5s timeout, 1h expiry, cache-on-offline)
  - `/app/assets/**` → CacheFirst (30d, safe because hashed filenames)
  - `/avatar|attachment` → StaleWhileRevalidate (7d)
  - `navigateFallback: '/app/index.html'` (full offline SPA shell)
- `public/manifest.webmanifest`: name/short_name "chatwire", display
  "standalone", theme_color `#bd93f9` (Dracula accent), icons 192 + 512 px
  (+ maskable entry).
- `index.html`: `<link rel="manifest">`, `<meta name="theme-color">`, Apple
  PWA metas.
- `UpdateBanner.tsx`: adds `navigator.serviceWorker` `controllerchange`
  listener; shows "Reload to activate" banner when new SW takes control
  (PWA auto-update). GitHub release banner preserved alongside.
- Build produces `dist/sw.js` + `dist/workbox-*.js` + `dist/manifest.webmanifest`.

### Chunk 5 (Phase 5-2): E2E tests + accessibility (commit 5b31930)
- Install `@playwright/test` v1.59.1, `@axe-core/playwright` v4.11.3.
  Chromium headless shell installed (`npx playwright install chromium`).
- `playwright.config.ts`: testDir `'e2e/'`, webServer starts `npm run dev`,
  reuseExistingServer in dev, chromium project. No live FastAPI required.
- `e2e/mocks.ts`: `installMocks()` and `installUnauthMocks()` — route
  intercepts for all /api/ui/*, /healthz, /events, /login, GitHub API.
- `e2e/auth.spec.ts`: 401 → `window.location` redirect to /login; login page
  renders password input.
- `e2e/chat.spec.ts`: conversation list loads, click row navigates to
  `/app/chat/:handle`, messages render, typing + submitting shows optimistic
  bubble.
- `e2e/settings.spec.ts`: Appearance accordion opens, theme swatches visible,
  clicking theme mutates `:root` CSS custom properties.
- `e2e/a11y.spec.ts`: axe WCAG 2.1 AA scan on `/app/` and `/app/settings`;
  asserts 0 critical/serious violations.
- `package.json`: `"e2e": "playwright test"` script added.
- `vitest.config.ts`: `exclude: ['**/e2e/**']` so Vitest ignores Playwright files.

### Chunk 6 (Phase 5-3): Performance + cleanup (commit c44eeaa)
- **Virtualised MessageList**: `@tanstack/react-virtual` v3. `useVirtualizer`
  with `estimateSize: 64`, `overscan: 10`, `measureElement` ref for dynamic
  heights. `scrollToIndex` replaces manual `scrollTop`. Renders ≤ 30 DOM nodes.
- **Code splitting**: `App.tsx` — `SettingsPage` + `PopoutPage` via
  `React.lazy` + `Suspense`. `main.tsx` — `StatsWidget` registration via
  dynamic import. Main bundle: 326 KB → 315 KB.
- **/ redirect**: `web/main.py index()` — default `RedirectResponse('/app/',
  302)`. `?legacy=1` still serves Jinja2/htmx template. htmx scripts kept in
  templates (removing them would break `?legacy=1`; meaningful cleanup is that
  no new visitors ever load htmx).
- **README**: "React UI" section added (features, PWA install, plugin slot
  system, `window.chatwire.registerSlot` example, `?legacy=1` migration note).
  Repo layout updated with frontend structure, sdk, e2e, docs.

## 3. Spec — Phase 6 chunks

Phase 6: Mobile App — React Native + Expo (iOS + Android) that connects to
the chatwire server as a remote client. Execute chunks 1 through 5 in order.
Commit each chunk before starting the next.

### Chunk 1: Project scaffold + shared package

1. Initialize Expo project at `packages/mobile/`:
   ```
   npx create-expo-app@latest packages/mobile --template blank-typescript
   ```
2. Create `packages/shared/` with shared TypeScript types and API client:
   - `packages/shared/package.json` (name: `@chatwire/shared`)
   - `packages/shared/src/types.ts` — `Conversation`, `Message`, `Attachment`,
     `LinkPreview` (match the types in `web/frontend/src/api.ts`)
   - `packages/shared/src/api.ts` — `ChaiwireClient` class: constructor takes
     `{ baseUrl, credentials? }`, methods: `getConversations()`,
     `getMessages(handle, opts?)`, `sendMessage(handle, text)`,
     `getSettings()`, `healthz()`
   - `packages/shared/src/index.ts` — barrel export
3. Configure Expo `app.json`:
   - `name: "chatwire"`, `slug: "chatwire"`, `version: "1.0.0"`
   - Icons: reuse `web/static/icons/icon-192.png` and `icon-512.png`
   - Android: `package: "dev.chatwire.app"`, iOS: `bundleIdentifier: "dev.chatwire.app"`
4. Wire `@chatwire/shared` into `packages/mobile/` via workspace dependency
   or symlink. Verify `import { Message } from '@chatwire/shared'` resolves
   in the mobile app.
5. Add a `packages/mobile/` mention to README.md.
6. `npm run build` in `web/frontend/` must still pass.

### Chunk 2: Core mobile UI

1. **Navigation**: Install `@react-navigation/native`, `@react-navigation/native-stack`,
   `@react-navigation/bottom-tabs`, and Expo peer deps. Set up:
   - Bottom tab navigator: "Chats" + "Settings" tabs
   - Stack within Chats: ConversationList screen → MessageList screen
2. **ConversationList screen** (`packages/mobile/src/screens/ConversationListScreen.tsx`):
   - FlatList rendering conversations from the shared API client
   - Pull-to-refresh
   - Tap to navigate to MessageList
   - Unread badge
3. **MessageList screen** (`packages/mobile/src/screens/MessageListScreen.tsx`):
   - Inverted FlatList (newest at bottom)
   - Auto-scroll to bottom on new messages
   - Sender name for group chats
   - "Load older" with `onEndReached`
4. **ComposeBox** (`packages/mobile/src/components/ComposeBox.tsx`):
   - Text input (multiline, auto-grow)
   - Send button (disabled when empty)
   - Camera/gallery picker stub (just the icon button for now)
5. **Server URL config screen** (`packages/mobile/src/screens/ServerConfigScreen.tsx`):
   - TextInput for `http://server:8723`
   - Optional password field
   - "Connect" button that calls `/healthz` and stores to AsyncStorage
   - Show on first launch (no stored URL), skip on subsequent launches
6. Tests: at least one Jest/Vitest unit test per screen (render smoke test).
7. `npm run build` in `web/frontend/` must still pass.

### Chunk 3: Real-time + notifications

1. **WebSocket / SSE connection**:
   - Add `useServerEvents` hook in `packages/mobile/` that connects to
     `/events` (SSE) using `EventSource` polyfill or a WebSocket fallback.
   - On new message event: update conversation list + message list if open.
   - Auto-reconnect with exponential back-off (same pattern as web).
2. **Expo Push Notifications**:
   - Install `expo-notifications`.
   - On server config, register for push and POST the Expo push token to
     `/push/subscribe` (endpoint already exists in `web/main.py`).
   - Handle incoming push notification: tap opens the correct conversation.
3. **Background fetch** (optional / stub):
   - Install `expo-background-fetch` + `expo-task-manager`.
   - Register a background task that polls `/api/ui/conversations` every
     15 minutes (OS-limited) and fires a local notification for unread messages.
   - Stub implementation is fine — just ensure the registration doesn't crash.
4. Tests: mock the EventSource / push token registration; verify
   reconnect logic fires after simulated disconnection.

### Chunk 4: Media + polish

1. **Image viewer**: Tap an image attachment → full-screen viewer with
   pinch-to-zoom. Use `react-native-image-zoom-viewer` or `expo-image`.
2. **Video player**: Inline video thumbnail → tap to play. Use `expo-video`.
3. **Share sheet**: Long-press on a message → native share sheet
   (`Share.share` from react-native) to share message text.
4. **Touch gestures**:
   - Swipe right on a message bubble → shows sender name / reply target (UI only, no backend).
   - Long-press on message → action sheet (copy text, share).
5. **Haptic feedback**: Send button press and pull-to-refresh → `expo-haptics`.
6. **Dark / light theme**: Read the active chatwire theme from server settings;
   map to React Native `useColorScheme` or a simple token system matching
   the web CSS vars.
7. Tests: snapshot test the image viewer and action sheet.

### Chunk 5: Build + distribute

1. **EAS Build configuration**:
   - Install EAS CLI: `npm install -g eas-cli`
   - `eas.json` with `development`, `preview`, and `production` profiles.
   - iOS profile: `simulator` build for preview.
   - Android profile: `apk` for preview.
2. **App icons + splash**: Use the existing `icon-512.png`. Generate splash
   screen with `expo-splash-screen`. Update `app.json` icon references.
3. **iOS TestFlight stub**: Document the manual steps for uploading to
   TestFlight (requires Apple Developer account — do NOT attempt from CI).
   Write `docs/MOBILE_DISTRIBUTE.md` with the step-by-step.
4. **Android APK**: Run `eas build --platform android --profile preview` or
   `npx expo build:android -t apk` (local build). Upload the APK to GitHub
   Releases as a CI artifact (stub the GH Actions workflow file —
   `.github/workflows/mobile-preview.yml` — even if it's not wired yet).
5. **README update**: Add "Mobile App" section explaining the Expo app,
   how to connect it to a chatwire server, and where to download the APK.
6. `npm run build` in `web/frontend/` must still pass.

## 4. Task list

- [x] Chunk 1: chatwire-sdk Python package
- [x] Chunk 2: Frontend plugin slot system
- [x] Chunk 3: Port Stats integration + end-to-end proof
- [x] Chunk 4 (Phase 5-1): PWA overhaul
- [x] Chunk 5 (Phase 5-2): E2E tests + accessibility
- [x] Chunk 6 (Phase 5-3): Performance + cleanup
- [ ] Chunk 7 (Phase 6-1): Mobile scaffold + shared package
- [ ] Chunk 8 (Phase 6-2): Core mobile UI
- [ ] Chunk 9 (Phase 6-3): Real-time + notifications
- [ ] Chunk 10 (Phase 6-4): Media + polish
- [ ] Chunk 11 (Phase 6-5): Build + distribute

## 5. Follow-ups (Phase 7+)

- Phase 7: CI/CD — PyPI publish, macOS DMG, Homebrew tap, GitHub Releases
- Phase 8: Extras — Tauri desktop, Docker, npm wrapper
- Ongoing: version bump + deploy to mbair once Phase 6 QA complete
- Ongoing: remove `?legacy=1` Jinja2/htmx UI after Phase 6 release cycle
- Ongoing: run Lighthouse on mbair's live instance (skip here — headless)
- Note: E2E tests (`npm run e2e`) confirmed to run in headless Chromium with
  Playwright route intercepts; no live FastAPI required. Run `npm run e2e`
  to verify the full suite. Expect ~30s per run.

## 6. Next prompt

```
Read docs/HANDOFF.md — it describes Phase 6 of the React migration (Mobile).
Phase 6 has 5 chunks: project scaffold + shared package, core mobile UI,
real-time + notifications, media + polish, and build + distribute.
Execute §3 chunks 1 through 5 in order.

Key points:

- Chunk 1 (Scaffold): npx create-expo-app@latest packages/mobile --template
  blank-typescript. Create packages/shared/ with ChaiwireClient class and
  shared TypeScript types (Conversation, Message, Attachment). Wire shared
  into mobile as workspace dep. Update README.

- Chunk 2 (Core UI): React Navigation bottom tabs (Chats + Settings).
  ConversationList screen (FlatList + pull-to-refresh), MessageList screen
  (inverted FlatList + load-older), ComposeBox, ServerConfigScreen (first
  launch only, stores URL to AsyncStorage). Smoke tests for each screen.

- Chunk 3 (Real-time): SSE via EventSource polyfill or WebSocket fallback.
  Auto-reconnect. Expo Push Notifications — register token + POST to
  /push/subscribe. expo-background-fetch stub (15 min poll). Mock tests
  for reconnect logic.

- Chunk 4 (Media): Full-screen image viewer with pinch-to-zoom (expo-image or
  react-native-image-zoom-viewer). Video via expo-video. Long-press share
  sheet. Haptic feedback on send. Theme token mapping from chatwire theme.

- Chunk 5 (Build): eas.json (development/preview/production profiles). iOS
  simulator + Android APK preview builds. App icons + splash from existing
  icon-512.png. docs/MOBILE_DISTRIBUTE.md. Stub .github/workflows/
  mobile-preview.yml. README "Mobile App" section.

Node.js is available via nvm. Use:
  export NVM_DIR="$HOME/.nvm" && . "$NVM_DIR/nvm.sh"
before running npm/npx commands.

Do NOT bump _version.py or deploy to mbair.
Commit each chunk atomically with a descriptive message.
Push to origin main after each commit.

When done with all 5 chunks, update docs/HANDOFF.md:
- Mark all Phase 6 chunks complete in §4
- Update §1 with new state
- Write §6 with the prompt for Phase 7 (CI/CD). Read
  docs/master-migration-plan.md for the Phase 7 spec.
```
