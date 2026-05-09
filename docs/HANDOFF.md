# Handoff — Wave 6 Complete / Post-wave State

> Wave 6 (accessibility / screen reader support) shipped as v1.6.0.
> No wave 7 is currently planned. The project is in maintenance mode.

## 1. State

- **PyPI**: chatwire 1.6.0 (wave 6 shipped: ARIA roles, skip-nav, focus mgmt).
- **mbair**: running 1.6.0, healthz green (`{"ok":true,"release":"1.6.0"}`).
- **Tests**: 781 passing (770 original + 11 new accessibility tests).
- **Wave 6 progress**: complete.

## 2. What shipped in wave 6

### Accessibility pass (v1.6.0 — 2026-05-09)

All changes are additive — no visual changes for sighted users.

**Templates**:
- `_conversation.html`: `<div id="messages">` → `role="log" aria-live="polite" aria-label="Conversation messages"`. Compose input: `aria-label="Type a message"`. Send button: `aria-label="Send message"`. Focus kept in compose box after optimistic send.
- `_messages.html`: Each `<div class="msg">` now has `role="article"` + `aria-label="{{ sender }}, {{ ts }}"`. Gallery grid: `role="group" aria-label="Image gallery, N photos"`. Gallery images: meaningful alt text (`"Image sent by {{ sender }}"`). Video/audio: `aria-label="{{ filename }}"`.
- `_conversations.html`: `<ul>` has `role="list"`. Each `<li>` has `role="listitem"`. Each conversation link has `aria-label` with name + preview + unread count.
- `index.html`: `<aside id="sidebar">` → `<nav id="sidebar" aria-label="Conversations">`. `<main>` has `aria-label="Chat"`. Skip-nav link (`href="#messages" class="sr-only"`) added at top of `<body>`. Focus management in `htmx:afterSettle`: moves focus to `#composer-body` after conversation switch; marks active conversation with `aria-current="page"`.
- `_popout.html`: messages div gets `role="log" aria-live="polite"`. Compose + send get `aria-label`.

**CSS**:
- `style.css`: Added `.sr-only` utility class (position:absolute, clip-based, focus-reveal).

**Tests**:
- `tests/test_accessibility.py`: 11 new tests covering role=log, aria-live, role=article, aria-label, skip-nav, sidebar nav landmark, main aria-label, convolist roles, composer labels, sr-only CSS, no-div/span-onclick audit.

## 3. Task list

No outstanding tasks. The codebase is in a clean, tested state.

## 4. Follow-ups

Potential future work (not committed):

- **Demo database**: Sample `chat.db` with fake data for demos/screenshots. See `project_demo_database.md` memory.
- **Outgoing photo thumbnail bug**: Investigate whether outgoing photos load full-size instead of thumb on mbair. See `project_outgoing_thumb_bug.md` memory.
- **Link preview phase 2**: OG scraping for link previews. See `project_link_previews.md` memory.
- **Plugin signature verification**: Next item in the plugin roadmap. See `project_plugin_system.md` memory.

## 5. No active chunks

Wave 6 is complete. No chunks in flight.

## 6. Next prompt

No next session planned. If starting a new wave, write a new HANDOFF.md
describing the goals, and populate §5 with the spec and §6 with the
opening prompt.
