# Handoff — Flowbite UI Rewrite (10 chunks) ✅ COMPLETE

> Rip out Shoelace + Open Props. Rebuild UI with Tailwind CSS + Flowbite.
> Goal: look like the Flowbite chat room screenshot — polished, modern, designed.

## 1. State as of 2026-05-08

- **PyPI**: chatwire 1.0.0 live.
- **mbair**: running 1.0.0, healthz green (port 8723) — `{"ok":true,"version":"...","release":"1.0.0"}`.
- **Tests**: 135, all green.
- **Current UI stack**: Tailwind CSS CDN + Flowbite 4.0.1. Shoelace + Open Props fully removed.
- **Brew tap**: allenbina/homebrew-tap updated to v1.0.0 (sha256 of GitHub archive tarball).
- **All 10 chunks complete.** Rewrite is done.
- **Note**: Visual QA (screenshots) requires mbair GUI tools — skipped, not available headless.

## 2. What shipped

- **Chunk 10** (1f375c0): CSS cleanup, dark mode, version bump to 1.0.0, full ship cycle.
  - `style.css`: added `@media (prefers-color-scheme: dark)` fallbacks for body, #sidebar,
    #composer, and form inputs. Tailwind `dark:` classes in templates take precedence where present.
  - `_conversation.html`: updated stale JS comment (removed reference to old sl-dialog).
  - `_version.py`: bumped 0.9.1 → 1.0.0.
  - style.css and _bridge.css were already clean from prior chunks — no orphaned sl-* or
    wizard-*/login-* CSS remained.
  - GitHub Actions published to PyPI automatically on tag push.
  - Deployed to mbair via pipx venv pip install; all three launchd agents restarted; healthz green.
  - Brew tap formula updated (url + sha256) and pushed.

- **Chunk 9** (4899d38): Setup wizard ported to Tailwind/Flowbite.
- **Chunk 8** (555afcc): Contact/group-info page ported to Tailwind/Flowbite.
- **Chunk 7** (a75f519): Settings page ported to Tailwind/Flowbite.
- **Chunk 6** (d61bd62): Media viewer dialog + spinners ported to Tailwind/Flowbite.

## 3. Follow-ups (optional, no next session required)

- Visual QA on mbair: verify dark mode rendering on macOS with dark system theme set.
- Consider adding Tailwind `dark:` class variants to individual components for finer-grained
  dark mode (currently only coarse CSS media-query fallbacks are in place).
- Theme system (20 themes in `/web/static/themes/`) is wired but only light/dark
  auto-detect is active; the per-theme switcher UI could be re-enabled later.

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
### Chunk 2: Login page ☑
### Chunk 3: Sidebar — conversation list ☑
### Chunk 4: Conversation header + composer ☑
### Chunk 5: Message bubbles ☑
### Chunk 6: Media viewer dialog ☑
### Chunk 7: Settings page ☑
### Chunk 8: Contact/group info page ☑
### Chunk 9: Setup wizard ☑
### Chunk 10: Cleanup + dark mode + release ☑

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
- Web port on mbair: 8723

## 7. Verbatim opening prompt for next session

Rewrite complete. No follow-up session needed for this task.
