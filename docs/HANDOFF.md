# Handoff — Flowbite UI Rewrite (10 chunks)

> Rip out Shoelace + Open Props. Rebuild UI with Tailwind CSS + Flowbite.
> Goal: look like the Flowbite chat room screenshot — polished, modern, designed.

## 1. State as of 2026-05-07

- **PyPI**: chatwire 0.9.1 live (send bug hotfix).
- **mbair**: running 0.9.1, healthz green (port 8723).
- **Tests**: 135, all green.
- **Current UI stack**: Tailwind CSS CDN + Flowbite 4.0.1.
  Shoelace + Open Props removed. Login page done — rebuild in progress (chunk 3/10 next).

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

### Chunk 3: Sidebar — conversation list ☐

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

Flowbite UI rewrite chunk 3/10: Sidebar — conversation list.

Chunks 1 (scaffold) and 2 (login page) are done. Tailwind+Flowbite in place,
login page is clean Tailwind. Now port the sidebar/conversation list.

Chunk 3 tasks — files: web/templates/index.html and any sidebar partials
(check web/templates/ for _sidebar* or _conv* partials).

The sidebar currently uses custom CSS classes. Replace with Flowbite + Tailwind:

1. Sidebar container: fixed or flex column, full height, w-80 (desktop), bg-white
   border-r border-gray-200. On mobile: hidden by default, shown when toggled.

2. Sidebar header: flex items-center justify-between px-4 py-3 border-b border-gray-200.
   Title: text-lg font-semibold text-gray-900.
   Gear/settings icon: Flowbite icon button — p-2 rounded-lg text-gray-500
   hover:bg-gray-100.

3. Conversation list: <ul> with divide-y divide-gray-100. Each item is a <li>
   with an <a> tag: flex items-center gap-3 px-4 py-3 hover:bg-gray-50 cursor-pointer.
   Active conversation: bg-blue-50.

4. Each conversation item layout:
   - Avatar (left): relative flex-shrink-0. 40×40 rounded-full bg-gray-200.
     If no image: initials in text-sm font-medium text-gray-600.
     Online badge: absolute bottom-0 right-0 w-3 h-3 bg-green-400 rounded-full
     border-2 border-white.
   - Text (flex-1 min-w-0):
     Top row: flex justify-between items-baseline.
       Name: text-sm font-semibold text-gray-900 truncate.
       Timestamp: text-xs text-gray-400 flex-shrink-0 ml-1.
     Bottom row: flex justify-between items-center.
       Preview: text-xs text-gray-500 truncate.
       Unread badge (if > 0): Flowbite badge — inline-flex items-center
       justify-center w-5 h-5 text-xs font-bold text-white bg-blue-600 rounded-full.

5. Keep all: hx-* attributes, data-* attributes, JS event handlers, HTMX targets,
   Jinja {{ }} variables and {% %} blocks. Do not remove any HTMX or JS.

6. Verify style.css has no sidebar-specific custom classes that conflict.

After: run pytest (135 must pass), commit, push to origin main.
Do NOT bump version or deploy.
Update HANDOFF.md: mark chunk 3 done (☐ → ☑), write chunk 4 prompt in §6.
```
