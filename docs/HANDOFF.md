# Handoff — Phase 25: Auto Dark/Light Theme + Semantic Color Picker

> Phase 24 complete. Complete theme system — decoration slots, theme packages,
> export/import, save-as-new-theme — all shipped.
> v1.14.0. 163 Vitest, 787 pytest.

## Overview

Two complementary features that round out the theme system:

1. **Auto dark/light theme** (#62) — detect the OS `prefers-color-scheme`
   media query and automatically switch between light and dark color schemes.
   Expose a setting: Auto / Light / Dark.

2. **Semantic color picker** (#39) — live per-token color editing in
   Settings > Appearance. Each of the 20 color tokens gets a color swatch
   the user can click to open a native `<input type="color">`. Changes apply
   instantly via CSS variable `setProperty()`. A "Reset token" button reverts
   to the current scheme's default.

## Architecture

### Auto dark/light (#62)

- New config key: `theme_auto` (bool, default true) + `theme_mode`
  ("auto" | "light" | "dark", default "auto").
- Frontend: `useTheme.ts` already manages `data-theme` on `<html>`.
  Add a `window.matchMedia('(prefers-color-scheme: dark)')` listener.
  When mode is "auto", mirror the OS preference. When "light" or "dark",
  force that scheme regardless.
- Settings UI: replace the existing Light/Dark toggle with a 3-way segmented
  control (Auto / Light / Dark).
- Persist via `PATCH /api/ui/settings` (existing endpoint).

### Semantic color picker (#39)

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

### Chunk 1: Auto dark/light theme

1. Add `theme_mode` to config schema + `ConfigModel` (default "auto").
2. Update `useTheme.ts`:
   - Accept `themeMode: "auto" | "light" | "dark"` from settings.
   - On "auto": add `matchMedia` listener, set scheme from OS.
   - On "light"/"dark": force that scheme.
3. Update Settings UI: replace Light/Dark toggle with Auto/Light/Dark
   segmented control.
4. `PATCH /api/ui/settings` already handles arbitrary config keys — no
   backend change needed beyond schema.
5. Run build + tests. Commit. Push.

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
- **Phase 24**: All 4 chunks complete and pushed.

## 2. Task list

- [x] Phase 24 Chunk 1: Decoration CSS variables + wire into components
- [x] Phase 24 Chunk 2: Theme package loading from ~/.chatwire/themes/
- [x] Phase 24 Chunk 3: Settings UI — decoration editor + theme pack selector
- [x] Phase 24 Chunk 4: Theme export/import + "Save as New Theme"
- [ ] Phase 25 Chunk 1: Auto dark/light theme (3-way mode setting)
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
  Phase 24 complete. v1.14.0. 163 Vitest, 787 pytest.

PRIORITY: Phase 25 Chunk 1 — Auto dark/light theme.

STEP 1: Read web/chatwire/config.py and find the config schema / ConfigModel.
  Add `theme_mode: str = "auto"` (values: "auto" | "light" | "dark").

STEP 2: Read web/frontend/src/hooks/useTheme.ts.
  Extend it:
  - If themeMode == "auto": listen to window.matchMedia('(prefers-color-scheme: dark)')
    and set data-theme="dark" or data-theme="light" on <html> accordingly.
    Update when OS preference changes.
  - If themeMode == "light": force data-theme="light".
  - If themeMode == "dark": force data-theme="dark".

STEP 3: Read web/frontend/src/pages/SettingsPage.tsx (Appearance tab).
  Replace the existing Light/Dark 2-way toggle with a 3-way segmented control:
    [ Auto ]  [ Light ]  [ Dark ]
  Wire it to theme_mode in settings. Use PATCH /api/ui/settings to persist.

STEP 4: npm --prefix web/frontend run build && npm --prefix web/frontend test -- --run
  Fix any errors.

STEP 5: python3 -m pytest tests/ --tb=short -q
  Fix any failures.

STEP 6: git -C /home/mediafront/git/chatwire-dev add -p  # stage changes
  git -C /home/mediafront/git/chatwire-dev commit -m "feat: Phase 25 Chunk 1 — auto dark/light theme mode"
  git -C /home/mediafront/git/chatwire-dev push

STEP 7: Update docs/HANDOFF.md: mark Chunk 1 done, write Chunk 2 as next prompt.
  Commit + push the HANDOFF update.

NOTE: Run pytest as: python3 -m pytest tests/ --tb=short -q
Shell quirks: use npm --prefix, no source/., no cd&&cmd.
The loop script auto-deploys via pip install from git after each session.
```
