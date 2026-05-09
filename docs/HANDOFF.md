# Handoff — React Migration Phase 7: CI/CD Pipeline

> Phases 1-6 complete. Full PWA overhaul, Playwright E2E tests, axe a11y
> scans, virtualised message list, code splitting, / → /app/ redirect,
> React Native + Expo mobile app (iOS + Android), shared TypeScript client
> library. npm build clean, all 17 Vitest tests passing.

## 1. State

- **PyPI**: chatwire 1.6.0 (no version bump — Phases 5-6 were internal/dev only).
- **mbair**: running 1.6.0, healthz green. No deploy needed until Phase 7 ships.
- **Tests**: 17 Vitest unit tests passing (web). Mobile: 4 Jest test files written
  (ServerConfigScreen, ConversationListScreen, ComposeBox, useServerEvents).
  Mobile tests require `npm install` inside packages/mobile/ before running —
  node_modules not committed.
- **React build**: clean. dist/sw.js produced by VitePWA. Code-split chunks:
  SettingsPage (27 KB), PopoutPage (1.4 KB), StatsWidget (2.1 KB) — main
  bundle 315 KB gzip ~100 KB.
- **Mobile app**: Phase 6 complete — all 5 chunks committed and pushed.
  Expo ~53 + React Native 0.79. Does not require `npm install` in CI until
  mobile-preview.yml is un-stubbed.
- **Default UI**: `/` redirects to `/app/` (RedirectResponse 302).
  Legacy Jinja2/htmx UI preserved at `/?legacy=1`.

## 2. What shipped in Phase 6 (this session)

All 5 chunks committed and pushed to origin main.

### Chunk 1 (Phase 6-1): Shared package + Expo scaffold (commit 793deec)
- `packages/shared/` (@chatwire/shared):
  - `src/types.ts` — Conversation (HandleConversation | GroupConversation),
    Message, Attachment, LinkPreview, ServerSettings, PushSubscribePayload
  - `src/api.ts` — ChaiwireClient: constructor(baseUrl, credentials),
    healthz(), getConversations(), getMessages(handle, opts),
    getOlderMessages(), sendMessage(), getSettings(), subscribePush(),
    eventsUrl(), attachmentUrl()
  - `src/index.ts` — barrel export
  - `package.json` (@chatwire/shared), `tsconfig.json`
- `packages/mobile/`:
  - `package.json` — Expo ~53, React Native 0.79, react-navigation v7,
    expo-notifications, expo-haptics, expo-image, expo-video, jest-expo
  - `app.json` — name/slug "chatwire", bundle ID dev.chatwire.app,
    Dracula splash background #282a36
  - `tsconfig.json` — @chatwire/shared path alias
  - `babel.config.js` — babel-preset-expo + module-resolver alias
  - `App.tsx` — AsyncStorage check → ServerConfig or Main
  - `src/state/AppStateContext.tsx` — ChaiwireClient + serverUrl context
  - `src/navigation/RootNavigator.tsx` — ServerConfig / Main stack
  - `src/navigation/MainTabNavigator.tsx` — bottom tabs (Chats + Settings),
    ChatsStack (ConversationList → MessageList)
  - `src/theme/colors.ts` — Dracula color tokens

### Chunk 2 (Phase 6-2): Core mobile UI (commit 2af80d1)
- **ServerConfigScreen**: URL + password form, healthz() ping, AsyncStorage save
- **ConversationListScreen**: FlatList pull-to-refresh, unread badge, avatar
  initials, tap → MessageList, SSE-triggered re-fetch
- **MessageListScreen**: inverted FlatList, load-older pagination, long-press
  action sheet (iOS ActionSheetIOS / Android Alert), Share API, haptics
- **SettingsScreen**: server URL, Disconnect button, haptic toggle, app version
- **ComposeBox**: multiline input, disabled send when empty, haptic on send,
  camera/gallery stub
- **MessageBubble**: from_me alignment, sender name (groups), image/video/file,
  timestamp, long-press delegation
- Tests: ServerConfigScreen, ConversationListScreen, ComposeBox (jest-expo)

### Chunk 3 (Phase 6-3): Real-time + notifications (commit 0bab710)
- **useServerEvents**: SSE via EventSource, polling fallback (15s), exponential
  back-off reconnect (1s→30s), cleanup on unmount
- **usePushNotifications**: permission request, Android channel, Expo push token
  → POST /push/subscribe, notification tap handler
- **useBackgroundFetch**: TaskManager task registration (15min), stub body
  returns NoData, silently ignored in Expo Go
- Tests: useServerEvents (FakeEventSource) — connect, message, reconnect, unmount

### Chunk 4 (Phase 6-4): Media + polish (commit 7c8e86f)
- **ImageViewer**: full-screen Modal, expo-image, pinch-to-zoom (Reanimated +
  gesture-handler), pan, double-tap zoom, spring reset, Share button
- **VideoPlayer**: expo-video useVideoPlayer, thumbnail → expand player,
  allowsFullscreen, allowsPictureInPicture, collapse button
- Haptics wired into ComposeBox (send) and MessageListScreen (long-press)
- Dracula tokens from src/theme/colors.ts used throughout

### Chunk 5 (Phase 6-5): Build + distribute (commit 2211672)
- **eas.json**: development / preview / production profiles; iOS simulator +
  Android APK for preview; autoIncrement build numbers for production
- **docs/MOBILE_DISTRIBUTE.md**: local dev, iOS simulator, Android APK,
  TestFlight one-time setup, Play Store, GitHub Releases, app icon table, OTA
- **.github/workflows/mobile-preview.yml**: stub workflow (EAS steps commented
  out; add EXPO_TOKEN secret to un-stub)
- **README.md**: "Mobile App" section — download, connect, features, build from
  source, repo layout; repo layout updated with packages/shared + packages/mobile

## 3. Spec — Phase 7 (CI/CD Pipeline)

Phase 7: one git tag produces all distribution artifacts automatically.

### Chunk 1: Enhanced publish workflow

Goal: `git tag v1.7.0 && git push --tags` triggers everything.

1. **Extend `.github/workflows/publish.yml`** (or create it):
   - Trigger: `on: push: tags: ['v*']`
   - Job 1: Build React frontend
     - `npm ci && npm run build` in `web/frontend/`
     - Output: `web/frontend/dist/`
   - Job 2: Build Python wheel (depends on Job 1)
     - `pip install build && python -m build`
     - The wheel already includes the frontend bundle (check `pyproject.toml`
       `[tool.hatch.build]` or `MANIFEST.in` — confirm the `dist/` is packaged)
     - Confirm with `twine check dist/*`
   - Job 3: Publish to PyPI
     - Use existing OIDC trusted publisher (no API key secret needed)
     - `pypa/gh-action-pypi-publish@release/v1`
   - Job 4: Create GitHub Release
     - `softprops/action-gh-release@v2`
     - Changelog: extract from CHANGELOG.md or use `git log` between tags
     - Attach: `dist/*.whl`, `dist/*.tar.gz`
   - Job 5: Auto-PR to homebrew-tap
     - Clone `allenbina/homebrew-tap`
     - Update `Formula/chatwire.rb` — bump `version` + `sha256`
     - Open a PR (or push directly if tap is owned by same account)
     - Use `dawidd6/action-homebrew-bump-formula@v3` or a shell script

2. **Verify pyproject.toml packages the React build**:
   - Check `[tool.hatch.build.targets.wheel]` → `include` covers `web/frontend/dist/`
   - Or check `MANIFEST.in` for `recursive-include web/frontend/dist *`
   - If missing, add the include rule

3. **CHANGELOG.md**: create if absent. Follow Keep a Changelog format.
   Add an `[Unreleased]` section with Phase 5-6 changes.

### Chunk 2: macOS DMG + code signing (requires Apple Developer account)

1. Install `briefcase` via pyproject.toml dev deps or CI step.
2. `pyproject.toml` `[tool.briefcase]` section:
   - `app_id = "dev.chatwire.app"`, `bundle_name = "chatwire"`
   - macOS target: `python-build-standalone` bundled runtime
   - Icons: `resources/icon.icns` (convert from icon-512.png)
3. GH Actions job (macOS runner):
   - `briefcase build macOS`
   - Code sign with Apple Developer cert (P12 in GitHub secret)
   - `xcrun notarytool submit` for notarization
   - Upload `.dmg` to GitHub Release
4. Requires secrets: `APPLE_DEVELOPER_CERT_P12`, `APPLE_DEVELOPER_CERT_PASSWORD`,
   `APPLE_NOTARIZE_APPLE_ID`, `APPLE_NOTARIZE_TEAM_ID`, `APPLE_NOTARIZE_PASSWORD`
5. Note in docs: Apple Developer account required ($99/year). DMG build is
   optional — PyPI/Homebrew remain the primary install paths.

## 4. Task list

- [x] Chunk 1: chatwire-sdk Python package
- [x] Chunk 2: Frontend plugin slot system
- [x] Chunk 3: Port Stats integration + end-to-end proof
- [x] Chunk 4 (Phase 5-1): PWA overhaul
- [x] Chunk 5 (Phase 5-2): E2E tests + accessibility
- [x] Chunk 6 (Phase 5-3): Performance + cleanup
- [x] Chunk 7 (Phase 6-1): Mobile scaffold + shared package
- [x] Chunk 8 (Phase 6-2): Core mobile UI
- [x] Chunk 9 (Phase 6-3): Real-time + notifications
- [x] Chunk 10 (Phase 6-4): Media + polish
- [x] Chunk 11 (Phase 6-5): Build + distribute
- [ ] Chunk 12 (Phase 7-1): Enhanced publish workflow
- [ ] Chunk 13 (Phase 7-2): macOS DMG + code signing

## 5. Follow-ups (Phase 7+)

- Phase 7: CI/CD — PyPI publish, macOS DMG, Homebrew tap, GitHub Releases
- Phase 8: Extras — Tauri desktop, Docker, npm wrapper
- Ongoing: version bump + deploy to mbair once Phase 7 publish workflow ships
- Ongoing: un-stub `.github/workflows/mobile-preview.yml` (add EXPO_TOKEN secret)
- Ongoing: remove `?legacy=1` Jinja2/htmx UI after Phase 6 release cycle
- Ongoing: run Lighthouse on mbair's live instance (skip here — headless)
- Note: E2E tests (`npm run e2e`) run in headless Chromium (Playwright route
  intercepts, no live FastAPI). Run from `web/frontend/`. Expect ~30s.
- Note: Mobile tests require `npm install` inside packages/mobile/ first
  (node_modules not committed). Run: `cd packages/mobile && npm install && npm test`

## 6. Next prompt

```
Read docs/HANDOFF.md — it describes Phase 7 of the React migration (CI/CD).
Phase 7 has 2 chunks: enhanced publish workflow and macOS DMG + code signing.
Execute §3 Chunk 1 (enhanced publish workflow) in this session.

Key points:

- Trigger: on push to tags matching v*
- Job 1: npm ci + npm run build in web/frontend/
- Job 2 (depends on 1): python -m build, twine check
- Job 3 (depends on 2): pypa/gh-action-pypi-publish (OIDC trusted publisher,
  no API key secret)
- Job 4: softprops/action-gh-release — attach .whl + .tar.gz, extract
  changelog from CHANGELOG.md
- Job 5: update Homebrew tap formula (bump version + sha256, open PR or
  push to allenbina/homebrew-tap)

Before writing the workflow, check:
  1. pyproject.toml — confirm web/frontend/dist/ is included in the wheel.
     If not, add the include rule.
  2. .github/workflows/ — check if publish.yml already exists (may be a
     skeleton from earlier phases). Extend rather than replace.
  3. CHANGELOG.md — create with [Unreleased] section if absent.

Do NOT bump _version.py or deploy to mbair in this session.
Commit each chunk atomically with a descriptive message.
Push to origin main after each commit.

When done, update docs/HANDOFF.md:
- Mark Chunk 12 complete in §4
- Update §1 with new state
- Write §6 with the prompt for the next session (Chunk 13: macOS DMG or
  Phase 8 if DMG requires Apple Developer account interaction).
```
