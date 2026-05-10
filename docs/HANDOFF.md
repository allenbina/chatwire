# Handoff — Phase 12: Cadillac Theme System — shadcn HSL Native

> Phase 11 shipped: plugin sandbox (tiers, SandboxedContext, ConversationMap),
> read state tracking, unread pill, URL slugs, photo icon, sidebar cleanup,
> accent color layer, custom accent color picker. All committed and pushed.
>
> CRITICAL ISSUE: Theme colors don't work. Tailwind v4 purges all
> [data-theme="..."] CSS blocks because they use hex values in custom
> property definitions. Only :root (Dracula) survives. The UI looks
> like an unstyled wireframe on every theme except the default.

## The Fix

Convert the entire theme system to shadcn's native HSL convention.
No bridges, no arbitrary value syntax, no @theme registration.

See docs/PHASE12-THEMING.md for full architecture doc.

## 1. State

- **mbair**: v1.11.0 + Phase 11 features + custom accent picker deployed (2026-05-10).
- **Tests**: 124 Vitest (12 new), 645 pytest. All green.
- **Problem**: Only Dracula colors render. All other themes purged by Tailwind.
- **Last commit**: `e23e1af` — custom accent color picker (hex input + swatch).
- **Uncommitted**: `web/frontend/src/index.css` has an experimental `@layer base`
  wrap of the CSS imports — leave it; Phase 12 Chunk 3 will rewrite index.css fully.

## 2. What shipped last session (e23e1af)

### Custom accent color picker

Replaced the bare `<input type="color">` in ThemeSection (Settings → Appearance)
with a purpose-built `AccentColorPicker` component:

- **Swatch button** — shows current accent color; clicking opens hidden native picker
- **Hex text input** — monospace, `#rrggbb` only; live validation (red border when invalid); blur/Enter reverts bad draft
- **Native picker** fallback via hidden `<input type="color">` (swatch click)
- 12 new Vitest cases in `AccentColorPicker.test.tsx`

## 3. Task list — Phase 12

- [ ] Chunk 1: Convert schemes.css to HSL + fix purging
- [ ] Chunk 2: Convert all components to shadcn utility classes
- [ ] Chunk 3: Update useTheme + SettingsPage + deploy

## 4. Other follow-ups (not yet done)

- Custom favicon — needs user-provided design (#9)
- Per-theme custom CSS scoping
- Plugin sandbox Chunk 2 (frontend iframe sandbox + CSP headers)
- Plugin sandbox Chunk 3 (consent UI + audit log)
- Media grid "Show all" / pagination — currently capped at 30 items

## 6. Next prompt

```
Read docs/HANDOFF.md AND docs/PHASE12-THEMING.md in full.
PHASE12-THEMING.md has the complete architecture and chunk specs.

STATE: Theme system is broken. Tailwind v4 purges all [data-theme]
  blocks. Only :root Dracula colors survive. UI looks like wireframe.
  645 pytest, 124 Vitest, build+tsc clean.

PRIORITY: Chunk 1 — Convert schemes.css to HSL.

STEP 1: Write a Python helper to convert hex → HSL.
  Use the formula in PHASE12-THEMING.md. Run it against every hex value
  in web/static/themes/*.css to generate HSL equivalents.

STEP 2: Rewrite web/frontend/src/styles/schemes.css
  - Use shadcn standard variable names: --background, --foreground,
    --primary, --primary-foreground, --card, --muted, --border, etc.
  - HSL values WITHOUT hsl() wrapper: "231 15% 18%" not "#282a36"
  - :root = Dracula defaults
  - [data-theme="nord"], [data-theme="github-light"], etc.
  - Add chatwire-specific: --msg-me, --msg-them, --sidebar-bg,
    --success, --warning, --info
  - See PHASE12-THEMING.md "Variable List" for the complete list.
  - Convert ALL 21 themes (read from web/static/themes/*.css).

STEP 3: Rewrite web/frontend/src/index.css
  - @import "tailwindcss";
  - @import "./styles/themes.css";
  - @import "./styles/schemes.css";
  - Keep sr-only utility
  - REMOVE the @theme block entirely
  - REMOVE all :root color definitions (they're in schemes.css now)
  - NOTE: there is an uncommitted @layer base wrapper in index.css — discard it.

STEP 4: Verify purging is fixed
  npm run build
  grep -c 'data-theme' dist/assets/index-*.css
  MUST show 20+ occurrences. If not, the themes are still being purged.

STEP 5: npm test -- --run
  Fix any failures. Commit when green. Push.

Then continue to Chunks 2 and 3 per PHASE12-THEMING.md specs.

After EACH chunk — commit, push, deploy to mbair, notify:
  SITE="/Users/allen/.local/pipx/venvs/chatwire/lib/python3.14/site-packages/web"
  ssh mbair "rm -rf $SITE/frontend/dist"
  scp -r web/frontend/dist mbair:"$SITE/frontend/dist"
  ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web"
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
  curl -s -d "Phase 12 Chunk N complete + deployed — <summary>" ntfy.sh/p9SKpYzY70LlyK1N
```
