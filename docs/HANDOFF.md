# Handoff — Phase 13: Media Grid "Show All"

> Phase 12 shipped: HSL-native theme system (all 3 chunks), all 21 themes
> now survive Tailwind v4 purging.

## 1. State

- **mbair**: DEPLOYED — Phase 12 (HSL theme) + Phase 13 (media Show all) both live.
- **Tests**: 125 green (2d1f6b4).
- **Last commit**: `2d1f6b4` — feat(media): add Show all button to ContactInfoSheet media grid.

## 2. What shipped last session (2d1f6b4)

### Phase 12 deploy (deferred from prior session)
- Built frontend, ran 124 tests (all green), SCP'd dist to mbair, restarted web service.
- Health check passed: `{"ok":true,"version":"1778440545","release":"1.11.0"}`.

### Phase 13 — Media grid "Show all"
- **Problem**: `ContactInfoSheet` showed only the first 30 media items with a
  static "+N more" text label. Backend already returns up to 200 items.
- **Fix**: Replaced the static label with a "Show all (N)" button. Clicking it
  expands the grid from 30 to all available items. Button disappears after expansion.
- Added Vitest test: 30-item threshold, button visibility, click-to-expand,
  button disappearance after expansion. (125 tests total, up from 124.)
- Visual QA requires mbair GUI — skipped; flag for Allen to check themes +
  Show-all in ContactInfoSheet.

## 3. Task list — Phase 13

- [x] Deploy Phase 12 to mbair (build + scp + restart + healthz)
- [x] Implement media grid "Show all" button in ContactInfoSheet
- [x] Add Vitest test for Show all behavior
- [x] Commit, push, deploy to mbair

## 4. Other follow-ups (not yet done)

- Custom favicon — needs user-provided design (#9)
- Per-theme custom CSS scoping
- Plugin sandbox Chunk 2 (frontend iframe sandbox + CSP headers)
- Plugin sandbox Chunk 3 (consent UI + audit log)
- Visual QA of themes + Show-all on mbair (requires GUI — note for Allen)

## 6. Next prompt

```
Read docs/HANDOFF.md in full.

STATE: Phase 12 (HSL theme system) and Phase 13 (media Show all button)
  are committed, pushed, and deployed to mbair.
  125 tests green. Health check passes.

STEP 1: Pick a follow-up from §4 (Other follow-ups) and implement it.
  Recommended order:
    a) Plugin sandbox Chunk 2 — frontend iframe sandbox + CSP headers
    b) Per-theme custom CSS scoping
    c) Custom favicon (blocked on Allen providing design)

STEP 2: Build + test (npm run build && npm test -- --run).
  If green, deploy:
    SITE="/Users/allen/.local/pipx/venvs/chatwire/lib/python3.14/site-packages/web"
    ssh mbair "rm -rf $SITE/frontend/dist"
    scp -r web/frontend/dist mbair:"$SITE/frontend/dist"
    ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web"
    ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"

STEP 3: Update HANDOFF.md and push.
```
