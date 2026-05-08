# Handoff — Flowbite UI Rewrite (10 chunks)

> Rip out Shoelace + Open Props. Rebuild UI with Tailwind CSS + Flowbite.
> Goal: look like the Flowbite chat room screenshot — polished, modern, designed.

## 1. State as of 2026-05-07

- **PyPI**: chatwire 0.9.1 live (send bug hotfix).
- **mbair**: running 0.9.1, healthz green (port 8723).
- **Tests**: 135, all green.
- **Current UI stack**: Tailwind CSS CDN + Flowbite 4.0.1.
  Shoelace + Open Props removed. Login page, sidebar, header+composer, message bubbles, media viewer + spinners done — rebuild in progress (chunk 7/10 next).
- **Note**: No remaining sl-* component references in _conversation.html or _history_page.html. Settings page (chunk 7) still uses sl-select and sl-input.

## 2. What shipped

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

### Chunk 7: Settings page ☐

Flowbite cards for each section. Flowbite inputs, buttons, list groups.
Replace sl-select/sl-option with native select + Flowbite classes. Update
hx-trigger from "change from:sl-select" to "change from:select".

### Chunk 8: Contact/group info page ☐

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

Flowbite UI rewrite chunk 7/10: Settings page.

Chunks 1–6 are done. Now port the settings page templates from Shoelace to
Tailwind/Flowbite. Four files to touch — read each one first:

  web/templates/_settings.html
  web/templates/_appearance_card.html
  web/templates/_password_card.html
  web/templates/_whitelist_rows.html

─────────────────────────────────────────────
FILE 1: web/templates/_settings.html
─────────────────────────────────────────────

1a. Replace the back-button + header with Tailwind (same pattern as
    _conversation.html):
      <header class="flex items-center gap-2 px-4 py-3 border-b border-gray-200 bg-white flex-shrink-0">
        <button type="button" class="back-btn p-2 rounded-lg text-gray-500 hover:bg-gray-100"
                aria-label="back to conversations"
                onclick="window.__showSidebar && window.__showSidebar()">
          <svg class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="2"
               viewBox="0 0 24 24" stroke-linecap="round" stroke-linejoin="round">
            <path d="M15 18l-6-6 6-6"/>
          </svg>
        </button>
        <div class="flex-1 min-w-0">
          <h2 class="text-sm font-semibold text-gray-900 truncate">Settings</h2>
          <small class="text-xs text-gray-500 truncate block">whitelist: who the bridge will relay</small>
        </div>
      </header>

1b. Replace the outer <div class="settings" ...> wrapper with:
      <div class="settings flex flex-col overflow-y-auto"
           hx-on::load="document.getElementById('main').dataset.handle = '__settings__'">

1c. Replace <section class="settings-block"> wrappers with Flowbite card divs:
      <div class="p-4 bg-white border border-gray-200 rounded-lg shadow-sm mb-4 mx-4">
    and close with </div>. Replace <h3> inside with:
      <h3 class="text-base font-semibold text-gray-900 mb-3">…</h3>

1d. Self handles list — replace <ul class="self-list"> with:
      <ul class="space-y-1 text-sm text-gray-700 font-mono mb-2">
    and each <li> with <li class="px-2 py-1 bg-gray-50 rounded">{{ h }}</li>

1e. Sync button — replace the sl-button.sync-btn with a Flowbite secondary
    button, keeping all hx-* attrs exactly:
      <button type="button"
              class="sync-btn inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 focus:ring-2 focus:ring-gray-200"
              title="reload Contacts lookup for autocomplete"
              hx-post="/refresh_contacts"
              hx-target=".settings"
              hx-swap="outerHTML">
        <svg class="w-3.5 h-3.5" viewBox="0 0 24 24" aria-hidden="true">
          <path fill="currentColor" d="M12 4V1L7 6l5 5V7a5 5 0 0 1 5 5 5 5 0 0 1-.55 2.27l1.46 1.46A7 7 0 0 0 19 12a7 7 0 0 0-7-7zm-5.45 4.27L5.09 6.81A7 7 0 0 0 5 12a7 7 0 0 0 7 7v3l5-5-5-5v3a5 5 0 0 1-5-5 5 5 0 0 1 .55-2.73z"/>
        </svg>
        Sync
      </button>

1f. Whitelist add form — replace the sl-button[type=submit] with:
      <button type="submit"
              class="px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 focus:ring-4 focus:ring-blue-300">
        add
      </button>
    Style the text input:
      class="flex-1 block py-2 px-3 text-sm text-gray-900 bg-white border border-gray-300 rounded-lg focus:ring-blue-500 focus:border-blue-500"
    Wrap the form in a flex row: class="wl-add flex gap-2 mb-2"

─────────────────────────────────────────────
FILE 2: web/templates/_appearance_card.html
─────────────────────────────────────────────

2a. Replace <section class="settings-block" id="appearance-card"> with:
      <div class="p-4 bg-white border border-gray-200 rounded-lg shadow-sm mb-4 mx-4" id="appearance-card">

2b. Replace <h3> with:
      <h3 class="text-base font-semibold text-gray-900 mb-3">Appearance</h3>

2c. Replace sl-select + sl-option with a native <select>. The hx-trigger must
    change from "change from:sl-select" to "change from:select". The JS
    onchange must read the native select value. Replace the entire <form> with:
      <form class="appearance-form"
            hx-post="/api/settings/theme"
            hx-trigger="change from:select"
            hx-target="#appearance-card"
            hx-swap="outerHTML"
            hx-on::after-request="if(event.detail.successful){window.__applyTheme(this.querySelector('select[name=theme]').value)}">
        <label class="flex flex-col gap-1 text-sm text-gray-700 mb-2">
          <span class="font-medium">Theme</span>
          <select name="theme"
                  class="block py-2 px-3 text-sm text-gray-900 bg-white border border-gray-300 rounded-lg focus:ring-blue-500 focus:border-blue-500">
            {% for t in themes %}
            <option value="{{ t.slug }}" {% if t.slug == web_theme %}selected{% endif %}>{{ t.label }}</option>
            {% endfor %}
          </select>
        </label>
      </form>

2d. Close with </div> instead of </section>.

─────────────────────────────────────────────
FILE 3: web/templates/_password_card.html
─────────────────────────────────────────────

3a. Replace <section class="settings-block" id="password-card"> with:
      <div class="p-4 bg-white border border-gray-200 rounded-lg shadow-sm mb-4 mx-4" id="password-card">

3b. Replace <h3> with:
      <h3 class="text-base font-semibold text-gray-900 mb-3">Web UI password</h3>

3c. Replace the two <sl-icon name="lock-fill"> and <sl-icon name="unlock">
    with inline SVG icons. For lock (has_password = true):
      <svg class="w-4 h-4 inline mr-1" fill="currentColor" viewBox="0 0 24 24">
        <path d="M12 1a5 5 0 0 0-5 5v3H5a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V11a2 2 0 0 0-2-2h-2V6a5 5 0 0 0-5-5zm0 2a3 3 0 0 1 3 3v3H9V6a3 3 0 0 1 3-3zm0 9a2 2 0 1 1 0 4 2 2 0 0 1 0-4z"/>
      </svg>
    For unlock (has_password = false):
      <svg class="w-4 h-4 inline mr-1" fill="currentColor" viewBox="0 0 24 24">
        <path d="M12 1a5 5 0 0 0-5 5h2a3 3 0 0 1 6 0v3H5a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V11a2 2 0 0 0-2-2H9V6a5 5 0 0 0-5-5z"/>
      </svg>

3d. Replace all sl-button elements with plain <button> elements:
    - Primary button:
        <button type="submit"
                class="px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 focus:ring-4 focus:ring-blue-300">
          Change password
        </button>
    - Danger button (remove password):
        <button type="submit" name="clear" value="1"
                class="px-4 py-2 text-sm font-medium text-white bg-red-600 rounded-lg hover:bg-red-700 focus:ring-4 focus:ring-red-300">
          Remove password
        </button>
    - Set password (primary, no name/value):
        <button type="submit"
                class="px-4 py-2 text-sm font-medium text-white bg-blue-600 rounded-lg hover:bg-blue-700 focus:ring-4 focus:ring-blue-300">
          Set password
        </button>

3e. Style wizard-field labels: class="flex flex-col gap-1 text-sm text-gray-700 mb-3"
    Style password inputs: class="block py-2 px-3 text-sm text-gray-900 bg-white border border-gray-300 rounded-lg focus:ring-blue-500 focus:border-blue-500"

3f. Close with </div> instead of </section>.

─────────────────────────────────────────────
FILE 4: web/templates/_whitelist_rows.html
─────────────────────────────────────────────

4a. Replace <ul id="wl-rows" class="wl-rows"> with:
      <ul id="wl-rows" class="wl-rows divide-y divide-gray-100">

4b. Empty state: class="empty py-4 text-sm text-gray-400 text-center"

4c. Each <li> (non-group and group) — keep existing span structure but use
    flex layout: class="flex items-center gap-2 py-2 text-sm"
    - wl-name: class="wl-name font-medium text-gray-900 truncate flex-1"
    - wl-handle: class="wl-handle text-xs text-gray-500 font-mono truncate"
    - wl-cap: keep existing class (backend sets cap_class) + add "text-xs px-1.5 py-0.5 rounded font-medium"
    - Replace the sl-button remove buttons with:
        <button type="submit"
                class="wl-remove-btn ml-auto p-1 text-gray-400 hover:text-red-500 rounded"
                title="remove">
          <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2"
               viewBox="0 0 24 24">
            <line x1="18" y1="6" x2="6" y2="18"/>
            <line x1="6" y1="6" x2="18" y2="18"/>
          </svg>
        </button>
      (Keep the surrounding <form> with all hx-* attrs and hidden inputs exactly.)

─────────────────────────────────────────────
RULES
─────────────────────────────────────────────
- Do NOT change any Python files, test files, or any template not listed above.
- Preserve all hx-* attrs, csrf_token inputs, and form names exactly.
- After edits: run pytest (135 must pass), commit, push to origin main.
- Do NOT bump version or deploy.
- Update HANDOFF.md: mark chunk 7 done (☐ → ☑), write chunk 8 prompt in §6.
```
