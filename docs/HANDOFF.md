# Handoff — Phase 14: Per-theme Custom CSS Scoping

> All plugin sandbox chunks (1, 2, 3) shipped in Phase 11.
> Phase 12 (HSL theme system), Phase 13 (media Show all),
> and Phase 14 (custom CSS scoping) are committed, pushed, and deployed.

## 1. State

- **mbair**: DEPLOYED — Phase 14 (custom CSS) live.
  - Frontend dist SCP'd; `web/api_ui.py` also SCP'd to package dir.
  - Health check: `{"ok":true,"version":"1778440545","release":"1.11.0"}`.
- **Tests**: 132 green (91aa0cf).
- **Last commit**: `91aa0cf` — feat(theme): Phase 14 — per-theme custom CSS scoping.

## 2. What shipped last session (91aa0cf)

### Phase 14 — Per-theme custom CSS scoping

- **Problem**: Users had no way to inject custom CSS from the UI, even though the
  backend `POST /api/settings/custom_css` endpoint and `_selected_custom_css()` helper
  already existed (orphaned from an earlier session).
- **Fix**:
  - **`web/api_ui.py`**: Added `GET /api/ui/settings/custom_css` endpoint (mirrors
    the accent_color pattern; returns `{ custom_css: "" }`).
  - **`web/frontend/src/hooks/useTheme.ts`**: Added `applyCustomCss()` (injects a
    `<style id="chatwire-custom-css">` after all theme CSS), `persistCustomCss()`,
    `customCss` state, server-reconcile on mount, and `setCustomCss()` action.
  - **`web/frontend/src/pages/SettingsPage.tsx`**: Added "Custom CSS" subsection in
    the Appearance accordion — a monospace textarea, Save/Clear buttons, and hint text
    explaining `[data-theme="X"] { }` scoping syntax.
  - **`useTheme.test.ts`**: 7 new tests (`applyCustomCss` + `useTheme.setCustomCss`).
    132 tests total (up from 125).
- Visual QA requires mbair GUI — note for Allen: check Appearance → Custom CSS in
  settings; verify a `[data-theme="dracula"] {}` rule takes effect when Dracula is active.

## 3. Task list — Phase 14

- [x] Add GET /api/ui/settings/custom_css to api_ui.py
- [x] Add applyCustomCss() + customCss state to useTheme.ts
- [x] Add Custom CSS editor to SettingsPage Appearance section
- [x] Add Vitest tests (7 new tests, 132 total)
- [x] npm run build (clean)
- [x] Deploy frontend dist + api_ui.py to mbair, health check passes
- [x] Verify GET /api/ui/settings/custom_css live on mbair

## 4. Other follow-ups (not yet done)

- Custom favicon for React SPA (a2ad688 updated `web/static/favicon.svg` for old
  Jinja2 UI; PWA icons in `web/frontend/public/icons/` may need a matching update)
- Visual QA of themes + custom CSS on mbair (requires GUI — note for Allen)

## 6. Next prompt

```
Read docs/HANDOFF.md in full.

STATE: Phase 14 (per-theme custom CSS scoping) is committed, pushed, and deployed.
  132 tests green. Health check passes.

STEP 1: Pick a follow-up from §4 or any quality improvement worth shipping.
  Options:
    a) Update PWA icons (web/frontend/public/icons/) to match the new "c" favicon
       from web/static/favicon.svg (requires generating 192×192 and 512×512 PNGs)
    b) Any other polish or bug fix you can identify by reading the code

STEP 2: Build + test (npm run build && npm test -- --run).
  If green, deploy:
    SITE="/Users/allen/.local/pipx/venvs/chatwire/lib/python3.14/site-packages/web"
    ssh mbair "rm -rf $SITE/frontend/dist"
    scp -r web/frontend/dist mbair:"$SITE/frontend/dist"
    # If any Python files changed, also:
    # scp web/<file>.py mbair:"$SITE/<file>.py"
    ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web"
    ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"

STEP 3: Update HANDOFF.md and push.
```
