# Handoff — Flowbite UI Rewrite (10 chunks)

> Rip out Shoelace + Open Props. Rebuild UI with Tailwind CSS + Flowbite.
> Goal: look like the Flowbite chat room screenshot — polished, modern, designed.

## 1. State as of 2026-05-07

- **PyPI**: chatwire 0.9.1 live (send bug hotfix).
- **mbair**: running 0.9.1, healthz green (port 8723).
- **Tests**: 135, all green.
- **Current UI stack**: Tailwind CSS CDN + Flowbite 4.0.1.
  Shoelace + Open Props removed. Login page, sidebar, conversation header + composer done — rebuild in progress (chunk 5/10 next).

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

### Chunk 4: Conversation header + composer ☑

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

Flowbite UI rewrite chunk 5/10: Message bubbles.

Chunks 1–4 are done (scaffold, login, sidebar, header+composer). Now port the
message bubbles. Files: web/templates/_messages.html and web/static/style.css
(bubble-related rules).

Chunk 5 tasks:

1. Message bubbles — file: web/templates/_messages.html

   Read the file first to see the current structure. The template renders a
   list of message rows. Each row is a <div class="msg me"> or <div class="msg them">.
   Inside: a .bubble > .text for body text, .ts for timestamp, .attach for
   attachments, .delivery badge (sl-badge), and a .load-older spinner (sl-spinner).

   Replace with Flowbite/Tailwind:

   a) Row wrapper:
      - "me" (outgoing): flex flex-col items-end mb-3
      - "them" (incoming): flex flex-col items-start mb-3

   b) Bubble div:
      - "me": max-w-xs lg:max-w-md px-4 py-2 rounded-2xl rounded-br-sm
               bg-blue-600 text-white text-sm
      - "them": max-w-xs lg:max-w-md px-4 py-2 rounded-2xl rounded-bl-sm
                bg-gray-100 text-gray-900 text-sm

   c) Timestamp (.ts): text-xs text-gray-400 mt-1

   d) Delivery badge: replace <sl-badge variant="neutral" pill pulse> with a
      Flowbite inline badge — <span class="bg-gray-100 text-gray-500 text-xs
      font-medium px-2 py-0.5 rounded-full delivery ghost-status">. Keep the
      class names "delivery" and "ghost-status" — JS reads/writes them.

   e) Load-older div (class="load-older"): replace <sl-spinner> with Flowbite
      spinner SVG:
        <svg aria-hidden="true" class="w-6 h-6 text-gray-200 animate-spin
             fill-blue-600" viewBox="0 0 100 101" fill="none"
             xmlns="http://www.w3.org/2000/svg">
          <path d="M100 50.6C100 78.2 77.6 100.6 50 100.6S0 78.2 0 50.6
                   S22.4 0.6 50 0.6s50 22.4 50 50z" fill="currentColor"/>
          <path d="M93.9 39.0c2.9 0.8 4.8 3.8 4.1 6.7A48 48 0 0 1
                   11.8 82.6c-2.5-2-2.7-5.7-0.7-8.0s5.7-2.6 8.1-0.7
                   A35 35 0 0 0 82.7 46.9c0.7-2.9 3.7-4.8 6.7-4.1z-2.9
                   3.8-4.8 6.8-4.1z" fill="currentFill"/>
        </svg>
      Center it: load-older div gets class="flex justify-center py-4".

   f) Keep ALL hx-* attributes, data-* attrs, Jinja blocks, media <a> links,
      image/video/audio elements, and the ghost message JS class references
      (.msg.me.ghost, .bubble, .text, .ts, .ghost-status) exactly as-is —
      the JS in _conversation.html creates DOM nodes with these class names.

2. Style cleanup for bubbles in web/static/style.css:
   Remove old .msg, .bubble, .text, .ts, .delivery, .attach CSS rules that
   are now replaced by Tailwind. Keep any CSS that is NOT covered by Tailwind
   (e.g. media query breakpoints for layout, the #messages scroll container
   height/overflow rules, the ghost animation if any).

3. Do NOT change _conversation.html, the <script> blocks, or any other templates.

After: run pytest (135 must pass), commit, push to origin main.
Do NOT bump version or deploy.
Update HANDOFF.md: mark chunk 5 done (☐ → ☑), write chunk 6 prompt in §6.
```
