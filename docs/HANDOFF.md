# Handoff — Phase 12: Cadillac Theme System — shadcn HSL Native

> Phase 11 shipped: plugin sandbox (tiers, SandboxedContext, ConversationMap),
> read state tracking, unread pill, URL slugs, photo icon, sidebar cleanup,
> accent color layer, notification depth. All committed and pushed.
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

- **mbair**: v1.11.0 + Phase 10/11 features deployed.
- **Tests**: 96+ Vitest, 15 E2E, 615 pytest. All green.
- **Problem**: Only Dracula colors render. All other themes purged by Tailwind.

## 2. Task list

- [ ] Chunk 1: Convert schemes.css to HSL + fix purging
- [ ] Chunk 2: Convert all components to shadcn utility classes
- [ ] Chunk 3: Update useTheme + SettingsPage + deploy

## 6. Next prompt

```
Read docs/HANDOFF.md AND docs/PHASE12-THEMING.md in full.
PHASE12-THEMING.md has the complete architecture and chunk specs.

STATE: Theme system is broken. Tailwind v4 purges all [data-theme]
  blocks. Only :root Dracula colors survive. UI looks like wireframe.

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
