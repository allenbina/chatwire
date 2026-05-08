# Handoff — Flowbite UI Rewrite (10 chunks)

> Rip out Shoelace + Open Props. Rebuild UI with Tailwind CSS + Flowbite.
> Goal: look like the Flowbite chat room screenshot — polished, modern, designed.

## 1. State as of 2026-05-07

- **PyPI**: chatwire 0.9.1 live (send bug hotfix).
- **mbair**: running 0.9.1, healthz green (port 8723).
- **Tests**: 135, all green.
- **Current UI stack**: Tailwind CSS CDN + Flowbite 4.0.1.
  Shoelace + Open Props removed. Login page done, sidebar done — rebuild in progress (chunk 4/10 next).

## 2. What stays vs what goes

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

## 3. CDN setup (all 3 HTML heads)

```html
<script src="https://cdn.tailwindcss.com"></script>
<link href="https://cdn.jsdelivr.net/npm/flowbite@4.0.1/dist/flowbite.min.css" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/flowbite@4.0.1/dist/flowbite.min.js"></script>
```

Keep HTMX + emoji-picker CDN links unchanged.

## 4. Chunks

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

### Chunk 4: Conversation header + composer ☐

Header: flex with back button (SVG chevron), name, info button.
Composer: Flowbite input + primary button + icon buttons for attach/emoji.
Keep all HTMX + JS handlers unchanged.

### Chunk 5: Message bubbles ☐

Flowbite chat bubble component. "me" = blue right-aligned, "them" = gray
left-aligned. Replace sl-badge with Flowbite badge. Replace sl-spinner
with Flowbite spinner SVG. Update ghost message JS to use new classes.

### Chunk 6: Media viewer dialog ☐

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

## 5. Reference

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

## 6. Verbatim opening prompt for next session

```
Continuing chatwire. Read docs/HANDOFF.md first.

Flowbite UI rewrite chunk 4/10: Conversation header + composer.

Chunks 1–3 are done (scaffold, login, sidebar). Now port the conversation
view header and message composer. File: web/templates/_conversation.html.

Chunk 4 tasks:

1. Header (<header> element, currently uses custom classes back-btn,
   header-text, header-info and a Shoelace <sl-icon name="info-circle">):

   Replace with Tailwind:
   - Header wrapper: flex items-center gap-2 px-4 py-3 border-b border-gray-200
     bg-white flex-shrink-0
   - Back button (mobile only): p-2 rounded-lg text-gray-500 hover:bg-gray-100
     class="back-btn" (keep class name — JS uses window.__showSidebar via onclick).
     Use a left-chevron SVG inline (e.g. stroke-width 2, w-5 h-5).
   - Name/subtitle block (flex-1 min-w-0):
     h2: text-sm font-semibold text-gray-900 truncate
     small: text-xs text-gray-500 truncate block
   - Info button (the <a class="header-info">): p-2 rounded-lg text-gray-400
     hover:bg-gray-100 hover:text-gray-600. Replace <sl-icon name="info-circle">
     with an inline SVG info-circle (circle + "i" stroke, w-5 h-5).
     Keep all hx-get, hx-target, hx-swap, aria-label attributes unchanged.

2. Composer (<form class="composer">):

   Replace with Tailwind — keep class="composer" on the form (CSS may still
   reference it but we'll migrate). Layout:
   - Form: flex items-end gap-2 px-4 py-3 border-t border-gray-200 bg-white
     flex-shrink-0
   - Attach label (class="attach-btn", for="attach-input"): p-2 rounded-lg
     text-gray-500 hover:bg-gray-100 cursor-pointer. Text: keep "+" or use
     a paperclip SVG (w-5 h-5). Keep the <label> tag and for= attribute.
   - Emoji button (id="emoji-btn", class="emoji-btn"): p-2 rounded-lg
     text-gray-500 hover:bg-gray-100. Keep existing SVG emoji face icon.
     Keep id="emoji-btn" — JS wires to it by id.
   - Attach filename span (id="attach-name", class="attach-name"): text-xs
     text-gray-500 truncate max-w-24 (hidden when empty is fine via CSS/JS).
   - Text input (name="body", id="composer-body"): Flowbite input style —
     flex-1 block py-2.5 px-4 text-sm text-gray-900 bg-white border
     border-gray-300 rounded-full focus:ring-blue-500 focus:border-blue-500.
     Keep all existing attributes (placeholder, autofocus, name, id).
   - Send button (class="send-btn", type="submit"): Flowbite primary button —
     p-2 rounded-full bg-blue-600 text-white hover:bg-blue-700
     focus:ring-4 focus:ring-blue-300. Use a send/arrow SVG inline (w-5 h-5)
     instead of the text "send". Keep class="send-btn".
   - Hidden file input (id="attach-input"): keep exactly as-is (display:none).
   - Emoji popover (id="emoji-popover"): keep exactly as-is.

3. Keep everything else in _conversation.html completely unchanged:
   - The messages div, load-older div (sl-spinner stays for chunk 5)
   - The send-banner div
   - All hidden inputs (chat/handle)
   - The sl-dialog (stays for chunk 6)
   - ALL <script> blocks — do not touch any JS
   - All hx-* attributes, data-* attributes, Jinja blocks

4. Verify the back button still calls window.__showSidebar() on click (check
   the onclick attribute is preserved).

After: run pytest (135 must pass), commit, push to origin main.
Do NOT bump version or deploy.
Update HANDOFF.md: mark chunk 4 done (☐ → ☑), write chunk 5 prompt in §6.
```
