# Handoff — Phase 24: Complete Theme System + Decoration Slots

> Phase 23 complete. Typography scale + audio alerts shipped manually.
> v1.13.0 on mbair. 163 Vitest, 757 pytest.

## Overview

Build the complete themeable surface: color slots, structural slots,
decoration slots, and custom CSS — all exposed in the settings UI and
available as plugin-installable theme packages.

## Architecture

A theme package is a JSON file with any combination of:
```json
{
  "name": "my-theme",
  "author": "someone",
  "version": "1.0.0",
  "colors": { ... },
  "structure": { ... },
  "decorations": { ... },
  "custom_css": "..."
}
```
All sections optional. Colors-only, structure-only, or full package.

### Color slots (20 tokens — already in schemes.css)
Already implemented. Each color scheme defines all 20.

### Structural slots (10 tokens — already in themes.css)
Already implemented: radius-bubble, radius-input, spacing-message,
spacing-sidebar, font-size-message, font-size-sidebar, shadow-card,
sidebar-width. Plus radius for cards.

### Decoration slots (NEW — need to add)
CSS variables for visual extras that go beyond colors and spacing:

```css
:root {
  /* Avatar */
  --avatar-shape: 9999px;           /* round=9999px, squircle=12px, square=4px */
  --avatar-size: 2.5rem;            /* 40px default */
  --avatar-border: none;            /* none, or "2px solid var(--primary)" */

  /* Bubbles */
  --bubble-shadow: none;            /* none, or "0 1px 3px rgba(0,0,0,0.1)" */
  --bubble-tail: 0.125rem;          /* tail corner radius */

  /* Header */
  --header-shadow: none;            /* shadow under chat header */
  --header-border: 1px;             /* bottom border width */

  /* Sidebar */
  --sidebar-divider: 1px;           /* border between conversation rows */
  --sidebar-row-height: auto;       /* auto or fixed height */

  /* General */
  --border-width: 1px;              /* global border thickness */
  --transition-speed: 150ms;        /* animation speed */
}
```

## Chunks

### Chunk 1: Add decoration CSS variables + wire into components

1. **Add decoration variables to `themes.css`** under each structural style:
   - Default: round avatars, no bubble shadow, subtle borders
   - Compact: round avatars, no shadows, thin borders
   - Flat: slightly-rounded avatars, no shadows, no borders

2. **Wire components to use the new variables**:
   - `ConversationList.tsx` — avatar: `rounded-[var(--avatar-shape)]`,
     `h-[var(--avatar-size)] w-[var(--avatar-size)]`
   - `MessageBubble.tsx` — bubble: `shadow-[var(--bubble-shadow)]`
   - `ChatPage.tsx` header — `shadow-[var(--header-shadow)]`,
     `border-b-[var(--header-border)]`
   - `Layout.tsx` sidebar — dividers: `border-b-[var(--sidebar-divider)]`

3. Run: `npm run build && npm test -- --run`
   Commit. Push.

### Chunk 2: Theme package loading from ~/.chatwire/themes/

1. **Create `web/theme_loader.py`**:
   - Scan `~/.chatwire/themes/` for `*.json` files
   - Parse each: validate name, optional colors/structure/decorations/custom_css
   - Return list of available theme packages

2. **Add API endpoints**:
   - `GET /api/ui/theme-packages` — list installed theme packages
   - `POST /api/ui/theme-packages/apply` — apply a package (sets data attributes + injects CSS)

3. **Generate CSS from theme package**:
   - Colors → `[data-theme="package-name"] { --background: ...; }`
   - Structure → `[data-style="package-name"] { --radius-bubble: ...; }`
   - Decorations → same, merged into the style block
   - Custom CSS → injected as-is in a `<style>` tag

4. Run tests. Commit. Push.

### Chunk 3: Settings UI — decoration editor

1. **Add "Decorations" section to Appearance** in SettingsPage:
   - Avatar shape: dropdown (Round / Squircle / Square)
   - Avatar size: dropdown (Small 36px / Medium 40px / Large 48px)
   - Bubble shadows: dropdown (None / Subtle / Medium)
   - Header shadow: dropdown (None / Subtle)
   - Sidebar dividers: dropdown (None / Thin / Visible)
   - Border weight: dropdown (None / Thin / Normal)
   - All apply live via CSS variable setProperty()

2. **Theme package selector**:
   - If user has installed theme packages in ~/.chatwire/themes/,
     show a "Theme Packs" dropdown above the individual editors
   - Selecting a pack applies all its values at once
   - User can still override individual values after applying a pack

3. Run tests. Commit. Push.

### Chunk 4: Theme export/import

1. **Export button** in Appearance settings:
   - Collects current values of all color + structure + decoration variables
   - Generates JSON file for download
   - Filename: `chatwire-theme-<name>.json`

2. **Import button**:
   - File picker for `.json`
   - Validates the JSON structure
   - Saves to `~/.chatwire/themes/<name>.json`
   - Applies immediately
   - Shows in theme pack dropdown

3. **"Save as New Theme" button**:
   - After tweaking colors/structure/decorations, save current state
     as a named theme package
   - Prompts for name + author
   - Writes to `~/.chatwire/themes/`

4. Run tests. Commit. Push. Deploy.

## 1. State

- **mbair**: v1.13.0 deployed. Typography scale + audio alerts live.
- **Tests**: 163 Vitest, 757 pytest.

## 2. Task list

- [ ] Chunk 1: Decoration CSS variables + wire into components
- [ ] Chunk 2: Theme package loading from ~/.chatwire/themes/
- [ ] Chunk 3: Settings UI — decoration editor + theme pack selector
- [ ] Chunk 4: Theme export/import + "Save as New Theme"

## 3. Follow-ups (not in this phase)

- #20 Automation engine + #28 trigger grammar
- #27 MQTT output
- #44 Apprise notification plugin
- #53 Hiatus mode + reminders
- #39 Full semantic color picker (live editing per-token)
- #38 Photo CDN
- #36 Pinnable settings
- #65 Offline mode (service worker caching)
- #64 Mark seen on scroll refinements
- #63 API key rescope
- #62 Auto dark/light theme
- #41 Demo app on chatwire.app
- #73 Audio alerts — editable sounds, sound packs
- #21, #22, #24 Documentation, Discord
- #1 Mac DMG, #2 Custom marketplaces

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 24 — Complete Theme System + Decoration Slots.
  v1.13.0 on mbair. 163 Vitest, 757 pytest — all green.

PRIORITY: Chunk 1 — Add decoration CSS variables + wire into components.

STEP 1: Add decoration variables to web/frontend/src/styles/themes.css
  Under each structural style (default, compact, flat), add:
  --avatar-shape, --avatar-size, --avatar-border,
  --bubble-shadow, --bubble-tail,
  --header-shadow, --header-border,
  --sidebar-divider, --border-width, --transition-speed
  See §Architecture for default values per style.

STEP 2: Wire components to use the new variables
  ConversationList.tsx — avatar shape + size
  MessageBubble.tsx — bubble shadow
  ChatPage.tsx — header shadow + border
  Layout.tsx — sidebar dividers
  Use Tailwind arbitrary value syntax: rounded-[var(--avatar-shape)]

STEP 3: npm run build && npm test -- --run
  Fix failures. Commit when green. Push.

Then continue to Chunks 2-4 in order. Read each spec before starting.

NOTE: Run pytest as: python3 -m pytest tests/ --tb=short -q

After EACH chunk — commit, push, and notify:
  curl -s -d "Phase 24 Chunk N complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

The loop script auto-deploys via pip install from git after each session.
```
