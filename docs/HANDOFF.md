# Handoff — Phase 28: QA & Polish (complete)

> Phase 27 shipped (10 chunks). Interactive QA session 2026-05-12 fixed
> multiple visual bugs. Headless session 2026-05-12 fixed all 3 open bugs.
> 800 pytest + 171 Vitest — all passing.

## §1 Current state

- **mbair**: v1.14.0 deployed via pip-from-git (commit 263d16d).
  All 3 Phase 28 bugs fixed + tapback overlay shipped.
- **Tests**: 800 pytest / 171 Vitest — all green.
- **PyPI**: v1.14.0 (no version bump this session — bug fixes only,
  no public API changes).
- **Deploy pipeline**: `dist/` committed to git. Deploy via pip --force-reinstall
  --no-deps from git+ssh works end-to-end.
- **Open bugs**: 0 — all §3 bugs resolved.

## §2 What shipped in Phase 28 headless session (2026-05-12)

### Chunk 1 — Bug #4: Self-chat duplicate messages
- Added `GROUP BY m.ROWID` to `HISTORY_SQL_TEMPLATE` in `web/main.py`.
- Root cause: `chat_message_join` can have multiple rows per message (one
  per chat the message appears in). The GROUP BY deduplicates before LIMIT.
- Affects only conversations where a message exists in multiple chats;
  most visible in the Allen Bina → Allen Bina self-chat.

### Chunk 2 — Bug #6: Scroll-to-bottom unreliable with images
- Added `contentRef` on the inner flex-column div in `MessageList.tsx`.
- Added a `ResizeObserver` effect: whenever the content div grows (images
  loading), re-scrolls to `bottomRef` if `atBottomRef.current` is true.
- No user-visible change for text-only convos; fixes landing at bottom
  in image-heavy conversations.

### Chunk 3 — Bug #5: SMS text-pattern reactions + tapback overlay
- **Backend** (`web/main.py`):
  - Added `_SMS_REACTION_RE` regex and `_apply_sms_reactions(out)` helper.
  - Detects messages like `Liked "original text"` or `👍 to "hi"`.
  - Searches backward ≤50 messages for one whose text contains the quoted
    string; merges the reaction as a synthetic tapback on that message and
    suppresses the raw SMS reaction from the feed.
  - Fallback: if no match, message renders as plain text (no suppression).
  - Applied to both `history_for_handle` and `history_for_group`.
- **Frontend** (`web/frontend/src/components/MessageBubble.tsx`):
  - `TapbackBar` redesigned from inline pill row to iMessage-style corner
    overlay: `absolute -bottom-3 right-1` (or `left-1` for incoming).
  - Main content wrapped in `relative` div; `mb-3` added when tapbacks
    are present to prevent the timestamp row from being occluded.

## §3 Open bugs

None. All Phase 28 bugs resolved.

## §4 Follow-ups (Phase 29 candidates)

**Features from Phase 27/28 follow-ups**:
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
- After any frontend code change: `npm --prefix /home/mediafront/git/chatwire-dev/web/frontend run build`
- Commit the updated `dist/` with the source changes
- `.gitattributes` treats JS/CSS in dist/ as binary (no line-level diffs)

### Tapback overlay
- `TapbackBar` in `MessageBubble.tsx` is now `absolute -bottom-3`.
- Bubble's main content wrapper gets `relative mb-3` when tapbacks exist.
- isMine → `right-1`; incoming → `left-1`.

### SMS reaction detection
- `_apply_sms_reactions(out)` in `web/main.py`, called before `_bundle_galleries`.
- Regex: `^(Liked|Loved|Laughed at|Emphasized|Questioned|Disliked|👍|❤️|😂|‼️|❓|👎)\s+(?:to\s+)?"(.+)"$`
- Backward search window: 50 messages.
- Both `history_for_handle` and `history_for_group` call it.

## §6 Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 28 complete — all 3 bugs fixed and deployed. 0 open bugs.
  800 pytest, 171 Vitest — all green. v1.14.0 on mbair.

PRIORITY: Work through these chunks in order:

Chunk 1: SMS reaction edge cases (#5 refinement)
  - Expand _SMS_REACTION_RE to also match media reactions:
    "Loved an image", "Laughed at an image", "😢 to a photo", etc.
  - For media reactions, search backward for nearest message with matching
    attachment kind (image/video) instead of text matching.
  - Add 😢 to the emoji list.
  - Test with real data: see issue #5 comment for production examples.

Chunk 2: Whitelist grouped by contact (#8)
  - Backend: group handles by contact name (via _name() helper or address
    book lookup). Return: {name, handles[], whitelisted}
  - Frontend: render as contact cards with name + avatar, expandable handle
    list, add-all/remove-all toggle per contact.
  - Group chats (SMS;+;chat... and iMessage;+;chat...) shown separately.

Chunk 3: Apprise notification plugin (#44)
  - Create chatwire-plugins/chatwire-apprise/ (TIER="notify")
  - SETTINGS_SCHEMA: textarea for Apprise URLs (one per line)
  - on_notify(event) → apprise.notify() to all configured URLs
  - Remove chatwire-plugins/chatwire-ntfy/ (Apprise covers ntfy natively)
  - Auto-migrate old ntfy config → ntfy:// Apprise URL

Chunk 4: Video attachment 1KB stub bug (#7)
  - Investigate: check actual file at attachment path on mbair (size, type)
  - May be iCloud stub not yet downloaded, or transfer_state indicates
    incomplete. Check for alternate path or trigger download.

After chunks, pick from §4 features. Recommended: #79 (theme color editor UI plugin).

Theme color editor UI (#79):
  - A plugin panel (slot: settings.tab or a standalone /theme-editor route)
    that lets the user live-edit the 20 CSS custom properties from the
    current theme (--primary, --background, --bubble-shadow, etc.).
  - On change: PATCH /api/theme/override with {variable: value} pairs;
    backend writes to a per-theme override file in ~/.chatwire/theme-overrides/.
  - On page reload the overrides are merged into the <style> block.
  - Export button: download the override dict as a .json snippet.
  - Reset button: clear overrides and reload.

Alternatively, pick a smaller feature from §4 if #79 is too large for one session.

Run: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
Run: npm --prefix /home/mediafront/git/chatwire-dev/web/frontend test -- --run
After frontend changes: npm --prefix /home/mediafront/git/chatwire-dev/web/frontend run build
Commit dist/ with source changes.
All tests must pass before committing.

DEPLOY:
  ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir --force-reinstall --no-deps 'chatwire @ git+ssh://git@github.com-chatwire/allenbina/chatwire-dev.git@main'"
  ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.bridge"
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"

Notify when done:
  curl -s -d "Phase 29 done — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

NOTE: Run pytest as: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
```
