# Handoff — Phase 10: Theme & Color Scheme System Rebuild

> Phase 9 (shadcn/ui) complete. v1.11.0 deployed.
> SPA now serves from / (not /app/).
> 84 Vitest, 15 E2E, 615 pytest — all passing.
>
> The current theme system is broken: three layers of indirection
> (JS setProperty loop → CSS variable bridge → Tailwind @theme block)
> that result in "completely dead" colors. This phase replaces it with
> a clean CSS-native system using data attributes.

## Architecture — Three Independent Layers

### Layer 1: Structural Theme (`data-style` attribute on `<html>`)
Controls layout, spacing, border-radius, font sizes, shadows.
Ships with 3 built-in themes: `default`, `compact`, `flat`.
Components reference `var(--radius-bubble)`, `var(--spacing-message)`, etc.

### Layer 2: Color Scheme (`data-theme` attribute on `<html>`)
Controls all colors — backgrounds, text, borders, accents, bubbles.
Ships with 22 schemes ported from the old `web/static/themes/*.css`.
Uses exact hex values from the original files.

### Layer 3: Custom CSS (user overrides, stored in config)
User's own CSS applied last. Can target anything.
Future: scope dropdown ("All schemes" / "Dracula only" / "Global").
Already exists in settings — just needs to survive the rebuild.

### Variable Mapping (old → new)

```
Old (--app-color-*)         → New (--color-*)
─────────────────────────────────────────────
--app-color-bg              → --color-bg-primary
--app-color-surface-alt     → --color-bg-tertiary
--app-color-surface-hover   → --color-sidebar-hover
--app-color-border          → --color-border
--app-color-text            → --color-text-primary
--app-color-text-subtle     → --color-text-secondary
--app-color-text-muted      → --color-text-muted
--app-color-text-faint      → --color-text-secondary
--app-color-primary         → --color-accent
--app-color-primary-hover   → --color-accent-hover
--app-color-on-primary      → --primary-foreground
--app-color-bubble-them-bg  → --color-msg-them
--app-color-success         → --color-success
--app-color-warning         → --color-warning
--app-color-danger          → --color-error

Derived (set per theme):
--color-bg-secondary        ← --app-color-border or surface-hover
--color-info                ← cyan/blue from palette or primary
--color-input-bg            ← --app-color-border or surface-alt
--color-msg-me              ← --app-color-border or surface-hover
--color-sidebar-bg          ← --app-color-surface-alt
--color-sidebar-active      ← --app-color-surface-hover
```

### shadcn Bridge (inside each color scheme block)

```css
--background:          var(--color-bg-primary);
--foreground:          var(--color-text-primary);
--card:                var(--color-bg-secondary);
--card-foreground:     var(--color-text-primary);
--popover:             var(--color-bg-secondary);
--popover-foreground:  var(--color-text-primary);
--primary:             var(--color-accent);
--primary-foreground:  <on-primary from old theme>;
--secondary:           var(--color-bg-secondary);
--secondary-foreground: var(--color-text-primary);
--muted:               var(--color-bg-tertiary);
--muted-foreground:    var(--color-text-muted);
--accent:              var(--color-bg-secondary);
--accent-foreground:   var(--color-text-primary);
--destructive:         var(--color-error);
--destructive-foreground: var(--color-text-primary);
--border:              var(--color-border);
--input:               var(--color-input-bg);
--ring:                var(--color-accent);
--sidebar:             var(--color-sidebar-bg);
--sidebar-foreground:  var(--color-text-primary);
```

## 1. State

- **mbair**: v1.11.0 deployed, serving from /.
- **Tests**: 84 Vitest, 15 E2E, 615 pytest. All green.
- **Build**: 398 KB main bundle, clean.
- **Icon**: ImagePlus shipped (commit 1967a0a).
- **Base path**: Serving from / (commit 8f24c07).

## 2. Files to Change

### DELETE:
- `web/frontend/src/themes/index.ts` — 660+ lines of JS theme objects (replaced by CSS)

### REWRITE:
- `web/frontend/src/index.css` — new variable system with structural + color layers
- `web/frontend/src/hooks/useTheme.ts` — simplify to data attribute setter

### NEW:
- `web/frontend/src/styles/themes.css` — 3 structural themes (default, compact, flat)
- `web/frontend/src/styles/schemes.css` — 22 color schemes from old CSS files
- (import both from index.css)

### UPDATE:
- `web/frontend/src/pages/SettingsPage.tsx` — separate Theme picker and Color Scheme picker sections
- `web/frontend/src/main.tsx` — remove applyTheme() call, rely on CSS
- Components with hardcoded spacing/radius — use structural variables instead:
  - `MessageBubble.tsx` — `rounded-2xl` → `rounded-[var(--radius-bubble)]`
  - `ComposeBox.tsx` — padding, radius
  - `ConversationList.tsx` — padding, spacing
  - `Layout.tsx` — sidebar width, padding
  - `LoginPage.tsx` — card radius, padding

## 3. Spec — Chunk Breakdown

### Chunk 1: Foundation (CSS files + useTheme rewrite)

1. Create `web/frontend/src/styles/schemes.css`:
   - Read ALL files in `web/static/themes/` (skip _bridge.css, system.css)
   - Convert each to a `[data-theme="name"]` block with `--color-*` variables
   - Use exact hex values from originals (see mapping above)
   - Include shadcn bridge variables in each block
   - Dracula is the `:root` default (no selector needed)
   - For "system" theme: use `@media (prefers-color-scheme: dark)` with dracula,
     `@media (prefers-color-scheme: light)` with github-light

2. Create `web/frontend/src/styles/themes.css`:
   ```css
   /* Structural themes — layout, spacing, radius, shadows */
   :root, [data-style="default"] {
     --radius: 1rem;
     --radius-bubble: 1.25rem;
     --radius-input: 9999px;
     --spacing-message: 0.75rem;
     --spacing-sidebar: 0.625rem;
     --font-size-message: 0.875rem;
     --font-size-sidebar: 0.875rem;
     --shadow-card: 0 1px 2px rgba(0,0,0,.05);
     --sidebar-width: 320px;
   }
   [data-style="compact"] {
     --radius: 0.375rem;
     --radius-bubble: 0.5rem;
     --radius-input: 0.5rem;
     --spacing-message: 0.375rem;
     --spacing-sidebar: 0.375rem;
     --font-size-message: 0.8125rem;
     --font-size-sidebar: 0.8125rem;
     --shadow-card: none;
     --sidebar-width: 280px;
   }
   [data-style="flat"] {
     --radius: 0;
     --radius-bubble: 0.25rem;
     --radius-input: 0.25rem;
     --spacing-message: 0.5rem;
     --spacing-sidebar: 0.5rem;
     --font-size-message: 0.875rem;
     --font-size-sidebar: 0.875rem;
     --shadow-card: none;
     --sidebar-width: 320px;
   }
   ```

3. Rewrite `web/frontend/src/index.css`:
   - `@import "tailwindcss";`
   - `@import "./styles/themes.css";`
   - `@import "./styles/schemes.css";`
   - Keep sr-only utility
   - Keep @theme block but simplified — only register the variables once
   - Remove ALL `:root` color definitions (they come from schemes.css now)
   - Remove the shadcn bridge block (it's inside each scheme now)
   - `--radius` comes from themes.css

4. Rewrite `web/frontend/src/hooks/useTheme.ts`:
   - `applyTheme(name)` → `document.documentElement.setAttribute('data-theme', name)`
   - `applyStyle(name)` → `document.documentElement.setAttribute('data-style', name)`
   - Delete the `setProperty()` loop entirely
   - Keep localStorage + server persist logic
   - Add `currentStyle` state alongside `current` (theme = color scheme)
   - Export `useTheme` with: `{ current, currentStyle, setTheme, setStyle, allSchemes, allStyles }`

5. Update `web/frontend/src/main.tsx`:
   - Replace `applyTheme(saved ?? 'dracula')` with:
     ```ts
     document.documentElement.setAttribute('data-theme', localStorage.getItem('chatwire-theme') ?? 'dracula')
     document.documentElement.setAttribute('data-style', localStorage.getItem('chatwire-style') ?? 'default')
     ```

6. Delete `web/frontend/src/themes/index.ts`

7. Run: `npm run build && npm test -- --run`
   Commit when green. Push.

### Chunk 2: Component Updates (structural variables)

1. Update components to use structural CSS variables instead of hardcoded values:
   - `MessageBubble.tsx`: `rounded-2xl` → use `--radius-bubble`, message spacing → `--spacing-message`
   - `ComposeBox.tsx`: input border-radius → `--radius-input`, padding
   - `ConversationList.tsx`: row padding → `--spacing-sidebar`, font size → `--font-size-sidebar`
   - `Layout.tsx`: sidebar width → `--sidebar-width`, card shadows → `--shadow-card`
   - `LoginPage.tsx`: card radius → `--radius`, padding
   - `ChatPage.tsx`: any hardcoded spacing

2. For each component:
   - Find hardcoded Tailwind classes (rounded-2xl, p-2.5, text-sm, shadow, etc.)
   - Replace with `rounded-[var(--radius-bubble)]`, `p-[var(--spacing-message)]`, etc.
   - Only replace values that should change with structural theme; leave truly fixed values

3. Run: `npm run build && npm test -- --run`
   Commit when green. Push.

### Chunk 3: Settings UI + Tests + Deploy

1. Update `SettingsPage.tsx`:
   - Split "Appearance" accordion into two sections:
     a. **Style** — 3 structural theme cards (Default, Compact, Flat) with preview
     b. **Color Scheme** — 22 color swatches (existing grid, just rewired)
   - Each section saves independently to localStorage + server
   - Wire to `useTheme().setTheme()` and `useTheme().setStyle()`

2. Add regression tests:
   - Theme application: verify `data-theme` attribute is set on `<html>`
   - Style application: verify `data-style` attribute is set on `<html>`
   - Switching: verify attribute changes when user picks a different scheme
   - CSS variables: verify key variables are set (getComputedStyle check)
   - ~6-8 new tests

3. Run full suite: `npm run build && npm test -- --run`

4. Deploy to mbair:
   ```bash
   SITE="/Users/allen/.local/pipx/venvs/chatwire/lib/python3.14/site-packages/web"
   ssh mbair "rm -rf $SITE/frontend/dist"
   scp -r web/frontend/dist mbair:"$SITE/frontend/dist"
   ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web"
   ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
   ```

5. Send ntfy notification:
   ```bash
   curl -s -d "Phase 10 complete — theme system rebuilt. 3 structural themes + 22 color schemes. Deploy to mbair done." ntfy.sh/p9SKpYzY70LlyK1N
   ```

## 4. Task list

- [ ] Chunk 1: Foundation (CSS files + useTheme rewrite + delete themes/index.ts)
- [ ] Chunk 2: Component updates (structural variables)
- [ ] Chunk 3: Settings UI + tests + deploy

## 5. Follow-ups (not in this phase)

- Accent layer (independent color tint on top of scheme) — future
- Per-theme custom CSS scoping — future
- Custom color picker UI — future
- Theme/scheme plugin registration point in SDK — future
- Auto-open most recent conversation (#2 in task list) — design pending
- Chatwire-side read state tracking (#3) — blocked on #2
- Photo icon in conversation list preview (#7)

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 10 — Theme & Color Scheme System Rebuild.
  84 Vitest, 15 E2E, 615 pytest — all passing. v1.11.0 on mbair.
  SPA serves from / (not /app/).

PRIORITY: Chunk 1 — Foundation.

STEP 1: Create web/frontend/src/styles/schemes.css
  Read ALL theme files in web/static/themes/ (skip _bridge.css, system.css).
  Convert each to [data-theme="name"] blocks using --color-* variable names.
  See §3 Chunk 1 step 1 for the exact variable mapping.
  Use the exact hex values from the original CSS files.
  Dracula values go on :root (default, no selector).
  Include shadcn bridge variables (--background, --foreground, etc.) in each block.

STEP 2: Create web/frontend/src/styles/themes.css
  3 structural themes: default, compact, flat.
  See §3 Chunk 1 step 2 for exact CSS.

STEP 3: Rewrite web/frontend/src/index.css
  Import tailwindcss, themes.css, schemes.css.
  Keep sr-only utility.
  Simplified @theme block — register variables for Tailwind utilities.
  Remove ALL :root color definitions and shadcn bridge (now in schemes.css).

STEP 4: Rewrite web/frontend/src/hooks/useTheme.ts
  Kill setProperty loop. Use data attributes only.
  applyTheme(name) → document.documentElement.setAttribute('data-theme', name)
  applyStyle(name) → document.documentElement.setAttribute('data-style', name)
  Add currentStyle + setStyle. Keep localStorage + server persist.
  Export allSchemes (list of {name, label, isLight, swatch} for the picker).

STEP 5: Update web/frontend/src/main.tsx
  Set data-theme and data-style attributes from localStorage on load.
  Remove applyTheme() import.

STEP 6: Delete web/frontend/src/themes/index.ts

STEP 7: npm run build && npm test -- --run
  Fix any import errors from deleted themes/index.ts.
  If SettingsPage imports from themes/index.ts, stub it or update to use
  the new allSchemes from useTheme.
  Commit when green. Push.

IMPORTANT: After each chunk, commit, push, then deploy to mbair and notify:
  # Build is already done (STEP 7). Deploy the dist:
  SITE="/Users/allen/.local/pipx/venvs/chatwire/lib/python3.14/site-packages/web"
  ssh mbair "rm -rf $SITE/frontend/dist"
  scp -r web/frontend/dist mbair:"$SITE/frontend/dist"
  ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web"
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
  # Then notify:
  curl -s -d "Phase 10 Chunk N complete + deployed — <summary>" ntfy.sh/p9SKpYzY70LlyK1N
```
