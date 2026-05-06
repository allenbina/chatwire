# Theme + Shoelace redesign plan

> Long-lived plan doc for the chatwire web-UI redesign. Each session
> picks up here, updates the phase status, and updates `docs/HANDOFF.md`
> with a one-liner pointing back at this file. Delete this doc after
> Phase 5 ships — at that point its job is done.

## Decisions (locked)

- **Component library:** Shoelace 2.x (Web Components). Framework-agnostic,
  htmx-compatible, themed via CSS custom properties — same vocabulary as
  the editor-theme port. Trade-off: smaller sponsor than Google/Microsoft;
  mitigated by the existing 2.x library being MIT and standalone.
- **Themes:** the OPEN_SOURCE_PLAN.md curated list — Dracula, Nord,
  Solarized Light/Dark, Tokyo Night, One Dark/Light, Gruvbox, GitHub
  Light/Dark, Night Owl, Catppuccin (4 variants), Rosé Pine. All MIT,
  attributed in `web/static/themes/THEMES.md`, never renamed.
- **No brand/app palettes.** No iOS blue, no WhatsApp green, no Telegram
  teal, no Discord blurple. Coding-editor themes only.
- **Bridge architecture.** Themes set `--app-*` vars; a bridge file
  (`_bridge.css`) propagates onto Shoelace's `--sl-*` tokens. If we ever
  swap Shoelace for Bootstrap or Material, only the bridge changes.
- **Branch isolation.** All work lives on `feat/shoelace-frontend` until
  Phase 5 merges to main.
- **Reversibility budget.** If Shoelace doesn't work out, swapping
  libraries is ~½ day of mechanical work — convert `<sl-*>` tags +
  rewrite the bridge. The themes themselves are unaffected.

## Phase status

- ☐ **Phase 0** — Scaffold
- ☐ **Phase 1** — Migrate `style.css` to `--app-*` vars
- ☐ **Phase 2** — Port editor themes (3 batches)
- ☐ **Phase 3** — Theme switcher UI
- ☐ **Phase 4** — Component conversion to Shoelace
- ☐ **Phase 5** — Ship

---

## Phase 0 — Scaffold

**Goal:** Shoelace loads, theme files exist, page renders unchanged.

### Tasks

- [x] Branch `feat/shoelace-frontend` created
- [x] `web/static/themes/_bridge.css` — `--app-*` vocabulary, Shoelace `--sl-*` mapping
- [x] `web/static/themes/default.css` — encodes today's palette (visual no-op)
- [x] `web/static/themes/THEMES.md` — attribution table + how-to
- [x] `index.html` and `wizard/index.html` — Shoelace CDN + theme links + `data-theme="default"`
- [x] Commit Phase 0 (`23a07b0` on `feat/shoelace-frontend`)
- [x] Update HANDOFF.md to point next session at Phase 1
- [x] **Smoke test passed.** Verified on a Windows-side dev server
  (`uvicorn web.main:app --port 8724` against an editable install in
  `.venv/`): `/`, `/setup`, `/static/themes/_bridge.css`, `/static/themes/default.css`
  all 200; rendered HTML carries `data-theme="default"` + the Shoelace
  CDN + theme-bridge links in correct load order. Visually unchanged.

### Dev-server pattern for future phases

Use the same Windows-side dev server for Phase 1+ smoke tests rather
than touching mbair's production install. Recipe:

```
.venv/Scripts/python -m uvicorn web.main:app --reload --port 8724 --host 0.0.0.0
```

Hit `http://192.168.50.205:8724/` from any device on the LAN.
mbair stays untouched until Phase 5's actual deploy.

### Handoff for Phase 1

When next session opens, read the "Phase 1" section below. The bridge's
`--app-*` vars are dormant in style.css today (still hardcoded);
Phase 1 wires style.css to them.

---

## Phase 1 — Migrate `style.css` to vars

**Goal:** every color in `style.css` becomes `var(--app-*)`. Default
theme refresh: drop iOS blue, drop Apple system font.

### Tasks

- [ ] Sweep `style.css` (681 lines), replace literal hex/rgb with
  `var(--app-color-*)`. Add new `--app-*` entries to the bridge if a
  color slot is missing.
- [ ] Replace `-apple-system, system-ui, sans-serif` font stack with
  a portable equivalent (probably `system-ui, -apple-system, "Segoe UI", sans-serif`
  or a generic `system-ui, sans-serif`).
- [ ] Refresh `default.css` to drop iOS blue (`#007aff`) — pick a
  generic primary like `#0d6efd` or `#3b82f6`. This is the moment the
  visual identity actually changes.
- [ ] Visual QA: open every page (sidebar, conversation, settings,
  whitelist, wizard steps), confirm nothing is broken. Accept the new
  primary color.
- [ ] Commit Phase 1
- [ ] Update HANDOFF.md → next session reads Phase 2

### Handoff for Phase 2

`--app-*` vars are now load-bearing across the whole UI. Adding a new
theme is "create a new file in `web/static/themes/`, set `--app-*`
values, register in THEMES.md."

---

## Phase 2 — Port editor themes

**Goal:** all OPEN_SOURCE_PLAN.md themes shipped as files. Server can
select a theme via `web.theme` config setting.

### Tasks

- [ ] Schema migration: add `web.theme: "default"` to config schema
  via a new `migrations/0004_web_theme.py` (target_version 4)
- [ ] Server: read `web.theme` from config, pass to template context
  as `web_theme`
- [ ] Templates: `<html lang="en" data-theme="{{ web_theme }}">`
- [ ] **Batch A:** Dracula, Nord, Tokyo Night, One Dark, One Light,
  Night Owl. Commit.
- [ ] **Batch B:** Solarized Light, Solarized Dark, Gruvbox, GitHub
  Light, GitHub Dark. Commit.
- [ ] **Batch C:** Catppuccin Latte/Frappé/Macchiato/Mocha, Rosé Pine.
  Commit.
- [ ] After each batch: eyeball-test by setting `web.theme` manually in
  config, restart, confirm rendering
- [ ] Update `web/static/themes/THEMES.md` after each batch
- [ ] Update HANDOFF.md → next session reads Phase 3

### Handoff for Phase 3

Themes work, but the only way to switch them is hand-editing config.
Phase 3 surfaces that as a UI.

---

## Phase 3 — Theme switcher UI

**Goal:** setup wizard + settings panel both let the user pick a theme.

### Tasks

- [ ] New wizard step: `wizard/_appearance.html` — radio cards or
  dropdown with live preview. Register in the wizard step list.
- [ ] Settings panel: theme switcher row, persists to config via
  existing settings endpoint (or new endpoint if needed)
- [ ] Update `docs/OPEN_SOURCE_PLAN.md`: Appearance step → ✅
- [ ] Commit Phase 3
- [ ] Update HANDOFF.md → next session reads Phase 4

---

## Phase 4 — Component conversion to Shoelace

**Goal:** replace native HTML controls with Shoelace components,
smallest blast radius first. One commit per chunk.

### Order (smallest visual risk first)

1. [ ] Update banner dismiss button → `<sl-icon-button>`
2. [ ] Settings + whitelist buttons → `<sl-button>`
3. [ ] Whitelist add input → `<sl-input>`
4. [ ] Wizard buttons + inputs
5. [ ] Toast → `<sl-alert>` (with auto-hide)
6. [ ] Conversation thread elements (last — highest visual risk)

After each chunk: visual QA in at least 2 themes (default + dracula),
commit.

### Handoff for Phase 5

All components Shoelace-ified, all themes shipped, switcher works.
Ready to merge to main.

---

## Phase 5 — Ship

### Tasks

- [ ] Visual QA across all themes × all pages × mobile viewport
- [ ] Bump `_version.py` → `0.4.0`
- [ ] Merge `feat/shoelace-frontend` → `main` (squash or rebase, depending on
  history cleanliness)
- [ ] Push tag `v0.4.0` — publish workflow auto-creates PyPI release +
  GitHub Release (per `a24231e`)
- [ ] Bump brew formula in `homebrew-tap`
- [ ] Deploy to mbair: `pip install --upgrade chatwire` (with
  `--no-cache-dir` per `reference_pipx_upgrade_cache.md`)
- [ ] Update HANDOFF.md to reflect 0.4.0 deploy state
- [ ] Delete this plan doc — its job is done
