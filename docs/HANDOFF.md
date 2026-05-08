# Handoff — Flowbite UI Rewrite (10 chunks)

> Rip out Shoelace + Open Props. Rebuild UI with Tailwind CSS + Flowbite.
> Goal: look like the Flowbite chat room screenshot — polished, modern, designed.

## 1. State as of 2026-05-08

- **PyPI**: chatwire 0.9.1 live (send bug hotfix).
- **mbair**: running 0.9.1, healthz green (port 8723).
- **Tests**: 135, all green.
- **Current UI stack**: Tailwind CSS CDN + Flowbite 4.0.1.
  Shoelace + Open Props removed. App is unstyled — rebuild in progress (chunk 2/10 next).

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

### Chunk 2: Login page ☐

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

Flowbite UI rewrite chunk 2/10: Login page.

Chunk 1 (scaffold) is done — Shoelace/Open Props gone, Tailwind+Flowbite in place,
style.css gutted, _bridge.css stripped to color vars only.

Chunk 2 tasks — file: web/templates/_login.html

The login page currently has hand-rolled CSS classes (login-body, login-shell,
login-card, login-field, login-error, login-foot). Replace the entire page with
a Flowbite card + form layout. Use only Tailwind utility classes — no custom CSS.

1. Body: center the card vertically and horizontally on a neutral-50 background.
   Use: <body class="bg-gray-50 min-h-screen flex items-center justify-content-center">

2. Card: Flowbite card style — white bg, rounded-lg, shadow-md, max-w-sm, w-full,
   p-6, mx-auto.

3. Heading: text-2xl font-bold text-gray-900 mb-1. Subtitle: text-sm text-gray-500 mb-5.

4. Error banner (if error): Flowbite danger alert — bg-red-50 border border-red-300
   text-red-800 text-sm rounded-lg p-3 mb-4.

5. Password label + input: Flowbite form field.
   Label: block mb-2 text-sm font-medium text-gray-900.
   Input: bg-gray-50 border border-gray-300 text-gray-900 text-sm rounded-lg
          focus:ring-blue-500 focus:border-blue-500 block w-full p-2.5.

6. Submit button (already replaced in chunk 1 — verify it looks correct):
   w-full text-white bg-blue-600 hover:bg-blue-700 font-medium rounded-lg text-sm px-5 py-2.5

7. Version footer: text-center text-xs text-gray-500 mt-4.

8. Keep all: form action/method, hidden inputs (next, csrf_token), autofocus,
   autocomplete, required, Jinja {{ }} variables.

9. Remove from style.css: any remaining .login-* rules (there should be none
   since style.css was gutted in chunk 1 — just verify).

After: run pytest (135 must pass), commit, push to origin main.
Do NOT bump version or deploy.
Update HANDOFF.md: mark chunk 2 done (☐ → ☑), write chunk 3 prompt in §6.
```
