# Handoff — Phase 25: Auto Dark/Light Theme + Semantic Color Picker

> Phase 25 Chunk 1 complete. Auto dark/light theme mode shipped.
> v1.14.0. 163 Vitest, 787 pytest.

## Overview

Two complementary features that round out the theme system:

1. **Auto dark/light theme** (#62) — detect the OS `prefers-color-scheme`
   media query and automatically switch between light and dark color schemes.
   Expose a setting: Auto / Light / Dark. ✅ **DONE (Chunk 1)**

2. **Semantic color picker** (#39) — live per-token color editing in
   Settings > Appearance. Each of the 20 color tokens gets a color swatch
   the user can click to open a native `<input type="color">`. Changes apply
   instantly via CSS variable `setProperty()`. A "Reset token" button reverts
   to the current scheme's default.

## Architecture

### Auto dark/light (#62) — SHIPPED

- New config key `theme_mode` ("auto" | "light" | "dark", default "auto")
  stored in `config.json` under the `web` key.
- Backend: `GET /api/ui/settings` returns `{theme_mode}`;
  `PATCH /api/ui/settings` accepts `{theme_mode}` and persists to config.
- Frontend: `useTheme.ts` now manages `themeMode` state with a single
  `useEffect` that:
  - "auto" → adds `window.matchMedia('(prefers-color-scheme: dark)')` listener,
    applies `autoDark` or `autoLight` sub-scheme dynamically.
  - "light" → forces `autoLight` scheme.
  - "dark" → forces `autoDark` scheme.
  - Always writes effective scheme name to `chatwire-theme` localStorage key
    (so `sonner.tsx` continues to work unchanged).
- Settings UI: `ThemeSection` replaced the old dropdown (which had 'auto' as
  an option) with a 3-way segmented control [Auto] [Light] [Dark], followed
  by mode-appropriate sub-scheme pickers.
- `allSchemes` reduced from 21 → 20 (removed the now-redundant 'auto' entry).
- `test-setup.ts` got a `window.matchMedia` stub for jsdom compatibility.

### Semantic color picker (#39) — NEXT

- In Settings > Appearance > Colors section, below the scheme selector,
  add a grid of 20 color swatches — one per CSS variable.
- Each swatch: a small colored square (current value) + token name label.
  Clicking opens a `<input type="color">` (hidden, triggered via ref).
- `onChange`: call `document.documentElement.style.setProperty(token, color)`.
- "Reset" (×) button next to each: remove the inline override so the scheme
  default shows through.
- "Save overrides as theme" button at bottom: calls the existing
  save-as-new-theme flow with the current overrides pre-populated.
- No new API needed — purely frontend CSS variable manipulation.

## Chunks

### Chunk 1: Auto dark/light theme ✅

1. Added `theme_mode` to config via `GET`/`PATCH /api/ui/settings`.
2. Updated `useTheme.ts`: themeMode state, matchMedia listener, setThemeMode.
3. Updated ThemeSection: 3-way segmented control replaces dropdown.
4. Tests updated: 21→20 scheme count, setTheme→setThemeMode, matchMedia stub.

### Chunk 2: Semantic color picker

1. Add `ColorTokenEditor` component:
   - Props: `token: string, label: string, defaultValue: string`
   - Shows swatch square + label + hidden `<input type="color">` + Reset (×).
   - `onClick` on swatch triggers the hidden input's click.
   - `onChange` sets CSS variable inline.
   - `onReset` removes the inline override.
2. Add `ColorTokenGrid` to SettingsPage Appearance tab:
   - Import the 20 token names from a constant (same list used in export).
   - Render `ColorTokenEditor` for each.
   - Add "Save overrides as theme" button at bottom.
3. Run build + tests. Commit. Push.

## 1. State

- **mbair**: v1.14.0. Loop script auto-deploys from git after each session.
- **Tests**: 163 Vitest, 787 pytest.
- **Phase 25 Chunk 1**: Complete and pushed (commit 8d95a91).

## 2. Task list

- [x] Phase 24 Chunk 1: Decoration CSS variables + wire into components
- [x] Phase 24 Chunk 2: Theme package loading from ~/.chatwire/themes/
- [x] Phase 24 Chunk 3: Settings UI — decoration editor + theme pack selector
- [x] Phase 24 Chunk 4: Theme export/import + "Save as New Theme"
- [x] Phase 25 Chunk 1: Auto dark/light theme (3-way mode setting)
- [ ] Phase 25 Chunk 2: Semantic color picker (20-token live editor)

## 3. Follow-ups (not in this phase)

- #20 Automation engine + #28 trigger grammar
- #27 MQTT output
- #44 Apprise notification plugin
- #53 Hiatus mode + reminders
- #38 Photo CDN
- #36 Pinnable settings
- #65 Offline mode (service worker caching)
- #64 Mark seen on scroll refinements
- #63 API key rescope
- #41 Demo app on chatwire.app
- #73 Audio alerts — editable sounds, sound packs
- #21, #22, #24 Documentation, Discord
- #1 Mac DMG, #2 Custom marketplaces

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 25 — Auto Dark/Light Theme + Semantic Color Picker.
  Phase 25 Chunk 1 complete. v1.14.0. 163 Vitest, 787 pytest.

PRIORITY: Phase 25 Chunk 2 — Semantic color picker (20-token live editor).

BACKGROUND: The existing theme system stores CSS variables in themes.css.
  The 20 color tokens are the semantic vars (--background, --foreground,
  --primary, --secondary, etc.) used across all components.
  The ThemeExportSection in SettingsPage.tsx already serializes these tokens
  for export. Use the same list of token names for the color picker grid.

STEP 1: Read web/frontend/src/pages/SettingsPage.tsx around the
  ThemeExportSection (search for "Export current theme") to find the
  list of 20 CSS variable names used there.

STEP 2: Create a new component `ColorTokenEditor` in SettingsPage.tsx
  (or a separate file if large):
    interface ColorTokenEditorProps {
      token: string    // e.g. "--background"
      label: string    // e.g. "Background"
    }
  - Reads current computed value via getComputedStyle(document.documentElement)
    .getPropertyValue(token).trim()
  - Shows: colored swatch square (16×16) + label + hidden <input type="color">
    + "×" reset button
  - Clicking swatch opens the hidden input (via useRef + .click())
  - input onChange: document.documentElement.style.setProperty(token, color)
  - Reset button onClick: document.documentElement.style.removeProperty(token)
  - Track dirty state (whether this token has an inline override) so the
    reset button is shown only when there is one

STEP 3: Add `ColorTokenGrid` section in the Appearance accordion:
  - A grid (grid-cols-2 or grid-cols-3) of ColorTokenEditor components
  - A "Save overrides as theme" button at the bottom that opens the existing
    save-as-new-theme dialog (or calls the existing ThemeExportSection's
    save-as-new logic) with the current inline overrides pre-populated.
  - Place this section between "Color Scheme" and "Decorations" in the
    Appearance accordion.

STEP 4: npm --prefix web/frontend run build && npm --prefix web/frontend test -- --run
  Fix any errors.

STEP 5: python3 -m pytest tests/ --tb=short -q
  Fix any failures.

STEP 6: git add + commit "feat: Phase 25 Chunk 2 — semantic color token editor"
  git push

STEP 7: Update docs/HANDOFF.md: mark Chunk 2 done, write Phase 26 as next.
  Commit + push the HANDOFF update.

NOTE: Run pytest as: python3 -m pytest tests/ --tb=short -q
Shell quirks: use npm --prefix, no source/., no cd&&cmd.
The loop script auto-deploys via pip install from git after each session.
```
