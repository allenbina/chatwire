# Handoff — Flowbite UI Rewrite (10 chunks)

> Rip out Shoelace + Open Props. Rebuild UI with Tailwind CSS + Flowbite.
> Goal: look like the Flowbite chat room screenshot — polished, modern, designed.

## 1. State as of 2026-05-07

- **PyPI**: chatwire 0.9.1 live (send bug hotfix).
- **mbair**: running 0.9.1, healthz green (port 8723).
- **Tests**: 135, all green.
- **Current UI stack**: Tailwind CSS CDN + Flowbite 4.0.1.
  Shoelace + Open Props removed. All 9 of 10 UI chunks done — only cleanup/dark mode/release (chunk 10) remains.
- **Note**: No remaining sl-* component references anywhere in the template tree. All wizard templates ported in chunk 9.

## 2. What shipped

- **Chunk 9** (4899d38): Setup wizard ported to Tailwind/Flowbite. `index.html`: flex h-screen layout, aside nav with numbered/checked step indicators (blue=active, green=done, gray=future). `_permissions.html`: flex probe rows, green/red status text, `<a>` link buttons for Open Settings, disabled Next → conditional, amber hint box. `_identity.html`: checkbox list, amber no-accounts hint, block label/input for extra handle. `_telegram.html`: styled details/summary accordion, block label inputs, inline test-token flex row. `_whitelist.html`: animate-pulse loading text. `_security.html`: blue info box for has_password state, red error alert, password input. `_done.html`: white card panels for restart + what's-next, primary `<a>` for Open the bridge →. All `sl-button` and `sl-input` removed.
- **Chunk 8** (555afcc): Contact/group-info page ported to Tailwind/Flowbite. `_contact.html`: flex-col outer wrapper, Tailwind header with SVG back chevron `<a>`, centered hero contact card with rounded avatar + fallback JS, Flowbite card for handles/members (divide-y rows, wl-cap badges), Flowbite card for media gallery (grid-cols-3, rounded-lg thumbnails, video play overlay badge).
- **Chunk 7** (a75f519): Settings page ported to Tailwind/Flowbite. `_settings.html`: Tailwind header, Flowbite card wrappers, SVG sync button, flex wl-add form. `_appearance_card.html`: native `<select>` replaces `sl-select`, hx-trigger updated. `_password_card.html`: inline SVG lock/unlock icons, plain `<button>` elements, Tailwind-styled inputs. `_whitelist_rows.html`: divide-y list, flex item rows, SVG × remove button.
- **Chunk 6** (d61bd62): Media viewer `sl-dialog` → Tailwind overlay div with backdrop-click-to-close; `sl-spinner` → Flowbite SVG spinner in both `_conversation.html` and `_history_page.html`; ghost delivery badge `sl-badge` → `<span>` with Tailwind classes.

## 3. Scope

**STAYS (do not touch)**:
- All Python backend code (web/main.py, all routes)
- HTMX (all hx-* attributes preserved)
- All inline JS (push notifications, SSE, optimistic send, emoji picker,
  media viewer, mobile nav, scroll anchoring)
- Form names, hidden inputs, CSRF tokens
- emoji-picker custom element (independent of Shoelace)
- Service worker, web push
- All test files
- pyproject.toml

**GOES**:
- Shoelace CDN imports + all sl-* components
- Open Props CDN import
- _bridge.css Shoelace mapping (--sl-* tokens, --app-space-*, --app-shadow-*)
- ~90% of style.css (rebuilt with Tailwind classes)
- 20 theme files (temporarily — light/dark only at first)

## 4. CDN setup (all 3 HTML heads)

```html
<script src="https://cdn.tailwindcss.com"></script>
<link href="https://cdn.jsdelivr.net/npm/flowbite@4.0.1/dist/flowbite.min.css" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/flowbite@4.0.1/dist/flowbite.min.js"></script>
```

Keep HTMX + emoji-picker CDN links unchanged.

## 5. Chunks

Each chunk: edit templates, run pytest (135 must pass), commit, push to main.
Do NOT bump version or deploy until chunk 10.

### Chunk 1: Scaffold — swap CDN imports, gut style.css ☑

Swap all 3 HTML heads: remove Shoelace + Open Props CDN, add Tailwind +
Flowbite CDN. Gut style.css to just: global reset, body grid, mobile media
queries for sidebar/main toggle. Simplify _bridge.css to just --app-color-*
vars. In index.html: replace sl-icon-button (dismiss) with Flowbite button,
rewrite showToast() to create Flowbite toast HTML instead of sl-alert.
App will look broken after this — expected.

### Chunk 2: Login page ☑

Flowbite card + form input + button + alert. Replace all login CSS.
See Flowbite docs: forms, buttons, alerts.

### Chunk 3: Sidebar — conversation list ☑

Flowbite list group with avatars, names, previews, timestamps, badges.
Gear icon as Flowbite icon button. Avatar fallbacks with Tailwind.

### Chunk 4: Conversation header + composer ☑

Header: flex with back button (SVG chevron), name, info button.
Composer: Flowbite input + primary button + icon buttons for attach/emoji.
Keep all HTMX + JS handlers unchanged.

### Chunk 5: Message bubbles ☑

Flowbite chat bubble component. "me" = blue right-aligned, "them" = gray
left-aligned. Replace sl-badge with Flowbite badge. Replace sl-spinner
with Flowbite spinner SVG. Update ghost message JS to use new classes.

### Chunk 6: Media viewer dialog ☑

Replace sl-dialog with Flowbite modal or custom overlay div. Fullscreen
overlay with bg-black/80. Update media viewer JS to show/hide div instead
of dialog.show()/dialog.hide().

### Chunk 7: Settings page ☑

Flowbite cards for each section. Flowbite inputs, buttons, list groups.
Replace sl-select/sl-option with native select + Flowbite classes. Update
hx-trigger from "change from:sl-select" to "change from:select".

### Chunk 8: Contact/group info page ☑

Large avatar, Flowbite list group for handles, CSS grid gallery with
rounded-lg thumbnails, Flowbite badges for capabilities.

### Chunk 9: Setup wizard ☑

Flowbite stepper for navigation, Flowbite forms for each step. Replace
sl-input with Flowbite inputs, sl-button with Flowbite buttons. Flowbite
accordion for collapsible sections, alerts for hints.

### Chunk 10: Cleanup + dark mode + release ☐

Clean remaining CSS. Wire dark mode (auto-detect prefers-color-scheme).
Remove unused theme files. Bump to 1.0.0. Full ship cycle: tag, PyPI,
deploy to mbair, brew tap.

## 6. Reference

- Flowbite chat bubble: https://flowbite.com/docs/components/chat-bubble/
- Flowbite forms: https://flowbite.com/docs/components/forms/
- Flowbite buttons: https://flowbite.com/docs/components/buttons/
- Flowbite modal: https://flowbite.com/docs/components/modal/
- Flowbite sidebar: https://flowbite.com/docs/components/sidebar/
- Flowbite avatar: https://flowbite.com/docs/components/avatar/
- Flowbite badge: https://flowbite.com/docs/components/badge/
- Flowbite toast: https://flowbite.com/docs/components/toast/
- Flowbite alert: https://flowbite.com/docs/components/alerts/
- Flowbite spinner: https://flowbite.com/docs/components/spinner/
- Flowbite dark mode: https://flowbite.com/docs/customize/dark-mode/
- Plan file: .claude/plans/cozy-bouncing-globe.md
- Web port on mbair: 8723

## 7. Verbatim opening prompt for next session

```
Continuing chatwire. Read docs/HANDOFF.md first.

Flowbite UI rewrite chunk 10/10: Cleanup + dark mode + release.

Chunks 1–9 are done. This is the final chunk. Steps:

─────────────────────────────────────────────
STEP A: CSS CLEANUP
─────────────────────────────────────────────

Read web/static/style.css and web/static/themes/_bridge.css first.

A1. In style.css, delete any rule that references a class that no longer
    exists in the templates (wizard-body, wizard-shell, wizard-nav,
    wizard-main, wizard-step, wizard-actions, wizard-hint, wizard-field,
    wizard-howto, wizard-restart, wizard-foot, probe-row, probe-name,
    probe-action, probe-status, self-picks, lead, login-error, etc.).
    Keep only rules that are still genuinely used (e.g. body layout grid,
    mobile breakpoints, .ghost class used by JS, any utility not covered
    by Tailwind).

A2. In _bridge.css, delete any --sl-* token overrides (Shoelace is gone).
    Keep only --app-color-* vars and any other custom properties still
    referenced in the remaining CSS or templates.

A3. Run: grep -r "sl-" web/templates/ web/static/
    Output should be empty (no sl-* anywhere). If any remain, fix them.

─────────────────────────────────────────────
STEP B: DARK MODE
─────────────────────────────────────────────

B1. In web/static/style.css, add at the bottom:

    @media (prefers-color-scheme: dark) {
      body { background-color: #111827; color: #f9fafb; }
      /* sidebar */
      #sidebar { background-color: #1f2937; border-color: #374151; }
      /* composer */
      #composer { background-color: #1f2937; border-color: #374151; }
      /* inputs */
      input, textarea, select {
        background-color: #374151 !important;
        border-color: #4b5563 !important;
        color: #f9fafb !important;
      }
    }

    These are coarse fallbacks — Tailwind dark: classes in templates take
    precedence where they exist. Do NOT add dark: prefixes to every
    template class; the media-query approach is enough for now.

─────────────────────────────────────────────
STEP C: VERSION BUMP + RELEASE
─────────────────────────────────────────────

C1. Bump version in chatwire/_version.py from 0.9.1 → 1.0.0.

C2. Run pytest (135 must pass).

C3. Commit all changes (CSS cleanup, _bridge.css, _version.py) with:
      feat(release): chunk 10 — CSS cleanup, dark mode, bump to 1.0.0

C4. Tag and push:
      git tag v1.0.0
      git push origin main
      git push origin v1.0.0
    (GitHub Actions will publish to PyPI automatically.)

C5. Wait ~2 min for PyPI CDN, then deploy to mbair:
      ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install \
        --no-cache-dir --index-url https://pypi.org/simple/ chatwire==1.0.0"
      ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge && \
                 /bin/launchctl kickstart -k gui/501/dev.chatwire.web && \
                 /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake"
      ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"

C6. Brew tap update:
    - Clone or pull github.com/allenbina/homebrew-tap on plinux.
    - Edit the formula: bump version to 1.0.0, update sha256 (get from
      PyPI release page or `pip download chatwire==1.0.0` + sha256sum).
    - Commit and push the tap.

─────────────────────────────────────────────
STEP D: HANDOFF UPDATE
─────────────────────────────────────────────

D1. Update HANDOFF.md: mark chunk 10 done (☐ → ☑), update §1 to reflect
    v1.0.0 on PyPI and mbair, §2 to describe what shipped, clear §7
    (no next session needed — rewrite is complete).

─────────────────────────────────────────────
RULES
─────────────────────────────────────────────
- Do NOT change any Python files other than _version.py.
- Do NOT change any test files.
- Preserve all hx-* attrs and Jinja expressions in templates.
- Visual QA (screenshots) requires mbair GUI — skip, note in HANDOFF.md.
- If PyPI publish fails or mbair deploy fails, send ntfy alert and stop.
```
