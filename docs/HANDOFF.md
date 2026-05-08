# Handoff — Flowbite UI Rewrite (10 chunks)

> Rip out Shoelace + Open Props. Rebuild UI with Tailwind CSS + Flowbite.
> Goal: look like the Flowbite chat room screenshot — polished, modern, designed.

## 1. State as of 2026-05-07

- **PyPI**: chatwire 0.9.1 live (send bug hotfix).
- **mbair**: running 0.9.1, healthz green (port 8723).
- **Tests**: 135, all green.
- **Current UI stack**: Tailwind CSS CDN + Flowbite 4.0.1.
  Shoelace + Open Props removed. Login page, sidebar, header+composer, message bubbles, media viewer + spinners, settings page, contact/group-info page done — rebuild in progress (chunk 9/10 next).
- **Note**: No remaining sl-* component references in _conversation.html, _history_page.html, settings templates, or _contact.html. Wizard templates (chunk 9) still use sl-button and sl-input.

## 2. What shipped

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

### Chunk 9: Setup wizard ☐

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

Flowbite UI rewrite chunk 9/10: Setup wizard.

Chunks 1–8 are done. Now port the 7 wizard templates from legacy CSS/Shoelace
to Tailwind/Flowbite. Read each file first, then apply the changes below.

FILES TO EDIT (read each before editing):
  web/templates/wizard/index.html
  web/templates/wizard/_permissions.html
  web/templates/wizard/_identity.html
  web/templates/wizard/_telegram.html
  web/templates/wizard/_whitelist.html
  web/templates/wizard/_security.html
  web/templates/wizard/_done.html

─────────────────────────────────────────────
GLOBAL SUBSTITUTION RULES (apply to all 7 files)
─────────────────────────────────────────────

sl-button replacements — use these exact class strings:

  Default (back/cancel) button with hx-* attrs:
    <button type="button"
            class="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50"
            hx-...>LABEL</button>

  Primary button with hx-* attrs:
    <button type="button"
            class="px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700"
            hx-...>LABEL</button>

  Primary submit button (type="submit"):
    <button type="submit"
            class="px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700">
      LABEL</button>

  Disabled primary button (permissions step Next →):
    <button type="button"
            class="px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
            {% if fda.status != "ok" or automation.status != "ok" %}disabled{% endif %}
            hx-...>LABEL</button>

  sl-button with href= (no hx-*, acts as a link — _permissions.html "Open Settings"
  and _done.html "Open the bridge →"):
    <a href="THE_HREF"
       class="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 inline-flex items-center">
      LABEL</a>
    (For _done.html's primary "Open the bridge →" use bg-blue-600 text-white no border.)

sl-input replacement:
    <input name="NAME" type="TYPE_OR_TEXT" placeholder="..." value="..."
           autocomplete="..." spellcheck="false"
           class="block w-full px-3 py-2 text-sm border border-gray-300 rounded-lg focus:ring-blue-500 focus:border-blue-500 bg-white">
  Keep all existing name=, placeholder=, value=, autocomplete=, id= attrs exactly.
  For _security.html's password input, type="password".

─────────────────────────────────────────────
FILE: web/templates/wizard/index.html
─────────────────────────────────────────────

9a. Keep the entire <head> exactly as-is (CDN links are already Tailwind/Flowbite).

9b. Replace <body class="wizard-body"> with:
      <body class="min-h-screen bg-gray-50">

9c. Replace <div class="wizard-shell"> with:
      <div class="flex h-screen overflow-hidden">

9d. Replace <aside class="wizard-nav"> block (keep all Jinja/hx-* logic, just
    restyle — the <ol> inner markup changes too):
      <aside class="w-56 flex-shrink-0 bg-white border-r border-gray-200 flex flex-col p-6 overflow-y-auto">
        <h1 class="text-lg font-bold text-gray-900 mb-6">Setup</h1>
        <ol class="space-y-1 flex-1">
          {% for s in steps %}
          <li>
            <a href="/setup?step={{ s }}"
               hx-get="/setup/step/{{ s }}"
               hx-target="#wizard"
               hx-swap="innerHTML"
               class="flex items-center gap-3 px-3 py-2 rounded-lg text-sm
                      {% if s == step %}bg-blue-50 text-blue-700 font-semibold
                      {% elif loop.index0 < step_index %}text-green-700 hover:bg-gray-100
                      {% else %}text-gray-600 hover:bg-gray-100{% endif %}">
              <span class="w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold flex-shrink-0
                           {% if loop.index0 < step_index %}bg-green-100 text-green-700
                           {% elif s == step %}bg-blue-100 text-blue-700
                           {% else %}bg-gray-100 text-gray-500{% endif %}">
                {% if loop.index0 < step_index %}✓{% else %}{{ loop.index }}{% endif %}
              </span>
              <span class="truncate">{{ step_titles[s] }}</span>
            </a>
          </li>
          {% endfor %}
        </ol>
        <p class="text-xs text-gray-400 mt-6">
          Once configured, the main UI is at <a href="/" class="text-blue-600 hover:underline">/</a>.
        </p>
      </aside>

9e. Replace <main id="wizard" class="wizard-main"> with:
      <main id="wizard" class="flex-1 overflow-y-auto p-8">

─────────────────────────────────────────────
FILE: web/templates/wizard/_permissions.html
─────────────────────────────────────────────

9f. Replace <section class="wizard-step"> with:
      <section class="max-w-xl">

9g. Replace <h2>…</h2> with:
      <h2 class="text-xl font-bold text-gray-900 mb-2">Step 1 — macOS permissions</h2>

9h. Replace <p class="lead">…</p> with:
      <p class="text-sm text-gray-600 mb-6">…same text…</p>

9i. Replace each <div class="probe-row"> with a flex row:
      <div class="flex items-start gap-4 py-4 border-b border-gray-100">
        <div class="flex-1 min-w-0">
          <div class="probe-name">…keep inner strong + small exactly…</div>
          <div class="probe-status probe-{{ X.status }} mt-1 text-sm
                      {% if X.status == 'ok' %}text-green-600{% else %}text-red-600{% endif %}">
            …keep the if/else text…
          </div>
        </div>
        <div class="probe-action flex-shrink-0">
          …sl-button with href → <a> per global rule…
        </div>
      </div>

9j. Replace <div class="wizard-actions"> with:
      <div class="flex gap-3 mt-6">
    (Apply same wrapper to ALL wizard-actions divs in all files.)

9k. Replace <p class="wizard-hint">…</p> with:
      <p class="mt-4 text-sm text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-4 py-3">…same text…</p>

─────────────────────────────────────────────
FILE: web/templates/wizard/_identity.html
─────────────────────────────────────────────

9l. <section class="wizard-step"> → <section class="max-w-xl">
    <h2> → <h2 class="text-xl font-bold text-gray-900 mb-2">
    <p class="lead"> → <p class="text-sm text-gray-600 mb-6">

9m. Replace <ul class="self-picks"> with:
      <ul class="space-y-2 mb-6">
    Replace each <li> in the self-picks list with:
      <li class="flex items-center gap-3">
        <label class="flex items-center gap-3 text-sm cursor-pointer">
          <input type="checkbox" name="self" value="{{ h }}"
                 {% if h in configured %}checked{% endif %}
                 class="w-4 h-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500">
          <code class="font-mono text-gray-800">{{ h }}</code>
          …keep small tags exactly…
        </label>
      </li>

9n. Replace <p class="wizard-hint"> (the "No accounts detected" hint) with the
    same amber hint style from 9k.

9o. Replace <label class="wizard-field"> with:
      <label class="block mb-6">
        <span class="block text-sm font-medium text-gray-700 mb-1">Add another handle</span>
        …sl-input → <input> per global rule…
        <small class="block text-xs text-gray-500 mt-1">…same text…</small>
      </label>

─────────────────────────────────────────────
FILE: web/templates/wizard/_telegram.html
─────────────────────────────────────────────

9p. Same section/h2/lead replacements as above.

9q. Replace <details class="wizard-howto"> with:
      <details class="mb-6 border border-gray-200 rounded-lg overflow-hidden">
        <summary class="px-4 py-3 text-sm font-medium text-gray-700 bg-gray-50 cursor-pointer hover:bg-gray-100">
          How to get a bot token</summary>
        <div class="px-4 py-3 text-sm text-gray-600">
          <ol class="list-decimal list-inside space-y-1">
            …keep all <li> content exactly, keep <a> and <code> tags…
          </ol>
        </div>
      </details>

9r. Replace each <label class="wizard-field"> with the block label pattern from 9o.
    Apply global sl-input → <input> rule.

9s. Replace <div class="probe-row"> (the "Test token" row) with:
      <div class="flex items-center gap-3 mb-6">
        …sl-button → <button> per global rule (default style), keep hx-include attr…
        <span id="tg-test-result" class="text-sm"></span>
      </div>

─────────────────────────────────────────────
FILE: web/templates/wizard/_whitelist.html
─────────────────────────────────────────────

9t. Same section/h2/lead replacements.
    The hx-get="/settings" div stays exactly as-is (it loads the settings
    whitelist fragment via HTMX — do not touch it).
    Replace <p class="loading"> with:
      <p class="text-sm text-gray-400 animate-pulse">loading whitelist…</p>

─────────────────────────────────────────────
FILE: web/templates/wizard/_security.html
─────────────────────────────────────────────

9u. Same section/h2/lead replacements.

9v. Replace <div class="wizard-hint"> (the "Password protection is on" block) with:
      <div class="mb-6 p-4 bg-blue-50 border border-blue-200 rounded-lg text-sm text-blue-800">
        …keep inner <p> content exactly, keep the <a> tag…
      </div>

9w. Replace <div class="login-error" …> with:
      <div class="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700" role="alert">
        {{ error }}</div>

9x. Apply label/input pattern from 9o for the password field.

─────────────────────────────────────────────
FILE: web/templates/wizard/_done.html
─────────────────────────────────────────────

9y. Same section/h2 replacements (no lead paragraph here, just the wizard-restart divs).

9z. Replace each <div class="wizard-restart"> with:
      <div class="mb-6 p-4 bg-white border border-gray-200 rounded-lg shadow-sm">
        <h3 class="text-base font-semibold text-gray-900 mb-2">…same h3 text…</h3>
        …keep inner content (p, pre, code, ul, li, a) exactly…
      </div>

─────────────────────────────────────────────
RULES
─────────────────────────────────────────────
- Do NOT change any Python files, test files, or any template not listed above.
- Preserve all hx-* attrs, href, name=, id=, value=, and Jinja expressions exactly.
- After edits: run pytest (135 must pass), commit, push to origin main.
- Do NOT bump version or deploy.
- Update HANDOFF.md: mark chunk 9 done (☐ → ☑), write chunk 10 prompt in §7.
```
