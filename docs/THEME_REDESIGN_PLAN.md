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

- ☑ **Phase 0** — Scaffold
- ☑ **Phase 1** — Migrate `style.css` to `--app-*` vars
- ⏸ **Phase 2** — Port editor themes (3 batches) — *deferred*
- ⏸ **Phase 3** — Theme switcher UI — *deferred*
- ☑ **Phase 4** — Component conversion to Shoelace
- ☐ **Phase 5** — Ship — *next*

### Re-ordering note (added Phase 1)

Phases 2 and 3 are about themes (porting 14 editor palettes + a
switcher UI). They're independent of the Shoelace migration — Phase 4
only depends on Phase 1's `--app-*` vocabulary, which is now in place.
The user's interest is the Shoelace component switch itself, not the
theme catalogue, so we're jumping 1 → 4 → 5 and treating 2/3 as
optional follow-ups (revive after ship if there's appetite).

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

The Windows-side recipe in the original Phase 0 notes turned out to
be useless: chat.db is macOS-only, so the UI renders empty (just a
spinning "loading…") and you can't QA anything that involves real
conversations or layout-with-content. Phase 1's color migration was
mechanical enough to verify by diffing served CSS, but anything
touching layout (Phase 4) needs real data.

**Use mbair, not Windows.** Setup is one-time:

```bash
# From the dev box (Windows): copy working tree to mbair
tar -cf - --exclude=.venv --exclude=__pycache__ --exclude=.git . \
  | ssh mbair "mkdir -p ~/dev/chatwire-shoelace && tar -xf - -C ~/dev/chatwire-shoelace"

# On mbair: start dev server on port 8725, sharing the production
# chat.db (SQLite handles concurrent reads). Production stays on 8723.
ssh mbair "cd ~/dev/chatwire-shoelace && \
  nohup ~/.local/pipx/venvs/chatwire/bin/python -m uvicorn web.main:app \
    --port 8725 --host 0.0.0.0 \
    > /tmp/chatwire-shoelace-dev.log 2>&1 < /dev/null & disown"
```

Then hit `http://192.168.50.89:8725/` from any device on the LAN.

The dev server reuses production's pipx-managed Python venv (so no
new pip install needed); the local cwd takes precedence on `sys.path`,
so `~/dev/chatwire-shoelace/`'s code wins over the installed package.

**Re-syncing after local edits:** rerun the tar+ssh, then `touch
~/dev/chatwire-shoelace/web/main.py` on mbair *before* restarting
uvicorn, then restart it (`pkill -f 'uvicorn web.main:app --port
8725'` then re-launch). Or add `--reload` to uvicorn if iterating
heavily.

The `touch` is load-bearing: `BUILD_ID` (the `?v=...` cache-buster
on `<link>` and `<script>` tags) is computed at uvicorn startup as
`git rev-parse HEAD` of the repo root, falling back to
`web/main.py`'s mtime. Since the tar above excludes `.git`, the
mbair tree has no `.git` and BUILD_ID always uses the mtime
fallback. Without the touch, the cache-buster stays the same across
syncs and the browser serves stale CSS/JS from disk cache — the
HTML changes (no-store), but the styling does not, and the page
*looks* unchanged even though the templates are right. Hit by the
2026-05-06 Phase 4 chrome-strip QA; the fix is the touch.

**Caveat:** the dev server has full send capability against your real
Messages.app — a misclick on Send will send a real iMessage. Don't
click Send during visual QA.

The mbair dev env at `~/dev/chatwire-shoelace/` is intentionally
persistent — leave it in place across phases.

### Self-screenshot loop (mandatory before committing UI chunks)

Set up on 2026-05-06 after a chain of "user can't tell if it
deployed" failures. The agent must screenshot any visible change
*before* declaring a chunk shipped.

- venv: `~/.local/cw-shot/` (Python 3.14 + Playwright + bundled
  chromium-headless-shell). Self-contained; does not touch the
  production chatwire venv.
- helper: `~/dev/cw-shot.py` — `cw-shot.py <url> <out.png> [--click <selector>] [--wait N]`.
  `--click` is required for partials that only render correctly
  inside the htmx-swapped main shell (e.g. `/settings` via
  `#sidebar .sidebar-foot .gear`). Hitting `/settings` directly
  returns a bare partial without `<head>`, so Shoelace's autoloader
  never runs and `<sl-button>` etc. render as unstyled text — that
  is *not* a regression, it is the partial-without-shell.

Standard chunk loop:

```bash
# 1. edit locally
# 2. sync
tar -cf - --exclude=.venv --exclude=__pycache__ --exclude=.git \
          --exclude=dist --exclude=chatwire.egg-info web/static web/templates \
  | ssh mbair "tar -xf - -C ~/dev/chatwire-shoelace"
# 3. bump cache buster + restart (touch is load-bearing — see "Re-syncing" above)
ssh mbair "touch ~/dev/chatwire-shoelace/web/main.py && \
           pkill -f 'uvicorn web.main:app --port 8725' ; sleep 1 ; \
           cd ~/dev/chatwire-shoelace && \
             nohup ~/.local/pipx/venvs/chatwire/bin/python -m uvicorn web.main:app \
               --port 8725 --host 0.0.0.0 \
               > /tmp/chatwire-shoelace-dev.log 2>&1 < /dev/null & disown"
# 3a. pkill is flaky on this box — verify only one process is on :8725
ssh mbair "lsof -iTCP:8725 -sTCP:LISTEN -t | xargs ps -p"
# (if multiple PIDs, kill -9 the older ones)
# 4. screenshot
ssh mbair "~/.local/cw-shot/bin/python ~/dev/cw-shot.py \
             http://localhost:8725/ /tmp/shot.png --wait 3 [--click <sel>]"
scp mbair:/tmp/shot.png C:/Users/allen/Downloads/
# 5. read the PNG with the Read tool, eyeball, decide
# 6. commit only if the screenshot reflects the intended change
```

A side-by-side screenshot of `:8723` (production) vs `:8725` (dev)
is the cheapest way to confirm a chunk produced a real visible
diff. Use the same `--click` path on both ports — `:8723`'s gear
selector is `#sidebar .sidebar-head .gear`; `:8725`'s is
`#sidebar .sidebar-foot .gear` (post-chrome-strip).

### Handoff for Phase 1

When next session opens, read the "Phase 1" section below. The bridge's
`--app-*` vars are dormant in style.css today (still hardcoded);
Phase 1 wires style.css to them.

---

## Phase 1 — Migrate `style.css` to vars

**Goal:** every color in `style.css` becomes `var(--app-*)`. Default
theme refresh: drop iOS blue, drop Apple system font.

### Tasks

- [x] Sweep `style.css` (681 lines), replace literal hex/rgb with
  `var(--app-color-*)`. Bridge vocabulary expanded to ~26 slots
  covering surfaces, text, accents, status callouts, bubbles, code
  blocks, and avatar fallbacks.
- [x] Replace `-apple-system, system-ui, sans-serif` font stack with
  `system-ui, sans-serif` — no vendor-specific keywords. Modern
  browsers all resolve `system-ui` to the platform UI font (San
  Francisco / Segoe UI / etc.).
- [x] Refresh `default.css` to drop iOS blue. Picked Tailwind blue-500
  (`#3b82f6` / hover `#2563eb`); SMS bubble shifted from `#30d158` to
  Tailwind green-500 (`#22c55e`). Body greys swapped to Tailwind's
  zinc/slate ramp.
- [x] Visual QA — *deferred.* Mechanical correctness verified by
  diffing served CSS, but a side-by-side A/B of the colors didn't
  surface a meaningful judgment ("looks the same" — the blue is in
  the same hue family, font is San Francisco both ways on macOS).
  Decision: ship and adjust if the user dislikes it on real use.
  The right tool for visual QA arrives in Phase 4 anyway.
- [x] Commit Phase 1
- [x] Update HANDOFF.md → next session reads Phase 4 (skipping 2/3)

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

## Phase 4 — Layout revamp + Shoelace components

**Goal:** redesign the chrome to match modern chat apps (iMessage,
Telegram, WhatsApp), then swap native controls for Shoelace
components. The original Phase 4 was a pure component swap; the user
took one look at the Phase-1 UI and called the legacy layout itself
"not great" — so the scope grew.

### Layout problems with the legacy UI

These are the user's specific complaints from after Phase 1 landed:

- **"CONVERSATIONS" header above the conversation list is redundant.**
  The list is obviously conversations. iMessage, Telegram, WhatsApp
  have no header label.
- **Settings access is in a weird spot.** Currently it's a tiny gear
  icon next to the redundant header. Modern chat apps put settings
  either at the bottom of the sidebar (Discord, WhatsApp's "you" tab)
  or behind a hamburger/profile area at the top (Telegram, Slack).
- **General "looks legacy" feeling.** The row design, headers,
  spacing all read as utilitarian rather than chat-app-native.

### Reference points

- **iMessage** (the bridge IS iMessage, this is the closest reference):
  toolbar with new-message button + search, then conversation list,
  no labels. Settings live in the app menu — for a web app we need
  somewhere on-screen.
- **Telegram Web:** hamburger top-left of sidebar opens drawer with
  Settings, Saved Messages, etc.
- **Discord:** gear icon at the bottom of sidebar.
- **WhatsApp Web:** profile area at bottom-left, three-dot menu for
  settings.

### Tasks (rough order — sub-commits as we go)

- [x] **Strip the legacy chrome.** Removed `.sidebar-head` (h2 +
  inline gear) from `_conversations.html` and the matching CSS rules.
- [x] **Pick a settings home.** Discord-style: gear pinned to a new
  `.sidebar-foot` at the bottom of `#sidebar`, separated by a thin
  top border. Auto-mode chose the plan's default proposal; the
  Telegram hamburger alternative is still available if the user
  prefers it after seeing the result.
- [x] **Tighten the sidebar header.** Implicit in the strip — there
  is no header bar anymore, just the conversation list flush to the
  top. Search input deferred to a later chunk if needed.
- [x] **Modernize conversation rows.** Avatar 36→44px, gap 10→12,
  padding 8→10/12, dropped per-row `border-bottom` (hover-only
  divider), name bumped to 15px with single-line ellipsis,
  preview down to 13px. Most importantly: timestamp format moved
  from absolute "YYYY-MM-DD HH:MM" to iMessage-style relative
  (today→HH:MM, yesterday→"Yesterday", this week→weekday, this
  year→"Mon DD", older→ISO date) via a new `_short_ts()` in
  `web/main.py`. The full `_ts()` is unchanged for message-bubble
  timestamps — only the convolist call site was switched. Mobile
  override drops its 40px avatar rule (now inherits 44px) and
  keeps tighter horizontal padding.
- [x] **Header above the open conversation.** Desktop now centers
  the name + subtitle (text-align: center on `#main header` and
  `align-items: center` on `.header-text`), name 15px / subtitle
  12px. Bottom border swapped from `--app-color-border` to
  `--app-color-border-subtle` so the header stops shouting. Mobile
  retains the back-button + left-aligned text layout (overrides the
  desktop centering inside the @media block) — true-centering with
  a left-side back button needs absolute positioning, deferred.
- [x] **Composer.** `<input type="text" id="composer-body">` →
  `<sl-input pill>`; `<button type="submit">send</button>` →
  `<sl-button variant="primary" pill type="submit">`. The combined
  `composer input[type=text], composer button, composer attach-btn`
  height/radius rule was unbundled — `.attach-btn` keeps its 38px
  pill, `.composer sl-input { --sl-input-height-medium: 38px }`
  pulls sl-input to match. Mobile font-size override moved from
  `.composer input[type=text] { font-size: 16px }` to
  `.composer sl-input { --sl-input-font-size-medium: 16px }` so
  iOS still doesn't auto-zoom on focus. Native attach-btn (the +
  label-for-file-input) and emoji-btn (with SVG) left alone — their
  shapes are special-purpose and a Shoelace conversion would cost
  more than it'd buy.

  Form association: sl-input/sl-button are form-associated since
  Shoelace 2.4, so `name="body"` and `type="submit"` continue to
  work without changes to `__beforeSend`/`__handleSendResponse`.
  insertAtCursor (emoji-picker → composer) uses `selectionStart`,
  `setSelectionRange`, `.value` — all proxied by sl-input.
  Untested with a real Send in this chunk; flag if it regresses.
- [ ] **Component swaps for everything else** — original Phase 4
  task list, smallest blast radius first:
  1. [x] Update banner dismiss → `<sl-icon-button>` (`f60bc79`)
  2. [x] Settings + whitelist buttons → `<sl-button>` (`78910ed`)
  3. [⏸] Whitelist add input → `<sl-input>` — *deferred.* Shoelace
     2.18.0's `<sl-input>` does not bind to a `<datalist>` (no `list`
     attribute proxy in the chunk JS, and shadow-DOM inputs can't see
     light-DOM datalists anyway). Native `<input list=...>` autocomplete
     is the headline UX of this form. Revisit when we either accept
     the regression, build a custom suggestion list, or Shoelace adds
     the binding upstream.
  4. [x] Wizard buttons + inputs — every wizard `<button>` and
     `<a class="btn-*">` → `<sl-button>`; every text `<input>` →
     `<sl-input>`. Native `<input type="checkbox">` left alone (sl-checkbox
     would need a structural rework of the `<label>` wrapping). Dead
     `.btn-primary` / `.btn-secondary` / `.wizard-field input[type=text]`
     CSS rules removed; `.probe-row > sl-button { justify-self: start; }`
     added because sl-button (a custom-element host) stretches under
     grid's default `justify-items: stretch`, where native `<button>`
     doesn't.
  5. [x] Toast → `<sl-alert>`. `showToast()` now creates an `sl-alert`
     (variant `success`/`danger`, `closable`, `duration: 2500`),
     awaits `customElements.whenDefined('sl-alert')` to dodge the
     autoloader-upgrade race, then calls `alert.toast()`. The legacy
     `#toast` div + `toast-ok`/`toast-err` rules + `@keyframes toast-in`
     are gone. Mobile notch handling moved from `#toast { top: calc(12px
     + env(safe-area-inset-top)); ... }` to `sl-toast-stack { top:
     env(safe-area-inset-top, 0); }` (light-DOM rule overrides
     Shoelace's `:host { top: 0 }` in shadow DOM). cw-shot.py grew an
     `--evaluate <js>` flag for QA-firing event-driven UI like toasts;
     visually verified at desktop + 390×844 viewports.
- [x] **Conversation thread elements** — highest visual risk
  (bubbles, attachments, delivery indicators). Keep native HTML if
  Shoelace doesn't help.
  - [x] Delivery indicator `<span class="delivery {status}">` →
    `<sl-badge>` with variants (failed→`danger`, sent→`neutral`,
    pending→`warning` + `pulse`, ghost-status→`neutral` + `pulse`).
    Old per-status color rules in `style.css`
    (`.delivery.failed/.sent/.pending`) deleted — variant handles
    them. `.msg .delivery` keeps positioning + a local
    `--sl-font-size-small: 10px` override so the badge sits on the
    same baseline weight as the surrounding 10px ts text. Form
    association: nothing — these are display-only. Title attribute
    still works for hover hints (sl-badge's host element forwards
    it). The optimistic-send ghost-status created in JS was also
    converted (createElement('sl-badge') + setAttribute pulse/pill).
  - [x] Pending-attachment row (`<div class="attach pending">📎
    syncing…</div>`) → `<sl-spinner>` + `<span>syncing
    attachment…</span>`, with `.attach.pending` flipped to
    `inline-flex` for horizontal alignment. Visible motion now
    instead of a static emoji + dots.
  - [x] Bubbles, media (img/video/audio), file-link bubbles —
    *intentionally not converted*. No Shoelace component improves
    them and the styled native HTML is already token-driven.
  - QA: visually verified at desktop (1280×800) + mobile
    (390×844) by injecting mock badges/spinner via cw-shot.py
    `--evaluate` (since `delivered` is the common case and
    failed/sent/pending states are rare in real traffic).
- [x] **Inline media viewer.** Photos now open in an `<sl-dialog
  no-header>` overlay (95vw × 95vh, image `object-fit: contain`)
  instead of a new browser tab. Built into `_conversation.html`
  (re-runs on every htmx swap; old dialog/handlers go with the
  detached DOM). Nav: left/right chevron `<sl-icon-button>`s
  positioned over the dialog body (visibility toggled by
  position — hidden at first/last); close X top-right; Esc
  closes (sl-dialog default); clicking the dimmed backdrop
  closes (sl-dialog default). Keyboard ArrowLeft/ArrowRight
  cycle while dialog.open. Videos/audio left as native inline
  players — they already play in place and aren't a new-tab
  pain point. Touch swipe deferred — not part of MVP. The
  thumbnail anchor's `cursor: zoom-in` hints the click does
  something different now.
- [x] **Contact view + per-contact media gallery.** New `/contact` route
  + `_contact.html` template, full-page swap into `#main` (mirrors the
  settings/conversation pattern — simplest ship). Entry: an
  `<sl-icon name="info-circle">` button absolute-positioned to the
  top-right of the conversation header (chosen so it doesn't disturb
  the centred name; `.back-btn` was already absent on desktop, so a
  flex layout would have shifted the title). 1:1 view shows large
  avatar + name, all `_handles_for_canonical()` handles each with
  their `_capability_label()` badge, plus a thumbnail grid of every
  image/video exchanged across those handles (capped at
  `CONTACT_MEDIA_LIMIT = 200` most-recent). Group view shows the
  group name + member count, every chat member with name + handle +
  capability, and the same thumbnail grid scoped by chat GUID.
  Backend: `contact_for()` / `contact_for_group()` / `_group_members()`
  / two new SQL queries (`CONTACT_MEDIA_HANDLE_SQL` joining
  attachments via `handle_id` with `c.style=45`, and
  `CONTACT_MEDIA_GROUP_SQL` scoped by `c.guid`). `_cap_class_for()`
  helper extracted so the contact page and `_whitelist_rows()` share
  one badge-colour rule. Gallery uses `aspect-ratio: 1/1` cells in a
  `repeat(auto-fill, minmax(120px, 1fr))` grid (96px on phone); video
  thumbnails use the native `<video>` element with `#t=0.1` to grab
  the first-frame poster + a small ▶ overlay badge. QA: desktop +
  390×844 mobile shots taken via the
  `?open=<handle>` deep link → `--click .header-info` chain; group
  view via direct `htmx.ajax('GET','/contact?chat=…','#main')` because
  the existing `?openChat=` deep link races with auto-open-top.

### Visual QA pattern

Now that we have a real test surface (mbair dev env, see Phase 0's
"Dev-server pattern" section), each chunk gets eyeball-tested at
http://192.168.50.89:8725/ before committing. No Windows-side
attempts — they don't render real data.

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
- [ ] Migrate any surviving items from "Follow-ups" below into HANDOFF.md
- [ ] Delete this plan doc — its job is done

---

## Follow-ups (post-Phase 5)

Captured here so they don't get lost while the redesign is in flight.
Migrate to HANDOFF.md (or open issues) when this plan is deleted.

- **Conversation history paging.** `web/main.py:64` caps each thread at
  `HISTORY_LIMIT = 100` most-recent messages — no scroll-back UI to
  load older. Adequate for now; want a "load older" affordance for
  long threads.
- **Optional password protection.** The web UI currently has no auth —
  anyone on the LAN (and via `messages.allenbina.uk` if exposed) can
  read and send messages. Add an opt-in `web.password` config setting
  with a login flow (single shared password, not multi-user).
  Decisions to make: HTTP basic auth (simple, browser-native prompt)
  vs. a cookie-session login page (nicer UX). Settings UI: a row in
  the settings panel + a wizard step to choose during install.
  Probably belongs in its own minor release (0.5.0?) rather than
  bolted onto the redesign.
- **Telegram → external plugin.** Not everyone wants Telegram, but the
  bridge currently bundles it. Goal: extract `integrations/telegram/`
  into its own pip-installable package (`chatwire-telegram`?) and
  make chatwire's integration loader discover plugins via entry
  points instead of hardcoded imports. Scope drivers: config schema
  (telegram-specific keys move into the plugin's namespace), wizard
  step ownership (plugin contributes its own step), env-var prefix,
  and a migration path so existing 0.3.x users keep working.
  Considered doing this *before* the redesign to keep `feat/shoelace-frontend`
  scoped to UI; deferred because it's its own architecture project
  and would stall the v0.4.0 ship. Entry-point seam already
  partially in place — see `integrations/base.py` + the
  `0002_integration_split` migration. Likely v0.5.0 or v1.0.
