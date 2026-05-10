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

- **mbair**: v1.11.0 deployed. Frontend dist injected (Chunks 2+3 live).
- **Tests**: 95 Vitest (was 84), 15 E2E, 615 pytest. All green.
- **Build**: 391 KB main bundle, 74 KB CSS, clean.
- **Phase 10**: ALL CHUNKS COMPLETE.
  - Chunk 1 (commit 5398bfb): CSS-native theme system — schemes.css, themes.css, useTheme.ts rewrite
  - Chunk 2 (commit 3edb476): Components wired to structural CSS variables
  - Chunk 3 (commit 06db3af): Style picker in Settings + 11 new Vitest tests; deployed to mbair

## 2. Files Changed

### ALL DONE:
- ~~`web/frontend/src/themes/index.ts`~~ — DELETED
- ~~`web/frontend/src/index.css`~~ — REWRITTEN
- ~~`web/frontend/src/hooks/useTheme.ts`~~ — REWRITTEN
- ~~`web/frontend/src/styles/themes.css`~~ — CREATED (3 structural styles)
- ~~`web/frontend/src/styles/schemes.css`~~ — CREATED (21 color schemes)
- ~~`web/frontend/src/main.tsx`~~ — UPDATED
- ~~`web/frontend/src/components/ui/sonner.tsx`~~ — UPDATED
- ~~`web/frontend/src/pages/SettingsPage.tsx`~~ — Style picker added above Color Scheme
- ~~`web/frontend/src/components/MessageBubble.tsx`~~ — radius-bubble, spacing-message, font-size-message
- ~~`web/frontend/src/components/ComposeBox.tsx`~~ — radius-input
- ~~`web/frontend/src/components/ConversationList.tsx`~~ — spacing-sidebar, font-size-sidebar
- ~~`web/frontend/src/components/Layout.tsx`~~ — sidebar-width
- ~~`web/frontend/src/pages/LoginPage.tsx`~~ — radius, shadow-card
- ~~`web/frontend/src/hooks/useTheme.test.ts`~~ — CREATED (11 tests)

## 3. Spec — Chunk Breakdown

### ~~Chunk 1: Foundation (CSS files + useTheme rewrite)~~ DONE
### ~~Chunk 2: Component Updates (structural variables)~~ DONE
### ~~Chunk 3: Settings UI + Tests + Deploy~~ DONE

## 4. Task list

- [x] Chunk 1: Foundation (CSS files + useTheme rewrite + delete themes/index.ts)
- [x] Chunk 2: Component updates (structural variables)
- [x] Chunk 3: Settings UI + tests + deploy

## 5. Follow-ups (not in this phase)

- Accent layer (independent color tint on top of scheme) — future
- Per-theme custom CSS scoping — future
- Custom color picker UI — future
- Theme/scheme plugin registration point in SDK — future
- Auto-open most recent conversation (#2 in task list) — design pending
- Chatwire-side read state tracking (#3) — blocked on #2
- Photo icon in conversation list preview (#7)
- Visual QA of Style picker (compact/flat modes) — requires mbair GUI

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 10 — Theme & Color Scheme System Rebuild — COMPLETE.
  All 3 chunks shipped. v1.11.0 on mbair with CSS-native theme system.
  95 Vitest, 15 E2E, 615 pytest — all green.

NEXT PRIORITY: Pick a follow-up from §5 or start a new phase.

Suggested next work (in priority order):
1. Auto-open most recent conversation on load — design + implement
   (currently loads blank slate, must click a conversation to see messages)
2. Photo icon in conversation list preview (#7)
   (when last message is an image, show a photo icon instead of empty preview)
3. Chatwire-side read state tracking — blocked on #1

If starting #1 (auto-open most recent conversation):
- On ChatPage load with no handle param, redirect to the first conversation
  returned by fetchConversations() (server already sorts: favorites first, then recency).
- If list is empty, show EmptyState as before.
- Should work for both direct / and /chat/:handle routes.
- Add a Vitest test for the redirect behavior.
- Commit, push. No PyPI/deploy needed (UI-only change, inject dist to mbair).
```
