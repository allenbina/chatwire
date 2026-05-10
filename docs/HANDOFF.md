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
Ships with 21 schemes ported from the old `web/static/themes/*.css`.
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
--color-bg-secondary        ← --app-color-border (medium surface)
--color-info                ← cyan/blue from palette or primary
--color-input-bg            ← --app-color-border
--color-msg-me              ← --app-color-surface-hover
--color-sidebar-bg          ← --app-color-surface-alt
--color-sidebar-active      ← --app-color-border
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
- **Build**: 390 KB main bundle, 73 KB CSS, clean.
- **Chunk 1**: SHIPPED (commit 5398bfb). CSS-native theme system live.
  - `web/frontend/src/styles/schemes.css` — 21 color schemes
  - `web/frontend/src/styles/themes.css` — 3 structural styles
  - `web/frontend/src/index.css` — simplified, no more :root colors
  - `web/frontend/src/hooks/useTheme.ts` — data-attribute setter, allSchemes/allStyles
  - `web/frontend/src/themes/index.ts` — DELETED (660-line JS theme objects gone)
  - `web/frontend/src/main.tsx` — sets data-theme + data-style on load
  - `web/frontend/src/components/ui/sonner.tsx` — uses allSchemes.isLight
  - `web/frontend/src/pages/SettingsPage.tsx` — uses allSchemes (Style picker pending)

## 2. Files to Change

### DONE:
- ~~`web/frontend/src/themes/index.ts`~~ — DELETED
- ~~`web/frontend/src/index.css`~~ — REWRITTEN
- ~~`web/frontend/src/hooks/useTheme.ts`~~ — REWRITTEN
- ~~`web/frontend/src/styles/themes.css`~~ — CREATED
- ~~`web/frontend/src/styles/schemes.css`~~ — CREATED
- ~~`web/frontend/src/main.tsx`~~ — UPDATED
- ~~`web/frontend/src/components/ui/sonner.tsx`~~ — UPDATED
- ~~`web/frontend/src/pages/SettingsPage.tsx`~~ — partial (allSchemes wired, Style picker pending)

### STILL TO DO:
- `web/frontend/src/pages/SettingsPage.tsx` — add Style (structural theme) picker section
- Components with hardcoded spacing/radius — use structural variables:
  - `MessageBubble.tsx` — `rounded-2xl` → `rounded-[var(--radius-bubble)]`
  - `ComposeBox.tsx` — padding, radius
  - `ConversationList.tsx` — padding, spacing
  - `Layout.tsx` — sidebar width, padding
  - `LoginPage.tsx` — card radius, padding

## 3. Spec — Chunk Breakdown

### ~~Chunk 1: Foundation (CSS files + useTheme rewrite)~~ DONE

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
     b. **Color Scheme** — 21 color swatches (existing grid, rewired to allSchemes)
   - Each section saves independently to localStorage + server
   - Wire to `useTheme().setTheme()` and `useTheme().setStyle()`
   - `useTheme()` exports: `{ current, currentStyle, setTheme, setStyle, allSchemes, allStyles }`

2. Add regression tests:
   - Theme application: verify `data-theme` attribute is set on `<html>`
   - Style application: verify `data-style` attribute is set on `<html>`
   - Switching: verify attribute changes when user picks a different scheme
   - allSchemes has 21 entries, allStyles has 3 entries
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
   curl -s -d "Phase 10 complete — theme system rebuilt. 3 structural themes + 21 color schemes. Deploy to mbair done." ntfy.sh/p9SKpYzY70LlyK1N
   ```

## 4. Task list

- [x] Chunk 1: Foundation (CSS files + useTheme rewrite + delete themes/index.ts)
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
  Chunk 1 (Foundation) shipped — commit 5398bfb.
  CSS-native theme system live. 21 color schemes in schemes.css.
  3 structural styles in themes.css. themes/index.ts deleted.
  84 Vitest, 15 E2E, 615 pytest — all passing. v1.11.0 on mbair.

PRIORITY: Chunk 2 — Component Updates (structural variables).

For each component listed in §3 Chunk 2, replace hardcoded Tailwind
values with CSS variable references. Only replace values that should
change with the structural theme (rounded-2xl, paddings, sidebar width).

Components to update:
- web/frontend/src/components/MessageBubble.tsx
- web/frontend/src/components/ComposeBox.tsx
- web/frontend/src/components/ConversationList.tsx
- web/frontend/src/components/Layout.tsx
- web/frontend/src/pages/LoginPage.tsx
- web/frontend/src/pages/ChatPage.tsx (if any hardcoded spacing)

After all components: npm run build && npm test -- --run
Commit when green. Push.

THEN: Chunk 3 — Settings UI + Tests + Deploy.

1. Update SettingsPage.tsx — add Style picker section above the Color Scheme picker.
   Use useTheme().setStyle() and allStyles. 3 cards: Default, Compact, Flat.
   See §3 Chunk 3 for full spec.

2. Add ~6-8 Vitest tests for the new theme/style system:
   - data-theme attribute set on html when setTheme() called
   - data-style attribute set on html when setStyle() called
   - allSchemes has 21 entries
   - allStyles has 3 entries

3. npm run build && npm test -- --run

4. Deploy to mbair (see §3 Chunk 3 step 4 for exact commands).

5. Send ntfy + update HANDOFF.md.

IMPORTANT: After each chunk, commit, push, and send an ntfy notification:
  curl -s -d "Phase 10 Chunk N complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N
```
