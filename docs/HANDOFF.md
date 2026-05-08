# Handoff — Flowbite UI Rewrite (10 chunks)

> Rip out Shoelace + Open Props. Rebuild UI with Tailwind CSS + Flowbite.
> Goal: look like the Flowbite chat room screenshot — polished, modern, designed.

## 1. State as of 2026-05-07

- **PyPI**: chatwire 0.9.1 live (send bug hotfix).
- **mbair**: running 0.9.1, healthz green (port 8723).
- **Tests**: 135, all green.
- **Current UI stack**: Tailwind CSS CDN + Flowbite 4.0.1.
  Shoelace + Open Props removed. Login page, sidebar, header+composer, message bubbles done — rebuild in progress (chunk 6/10 next).
- **Note**: load-older `sl-spinner` still present in `_conversation.html` and `_history_page.html` — will be replaced in chunk 6 (media viewer) since those files need touching anyway for the sl-dialog replacement.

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

### Chunk 5: Message bubbles ☑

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

Flowbite UI rewrite chunk 6/10: Media viewer dialog + load-older spinner.

Chunks 1–5 are done (scaffold, login, sidebar, header+composer, message
bubbles). Now replace the remaining Shoelace components in
web/templates/_conversation.html and web/templates/_history_page.html.

Chunk 6 tasks:

1. Media viewer — file: web/templates/_conversation.html

   Read the file first. Near the bottom, there is:
     <sl-dialog id="media-dialog" no-header class="media-dialog" label="photo viewer">
       <img id="media-dialog-img" alt="">
       <sl-icon-button name="chevron-left" class="media-prev" label="previous photo"></sl-icon-button>
       <sl-icon-button name="chevron-right" class="media-next" label="next photo"></sl-icon-button>
       <sl-icon-button name="x-lg" class="media-close" label="close"></sl-icon-button>
     </sl-dialog>

   Replace with a Tailwind overlay modal div:
     <div id="media-dialog" class="media-dialog fixed inset-0 z-50 flex items-center
          justify-center bg-black/80 hidden" role="dialog" aria-modal="true"
          aria-label="photo viewer">
       <img id="media-dialog-img" class="max-h-screen max-w-full rounded" alt="">
       <button type="button" class="media-prev absolute left-4 top-1/2 -translate-y-1/2
               p-2 rounded-full bg-black/50 text-white hover:bg-black/70"
               aria-label="previous photo">
         <svg class="w-6 h-6" fill="none" stroke="currentColor" stroke-width="2"
              viewBox="0 0 24 24"><path d="M15 18l-6-6 6-6"/></svg>
       </button>
       <button type="button" class="media-next absolute right-4 top-1/2 -translate-y-1/2
               p-2 rounded-full bg-black/50 text-white hover:bg-black/70"
               aria-label="next photo">
         <svg class="w-6 h-6" fill="none" stroke="currentColor" stroke-width="2"
              viewBox="0 0 24 24"><path d="M9 18l6-6-6-6"/></svg>
       </button>
       <button type="button" class="media-close absolute top-4 right-4 p-2 rounded-full
               bg-black/50 text-white hover:bg-black/70" aria-label="close">
         <svg class="w-6 h-6" fill="none" stroke="currentColor" stroke-width="2"
              viewBox="0 0 24 24">
           <line x1="18" y1="6" x2="6" y2="18"/>
           <line x1="6" y1="6" x2="18" y2="18"/>
         </svg>
       </button>
     </div>

   Update the media viewer <script> block in _conversation.html to use div
   show/hide instead of sl-dialog.show()/dialog.hide():
   - Replace `if (!dialog.open) dialog.show();` with `dialog.classList.remove('hidden');`
   - Replace `dialog.hide()` (2 occurrences) with `dialog.classList.add('hidden');`
   - Replace `if (!dialog.open) return;` (in keydown handler) with
     `if (dialog.classList.contains('hidden')) return;`
   - Also clicking the backdrop (click on the overlay div itself, not its children)
     should close it — add after the close button listener:
       dialog.addEventListener('click', (e) => {
         if (e.target === dialog) dialog.classList.add('hidden');
       });

2. Load-older spinner — two files:

   a) web/templates/_conversation.html (the initial load-older trigger):
      Replace:
        <div class="load-older" hx-get="..." hx-trigger="intersect once" hx-swap="outerHTML">
          <sl-spinner></sl-spinner>
        </div>
      With:
        <div class="load-older flex justify-center py-4"
             hx-get="..." hx-trigger="intersect once" hx-swap="outerHTML">
          <svg aria-hidden="true" class="w-6 h-6 text-gray-200 animate-spin fill-blue-600"
               viewBox="0 0 100 101" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M100 50.5908C100 78.2051 77.6142 100.591 50 100.591C22.3858 100.591 0 78.2051 0 50.5908C0 22.9766 22.3858 0.59082 50 0.59082C77.6142 0.59082 100 22.9766 100 50.5908ZM9.08144 50.5908C9.08144 73.1895 27.4013 91.5094 50 91.5094C72.5987 91.5094 90.9186 73.1895 90.9186 50.5908C90.9186 27.9921 72.5987 9.67226 50 9.67226C27.4013 9.67226 9.08144 27.9921 9.08144 50.5908Z" fill="currentColor"/>
            <path d="M93.9676 39.0409C96.393 38.4038 97.8624 35.9116 97.0079 33.5539C95.2932 28.8227 92.871 24.3692 89.8167 20.348C85.8452 15.1192 80.8826 10.7238 75.2124 7.41289C69.5422 4.10194 63.2754 1.94025 56.7698 1.05124C51.7666 0.367541 46.6976 0.446843 41.7345 1.27873C39.2613 1.69328 37.813 4.19778 38.4501 6.62326C39.0873 9.04874 41.5694 10.4717 44.0505 10.1071C47.8511 9.54855 51.7191 9.52689 55.5402 10.0491C60.8642 10.7766 65.9928 12.5457 70.6331 15.2552C75.2735 17.9648 79.3347 21.5619 82.5849 25.841C84.9175 28.9121 86.7997 32.2913 88.1811 35.8758C89.083 38.2158 91.5421 39.6781 93.9676 39.0409Z" fill="currentFill"/>
          </svg>
        </div>
      (Preserve all hx-* attrs exactly.)

   b) web/templates/_history_page.html — same replacement for its load-older div.

3. Ghost message delivery badge — file: web/templates/_conversation.html
   In the __beforeSend JS function, the ghost delivery badge is created as
   an sl-badge element. Replace:
     const tag = document.createElement('sl-badge');
     tag.className = 'delivery ghost-status';
     tag.setAttribute('variant', 'neutral');
     tag.setAttribute('pill', '');
     tag.setAttribute('pulse', '');
     tag.textContent = 'sending…';
   With:
     const tag = document.createElement('span');
     tag.className = 'delivery ghost-status bg-gray-100 text-gray-500 text-xs font-medium px-2 py-0.5 rounded-full';
     tag.textContent = 'sending…';

4. Do NOT change any Python files, test files, or other templates.

After: run pytest (135 must pass), commit, push to origin main.
Do NOT bump version or deploy.
Update HANDOFF.md: mark chunk 6 done (☐ → ☑), write chunk 7 prompt in §6.
```
