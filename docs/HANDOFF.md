# Handoff — Wave 6: Accessibility / Screen Reader Support (1 chunk)

> Make the web UI screen-reader friendly. No visual changes for sighted
> users. No separate "accessible mode" — the main UI just works with
> VoiceOver / NVDA / JAWS. Ship as v1.6.0.

## 1. State

- **PyPI**: chatwire 1.5.0 (wave 5 shipped: toolbar, onboarding docs, plugin READMEs).
- **mbair**: running 1.5.0, healthz green.
- **Tests**: 770 passing (all green).
- **Wave 6 progress**: not started.

## 2. Architecture decisions

No new architecture. This wave is additive HTML attribute changes and
minor template refactoring. No new dependencies. No JS behavior changes
for sighted users.

## 3. Task list

1. [ ] Accessibility pass on web UI templates + JS

## 4. Follow-ups

None planned after this wave ships.

## 5. Chunks

### Chunk 1: Accessibility pass

**Goal**: Make the chat UI work well with screen readers (VoiceOver, NVDA,
JAWS) without changing the visual appearance for sighted users.

**Changes — templates**:

1. **Message container** (`_conversation.html`):
   - Change `<div class="messages" id="messages">` to
     `<div class="messages" id="messages" role="log" aria-live="polite" aria-label="Conversation messages">`.
   - `role="log"` tells screen readers this is a live-updating log region.
   - `aria-live="polite"` announces new messages without interrupting.

2. **Individual messages** (`_messages.html`):
   - Add `role="article"` to each `<div class="msg ...">`.
   - Add `aria-label` with sender + timestamp context, e.g.
     `aria-label="{{ m.sender_name or 'You' }}, {{ m.date_str }}"`.
   - This gives screen readers a useful summary when navigating messages.

3. **Compose input** (`_conversation.html`):
   - Ensure the textarea/input has `<label>` or `aria-label="Type a message"`.
   - Ensure the send button has `aria-label="Send message"`.

4. **Conversation list** (`_conversations.html`):
   - Add `role="list"` to the conversation container.
   - Add `role="listitem"` to each conversation entry.
   - Add `aria-label` with contact name + last message preview.
   - Mark the active conversation with `aria-current="true"`.

5. **Images and media** (`_messages.html`):
   - Images already have `alt="{{ a.name }}"` — verify this is meaningful
     (filename is OK but "Image from Alice" is better). For user-uploaded
     images without descriptions, use `alt="Image sent by {{ m.sender_name or 'You' }}"`.
   - Video/audio elements: add `aria-label` with filename.
   - Gallery grid: add `aria-label="Image gallery, {{ n }} photos"`.

6. **Modals and popups** (`_settings.html`, `_popout.html`, etc.):
   - Add `role="dialog"` and `aria-modal="true"` to modal containers.
   - Add `aria-label` to each dialog.
   - Ensure Escape closes modals (likely already works).

7. **Navigation landmarks** (`index.html`):
   - Wrap the sidebar in `<nav aria-label="Conversations">`.
   - Wrap the main chat area in `<main aria-label="Chat">`.
   - Add skip-nav link: `<a href="#messages" class="sr-only focus:not-sr-only">Skip to messages</a>` at the top.
   - Add a Tailwind `sr-only` utility if not already present (`.sr-only { position:absolute; width:1px; height:1px; overflow:hidden; clip:rect(0,0,0,0); border:0; }`).

8. **Interactive elements audit**:
   - Grep for `<div onclick`, `<span onclick`, or any non-semantic clickable
     elements. Replace with `<button>` where appropriate or add
     `role="button" tabindex="0"` + keyboard handler.
   - Ensure all `<button>` and `<a>` elements have accessible text
     (visible label, `aria-label`, or `aria-labelledby`).
   - SVG icons used as buttons must have `aria-hidden="true"` if the
     parent has a label, or `aria-label` if standalone.

**Changes — JavaScript** (`web/static/js/`):

9. **New message announcements**:
   - The `aria-live="polite"` on the message container should handle this
     automatically when new message DOM nodes are appended. Verify that
     htmx swaps (hx-swap) trigger the live region. If not, add a small
     helper that sets a visually-hidden `aria-live` announcer div with
     "New message from [sender]" text after each append.

10. **Focus management**:
    - After sending a message, keep focus in the compose box (don't let
      it jump to the new message).
    - After switching conversations, move focus to the compose box.

**Changes — CSS**:
11. Add `sr-only` class if not already present. No other CSS changes.

**Testing**:
- Run `pytest` — all existing tests must pass.
- Add a test that renders `_messages.html` and checks for `role="log"`,
  `aria-live`, and `aria-label` attributes on the container.
- Add a test that verifies individual messages have `role="article"` and
  `aria-label`.
- Add a test for the skip-nav link.
- Grep the codebase for any remaining `<div onclick` or `<span onclick`
  after the audit.

**Verify**: All tests pass. `git grep 'role="log"'` returns the message
container. `git grep 'aria-live'` returns at least one hit. `git grep
'<div onclick\|<span onclick'` returns zero hits. No visual changes
(the only new visible element is the skip-nav link, which is sr-only
unless focused).

**Ship**: Bump `_version.py` to 1.6.0, commit, tag v1.6.0, push tag.
Upgrade mbair, restart launchd agents, health-check. Skip visual QA
(headless — these are attribute-only changes, no layout impact). Update
HANDOFF.md to reflect wave 6 complete.

## 6. Next prompt

```
Read docs/HANDOFF.md. You are starting wave 6: accessibility / screen
reader support. This is a single-chunk wave.

Follow the spec in §5 chunk 1 exactly. The changes are all additive HTML
attributes (role, aria-live, aria-label) and minor semantic tag swaps.
No visual changes for sighted users.

Key files to edit:
- web/templates/_conversation.html (message container, compose input)
- web/templates/_messages.html (individual message bubbles, media)
- web/templates/_conversations.html (sidebar conversation list)
- web/templates/index.html (landmarks, skip-nav)
- web/templates/_settings.html (modal roles)
- web/templates/_popout.html (modal roles)
- web/static/js/ (focus management, live region verification)
- web/static/css/ or tailwind config (sr-only class)

Steps:
1. Read each template file listed above before editing.
2. Apply the 11 changes described in §5.
3. Audit for any remaining <div onclick or <span onclick — fix them.
4. Run pytest. Fix any failures.
5. Add the 3 new accessibility tests described in the spec.
6. Run pytest again — all green.
7. Bump _version.py to 1.6.0.
8. Commit all changes, tag v1.6.0, push tag.
9. Wait ~2min for PyPI, upgrade mbair:
   ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir --index-url https://pypi.org/simple/ chatwire==1.6.0"
10. Restart launchd:
    ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge && /bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake"
11. Health check: ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
12. Update HANDOFF.md: mark wave 6 complete, clear §6.
```

## 7. Verbatim opening prompt for next session

```
Read docs/HANDOFF.md. You are starting wave 6: accessibility / screen
reader support. This is a single-chunk wave.

Follow the spec in §5 chunk 1 exactly. The changes are all additive HTML
attributes (role, aria-live, aria-label) and minor semantic tag swaps.
No visual changes for sighted users.

Key files to edit:
- web/templates/_conversation.html (message container, compose input)
- web/templates/_messages.html (individual message bubbles, media)
- web/templates/_conversations.html (sidebar conversation list)
- web/templates/index.html (landmarks, skip-nav)
- web/templates/_settings.html (modal roles)
- web/templates/_popout.html (modal roles)
- web/static/js/ (focus management, live region verification)
- web/static/css/ or tailwind config (sr-only class)

Steps:
1. Read each template file listed above before editing.
2. Apply the 11 changes described in §5.
3. Audit for any remaining <div onclick or <span onclick — fix them.
4. Run pytest. Fix any failures.
5. Add the 3 new accessibility tests described in the spec.
6. Run pytest again — all green.
7. Bump _version.py to 1.6.0.
8. Commit all changes, tag v1.6.0, push tag.
9. Wait ~2min for PyPI, upgrade mbair:
   ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir --index-url https://pypi.org/simple/ chatwire==1.6.0"
10. Restart launchd:
    ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge && /bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake"
11. Health check: ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
12. Update HANDOFF.md: mark wave 6 complete, clear §6.
```
