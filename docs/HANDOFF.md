# Handoff — Phase 28: QA & Polish

> Phase 27 shipped (10 chunks). Interactive QA session 2026-05-12 fixed
> multiple visual bugs. 800 pytest + 171 Vitest — all passing.

## §1 Current state

- **mbair**: v1.14.0 deployed via pip-from-git + scp'd frontend dist.
  All Phase 27 features + Phase 28 QA fixes live.
- **Tests**: 800 pytest / 171 Vitest — all green.
- **PyPI**: OIDC trusted publisher configured. v1.14.0 published successfully.
- **Deploy pipeline**: `dist/` now committed to git (removed from .gitignore).
  `pip install --force-reinstall --no-deps` from git works end-to-end.
- **Frontend**: Virtualizer removed — simple flex layout, no more overlap.

## §2 What shipped in Phase 28 QA (2026-05-12 interactive session)

1. **Theme CSS variables wired** — Components now consume --spacing-message,
   --font-size-message, --radius-bubble, --bubble-shadow, --bubble-tail,
   --spacing-sidebar, --font-size-sidebar, --sidebar-active-radius.
   Default/compact/flat are now visually distinct.

2. **Font sizes bumped to Flowbite** — Default message text 1rem (was 0.875rem).

3. **SMS "Sent" badge hidden** — "sent" is normal terminal state for SMS.

4. **Virtualizer removed** — Replaced @tanstack/react-virtual with simple
   flex layout. Eliminates all overlap bugs. 150 messages per page is trivial
   for the DOM.

5. **Reply chaining filtered** — iMessage sets reply_to_guid on every message
   (thread chaining). Now only shows reply quotes when parent is not the
   immediately preceding message.

6. **SMS fallback note removed** — "iMessage unavailable — sent via SMS" gone.
   Green bubble is sufficient signal.

7. **Contact info media clickable** — Images open in lightbox, videos in new tab.

8. **Reply quote icon** — Changed from 📎 to 🖼️ Photo.

9. **Scroll-to-bottom fix** — atBottomRef now resets on conversation switch.

10. **dist/ committed** — Removed from .gitignore, added .gitattributes for
    binary diff suppression. Deploy from git includes frontend.

11. **Sidebar active highlight** — New --sidebar-active-radius CSS variable.
    Compact theme has 0.5rem rounded highlight.

12. **8 new regression tests** — CSS variable consumption, SMS badge, theme
    variable references verified.

## §3 Open bugs (GitHub issues)

### #4 — Self-chat duplicate messages
- Self-chat (Allen Bina → Allen Bina) shows each message 2-4x
- Root cause: SQL joins both email + phone handle for same person
- Fix: GROUP BY m.ROWID or Python-side dedup
- Affects only the self-chat conversation

### #5 — SMS text-pattern reactions + tapback overlay
- Android SMS reactions arrive as plain text: `👍 to "original text"`
- Detect via regex, render as tapback badge on the matched message
- Also: move all tapbacks to overlay the parent bubble corner (iMessage-style)
  instead of below the bubble as pills

### #6 — Scroll-to-bottom unreliable with images
- Conversations with images sometimes don't scroll to bottom on open
- Images load async after scrollIntoView fires
- Fix: re-scroll on image load or ResizeObserver on container

## §4 Follow-ups (Phase 28+ candidates)

**High priority (bugs/polish)**:
- #4 Self-chat dedup
- #6 Scroll-to-bottom with images
- #5 SMS reaction detection + tapback overlay positioning

**Features from Phase 27 follow-ups**:
- #79 Theme color editor UI plugin (theme ecosystem now done)
- #39 Full semantic color picker (20 swatches with live editing)
- #73 Audio alerts — editable sounds, sound packs
- #53 Hiatus mode + reminders
- #44 Apprise notification plugin
- #43 Downloadable theme packages (Winamp sharing)
- #41 Demo app on chatwire.app
- #38 Photo CDN
- #36 Pinnable settings
- #20 Automation engine + #28 trigger grammar
- #27 MQTT output + #23 data exposure warning
- #65 Offline mode
- #15 Per-theme custom CSS scoping
- #14 Theme plugin registration
- #24 Discord server
- #21, #22 Documentation
- #25 Uninstaller testing
- #1 Mac DMG, #2 Custom marketplaces

**Infrastructure**:
- Set up plinux-local test env (chat.db snapshot, separate port)
- Public repo sync: chatwire-dev → chatwire (Phases 13-28 not synced)

## §5 Architecture notes

### Deploy pipeline (updated 2026-05-12)
- `dist/` is committed to git — no more separate scp step
- Deploy: `pip install --no-cache-dir --force-reinstall --no-deps 'chatwire @ git+ssh://git@github.com-chatwire/allenbina/chatwire-dev.git@main'`
- Restart: `/bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.bridge`
- Health: `/usr/bin/curl -sf localhost:8723/healthz`

### Frontend build
- After any frontend code change: `cd web/frontend && npm run build`
- Commit the updated `dist/` with the source changes
- `.gitattributes` treats JS/CSS in dist/ as binary (no line-level diffs)

### Virtualizer removed
- MessageList now uses simple flex layout, not @tanstack/react-virtual
- Scroll-to-bottom via `bottomRef.scrollIntoView()` instead of `virtualizer.scrollToIndex()`
- No absolute positioning, no estimated heights — layout just works

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 28 — QA & Polish. 3 open bugs, multiple features queued.
  800 pytest, 171 Vitest — all green.

PRIORITY: Fix the 3 open bugs in order:

Chunk 1: Self-chat duplicate messages (#4)
  - Add GROUP BY m.ROWID to HISTORY_SQL_TEMPLATE (or dedup in Python)
  - Test: open Allen Bina self-chat, verify no duplicate bubbles
  - Verify other conversations still work correctly

Chunk 2: Scroll-to-bottom with images (#6)
  - Images load async after scrollIntoView fires
  - Add onLoad callback on images that re-scrolls if atBottomRef is true
  - Or: ResizeObserver on the message container
  - Test: open a conversation with images, verify it lands at bottom

Chunk 3: SMS text-pattern reactions (#5)
  - Detect regex: ^(Liked|Loved|Laughed at|Emphasized|Questioned|Disliked|👍|❤️|😂|‼️|❓|👎)\s+(to\s+)?"(.+)"$
  - Match quoted text to a recent message in the conversation
  - Render as tapback badge on the matched message
  - Also: move tapback badges to overlay parent bubble corner (iMessage-style)
  - Fallback: if no match, render as plain text

Chunk 4: Apprise notification plugin (#44) — replaces chatwire-ntfy
  - Create chatwire-plugins/chatwire-apprise/ (same structure as chatwire-ntfy)
  - pyproject.toml with apprise as dependency, TIER = "notify"
  - SETTINGS_SCHEMA: textarea for Apprise URLs (one per line)
  - on_notify(event) → format title/body → apprise.notify()
  - Remove chatwire-plugins/chatwire-ntfy/ (Apprise covers ntfy natively
    via ntfy:// URL scheme)
  - Auto-migrate: if old ntfy config exists, convert to ntfy:// Apprise URL
  - Test: verify notify event dispatches through Apprise

After bugs + Apprise, pick from §4 features. Prefer #79 (theme color editor UI).

Run: python3 -m pytest tests/ --tb=short -q
Run: npm --prefix web/frontend test -- --run
After frontend changes: cd web/frontend && npm run build
Commit dist/ with source changes.
All tests must pass before committing.

DEPLOY: pip install --no-cache-dir --force-reinstall --no-deps from git.
  ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir --force-reinstall --no-deps 'chatwire @ git+ssh://git@github.com-chatwire/allenbina/chatwire-dev.git@main'"
  ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.bridge"
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"

After EACH chunk — commit, push, deploy, and notify:
  curl -s -d "Phase 28 Chunk N complete — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

NOTE: Run pytest as: python3 -m pytest tests/ --tb=short -q
```
