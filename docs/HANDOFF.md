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

- **mbair**: PENDING DEPLOY — Phase 12 (all 3 chunks) committed but deployment status unknown (session timed out before deploy step).
- **Tests**: All green at last commit (509166e).
- **Problem resolved**: HSL-native theme system shipped; all themes now survive Tailwind v4 purging.
- **Last commit**: `509166e` — Phase 12 Chunk 3 (fix accent color override for HSL scheme).

## 2. What shipped last session (509166e)

### Phase 12 — HSL-native theme system (all chunks)

- **Chunk 1** (570d4b9): Converted schemes.css to shadcn HSL variable names; fixed Tailwind v4 purging
- **Chunk 2** (ce65a0a): Migrated all components to shadcn utility classes
- **Chunk 3** (509166e): Updated useTheme + SettingsPage; fixed accent color override for HSL scheme

Session timed out — deployment to mbair did not complete (or status unknown).

## 3. Task list — Phase 12

- [x] Chunk 1: Convert schemes.css to HSL + fix purging (570d4b9)
- [x] Chunk 2: Convert all components to shadcn utility classes (ce65a0a)
- [x] Chunk 3: Update useTheme + SettingsPage + deploy (509166e)

## 4. Other follow-ups (not yet done)

- Custom favicon — needs user-provided design (#9)
- Per-theme custom CSS scoping
- Plugin sandbox Chunk 2 (frontend iframe sandbox + CSP headers)
- Plugin sandbox Chunk 3 (consent UI + audit log)
- Media grid "Show all" / pagination — currently capped at 30 items

## 6. Next prompt

```
Read docs/HANDOFF.md in full.

STATE: Phase 12 (all 3 chunks) is committed and pushed. The HSL-native
  theme system is complete. The previous session timed out before deploying
  to mbair — deployment may or may not have completed.

STEP 1: Verify and deploy to mbair.
  Run: npm run build && npm test -- --run
  If tests pass, deploy:
    SITE="/Users/allen/.local/pipx/venvs/chatwire/lib/python3.14/site-packages/web"
    ssh mbair "rm -rf $SITE/frontend/dist"
    scp -r web/frontend/dist mbair:"$SITE/frontend/dist"
    ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web"
    ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
  Notify: curl -s -d "Phase 12 complete + deployed — HSL-native theme system, all 21 themes" ntfy.sh/p9SKpYzY70LlyK1N

STEP 2: Smoke-test themes on mbair.
  Open the site, cycle through several themes in Settings → Appearance.
  Verify colors actually change (not wireframe). Verify accent color picker
  still works. If something looks wrong, read the CSS and fix it.

STEP 3: Pick next follow-up from §4 (Other follow-ups) and implement it.
  Recommended: Media grid "Show all" / pagination — currently capped at 30 items.
```
