# Handoff — Flowbite UI Rewrite (10 chunks)

> Rip out Shoelace + Open Props. Rebuild UI with Tailwind CSS + Flowbite.
> Goal: look like the Flowbite chat room screenshot — polished, modern, designed.

## 1. State as of 2026-05-07

- **PyPI**: chatwire 0.9.1 live (send bug hotfix).
- **mbair**: running 0.9.1, healthz green (port 8723).
- **Tests**: 135, all green.
- **Current UI stack**: Tailwind CSS CDN + Flowbite 4.0.1.
  Shoelace + Open Props removed. Login page, sidebar, header+composer, message bubbles, media viewer + spinners, settings page done — rebuild in progress (chunk 8/10 next).
- **Note**: No remaining sl-* component references in _conversation.html, _history_page.html, or settings templates. Wizard templates (chunk 9) still use sl-button and sl-input. Contact/group info page (chunk 8) still needs porting.

## 2. What shipped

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

Flowbite UI rewrite chunk 8/10: Contact / group-info page.

Chunks 1–7 are done. Now port web/templates/_contact.html from legacy CSS
classes to Tailwind/Flowbite. Read the file first, then apply the changes
below.

─────────────────────────────────────────────
FILE: web/templates/_contact.html
─────────────────────────────────────────────

8a. Outer wrapper — keep the hx-on::load JS exactly, add flex column layout:
      <div class="contact flex flex-col overflow-y-auto"
           hx-on::load="
             const m = document.getElementById('main');
             delete m.dataset.handle;
             delete m.dataset.chat;
           ">

8b. Header — replace <header>…</header> with the same Tailwind header pattern
    used in _settings.html and _conversation.html. The back button is an <a>
    tag here (not a plain button) because it fires an hx-get — keep all hx-*
    attrs exactly:
      <header class="flex items-center gap-2 px-4 py-3 border-b border-gray-200 bg-white flex-shrink-0">
        <a class="back-btn p-2 rounded-lg text-gray-500 hover:bg-gray-100"
           aria-label="back to conversation"
           href="#"
           hx-get="{{ back_url }}"
           hx-target="#main"
           hx-swap="innerHTML">
          <svg class="w-5 h-5" fill="none" stroke="currentColor" stroke-width="2"
               viewBox="0 0 24 24" stroke-linecap="round" stroke-linejoin="round">
            <path d="M15 18l-6-6 6-6"/>
          </svg>
        </a>
        <div class="flex-1 min-w-0">
          <h2 class="text-sm font-semibold text-gray-900 truncate">{{ name }}</h2>
          {% if subtitle %}<small class="text-xs text-gray-500 truncate block">{{ subtitle }}</small>{% endif %}
        </div>
      </header>

8c. Contact body wrapper:
      <div class="contact-body flex-1 overflow-y-auto">

8d. Contact card (avatar + name + subtitle) — centered hero block:
      <div class="contact-card flex flex-col items-center py-6 px-4">
        {% if kind == 'group' %}
        <div class="w-16 h-16 rounded-full bg-gray-100 flex items-center justify-center text-2xl mb-3 contact-avatar">👥</div>
        {% else %}
        <img class="w-16 h-16 rounded-full object-cover mb-3 contact-avatar"
             src="/avatar?handle={{ handle | urlencode }}"
             onerror="this.replaceWith(Object.assign(document.createElement('div'), {className:'w-16 h-16 rounded-full bg-gray-200 flex items-center justify-center text-2xl font-semibold text-gray-600 mb-3 contact-avatar', textContent: '{{ (name[:1] or \"?\") | upper }}'}))"
             alt="">
        {% endif %}
        <div class="contact-name text-base font-semibold text-gray-900">{{ name }}</div>
        {% if subtitle %}<div class="contact-sub text-sm text-gray-500 mt-0.5">{{ subtitle }}</div>{% endif %}
      </div>

8e. Handles / members section — Flowbite card:
      <div class="p-4 bg-white border border-gray-200 rounded-lg shadow-sm mb-4 mx-4">
        <h3 class="text-base font-semibold text-gray-900 mb-3">{{ 'Members' if kind == 'group' else 'Handles' }}</h3>
        <ul class="contact-handles divide-y divide-gray-100">
          {% if kind == 'group' %}
            {% for m in members %}
            <li class="flex items-center gap-2 py-2 text-sm">
              <div class="flex-1 min-w-0">
                {% if m.name %}<span class="contact-handle-name font-medium text-gray-900 block truncate">{{ m.name }}</span>{% endif %}
                <span class="contact-handle-id text-xs text-gray-500 font-mono truncate block">{{ m.handle }}</span>
              </div>
              <span class="wl-cap {{ m.cap_class }} text-xs px-1.5 py-0.5 rounded font-medium">{{ m.capability }}</span>
            </li>
            {% else %}
            <li class="empty py-4 text-sm text-gray-400 text-center">no members listed</li>
            {% endfor %}
          {% else %}
            {% for h in handles %}
            <li class="flex items-center gap-2 py-2 text-sm">
              <span class="contact-handle-id font-mono text-gray-700 flex-1 truncate">{{ h.handle }}</span>
              <span class="wl-cap {{ h.cap_class }} text-xs px-1.5 py-0.5 rounded font-medium">{{ h.capability }}</span>
            </li>
            {% endfor %}
          {% endif %}
        </ul>
      </div>

8f. Photos & videos section — Flowbite card with CSS grid gallery:
      <div class="p-4 bg-white border border-gray-200 rounded-lg shadow-sm mb-4 mx-4">
        <h3 class="text-base font-semibold text-gray-900 mb-3">
          Photos &amp; videos
          {% if media %}<span class="contact-count ml-1 text-xs font-medium text-gray-500 bg-gray-100 px-1.5 py-0.5 rounded">{{ media | length }}</span>{% endif %}
        </h3>
        {% if media %}
        <div class="contact-gallery grid grid-cols-3 gap-1.5">
          {% for a in media %}
            {% if a.kind == 'video' %}
            <a class="contact-gallery-item relative block rounded-lg overflow-hidden bg-black aspect-square"
               href="/attachment?path={{ a.path | urlencode }}"
               target="_blank"
               title="{{ a.name }}">
              <video class="w-full h-full object-cover"
                     src="/attachment?path={{ a.path | urlencode }}#t=0.1"
                     preload="metadata" muted playsinline></video>
              <span class="contact-gallery-badge absolute inset-0 flex items-center justify-center text-white text-lg bg-black/20">▶</span>
            </a>
            {% else %}
            <a class="contact-gallery-item block rounded-lg overflow-hidden bg-gray-100 aspect-square"
               href="/attachment?path={{ a.path | urlencode }}"
               target="_blank"
               title="{{ a.name }}">
              <img class="w-full h-full object-cover"
                   src="/attachment?path={{ a.path | urlencode }}&size=thumb"
                   alt="{{ a.name }}" loading="lazy">
            </a>
            {% endif %}
          {% endfor %}
        </div>
        {% else %}
        <p class="contact-empty py-4 text-sm text-gray-400 text-center">No photos or videos exchanged yet.</p>
        {% endif %}
      </div>
    </div><!-- contact-body -->
  </div><!-- contact -->

(Remove the old </div> lines for contact-body and contact — they are now
 emitted inline above. Make sure the final file has exactly one root div.contact.)

─────────────────────────────────────────────
RULES
─────────────────────────────────────────────
- Do NOT change any Python files, test files, or any template not listed above.
- Preserve all hx-* attrs, href, and Jinja expressions exactly.
- After edits: run pytest (135 must pass), commit, push to origin main.
- Do NOT bump version or deploy.
- Update HANDOFF.md: mark chunk 8 done (☐ → ☑), write chunk 9 prompt in §7.
```
