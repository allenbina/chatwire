# Handoff — Phase 29: SMS reactions, whitelist UI, Apprise, video fix (complete)

> Phase 28 shipped all 3 bugs. Phase 29 headless session 2026-05-12 completed
> all 4 planned chunks. 827 pytest + 171 Vitest — all passing.

## §1 Current state

- **mbair**: v1.14.0 deployed (last deployed commit 263d16d — Phase 29 not yet deployed).
  Phase 29 committed at 280d174.
- **Tests**: 827 pytest / 171 Vitest — all green.
- **PyPI**: v1.14.0 (no version bump — feature work, pending deploy).
- **Deploy pipeline**: `dist/` committed to git. Deploy via pip --force-reinstall
  --no-deps from git+ssh works end-to-end.
- **Open bugs**: 0.

## §2 What shipped in Phase 29 (2026-05-12)

### Chunk 1 — SMS reaction edge cases (#5 refinement)
- Extracted `_apply_sms_reactions` to `web/sms_reactions.py` (imported by main.py).
- Added media reaction patterns: "Loved an image", "Laughed at a photo",
  "😢 to a video", etc. Media reactions match by attachment kind rather than text.
- Added 😢 to the emoji set.
- 27 new pytest tests in `tests/test_sms_reactions.py`.

### Chunk 2 — Whitelist grouped by contact (#8)
- **Backend** (`web/whitelist.py`): groups handles by contact name via address
  book lookup. Returns `{name, handles[], whitelisted}` contact card objects.
- **API** (`web/api_ui.py`): `/api/ui/whitelist` returns contact cards.
- **Frontend** (`web/frontend/src/pages/SettingsPage.tsx`): contact cards with
  avatar, name, expandable handle list, add-all/remove-all toggle per contact.
  Group chats shown separately.

### Chunk 3 — Apprise notification plugin (#44)
- `chatwire-plugins/chatwire-apprise/` (TIER="notify").
- `SETTINGS_SCHEMA`: textarea for Apprise URLs (one per line).
- `on_notify(event)` → `apprise.notify()` to all configured URLs.
- `chatwire-plugins/chatwire-apprise/chatwire_apprise/migrate.py` auto-migrates
  old ntfy config → `ntfy://` Apprise URL.
- `plugins.json` updated; ntfy plugin superseded by Apprise.

### Chunk 4 — Video attachment 1KB stub fix (#7)
- `web/main.py`: use `p.stat().st_size` when file exists on disk instead of
  `total_bytes` from chat.db (which can lag iCloud downloads by recording the
  stub size rather than the final file size).

## §3 Open bugs

None.

## §4 Follow-ups (Phase 30 candidates)

**Features from Phase 27/28/29 follow-ups**:
- #79 Theme color editor UI plugin (theme ecosystem now done)
- #39 Full semantic color picker (20 swatches with live editing)
- #73 Audio alerts — editable sounds, sound packs
- #53 Hiatus mode + reminders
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
- Deploy Phase 29 to mbair (commit 280d174)
- Set up plinux-local test env (chat.db snapshot, separate port)
- Public repo sync: chatwire-dev → chatwire (Phases 13-29 not synced)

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

### SMS reaction detection (updated Phase 29)
- Module: `web/sms_reactions.py` — imported by `web/main.py`
- Text reactions: `^(Liked|Loved|...|😢)\s+(?:to\s+)?"(.+)"$` — backward match by text
- Media reactions: `^(Liked|Loved|...|😢)\s+(?:to\s+)?a[n]?\s+(image|photo|video|GIF|sticker|attachment)$`
  — backward match by attachment kind
- Backward search window: 50 messages

### Tapback overlay
- `TapbackBar` in `MessageBubble.tsx` is `absolute -bottom-3`.
- Bubble's main content wrapper gets `relative mb-3` when tapbacks exist.
- isMine → `right-1`; incoming → `left-1`.

### Whitelist contact cards
- `GET /api/ui/whitelist` returns `{contacts: [{name, handles[], whitelisted}], group_chats: [...]}`
- Frontend groups handles by contact with expand/collapse per card

## 6. Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 29 complete — all 4 chunks done and committed (280d174).
  827 pytest, 171 Vitest — all green. Phase 29 NOT YET deployed to mbair.

PRIORITY: Deploy Phase 29, then work through Phase 30 chunks in order:

Deploy first:
  ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir --force-reinstall --no-deps 'chatwire @ git+ssh://git@github.com-chatwire/allenbina/chatwire-dev.git@main'"
  ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.bridge"
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"

Chunk 1: Theme color editor UI plugin (#79)
  - A plugin panel (slot: settings.tab or a standalone /theme-editor route)
    that lets the user live-edit the 20 CSS custom properties from the
    current theme (--primary, --background, --bubble-shadow, etc.).
  - On change: PATCH /api/theme/override with {variable: value} pairs;
    backend writes to a per-theme override file in ~/.chatwire/theme-overrides/.
  - On page reload the overrides are merged into the <style> block.
  - Export button: download the override dict as a .json snippet.
  - Reset button: clear overrides and reload.

Chunk 2: Full semantic color picker (#39)
  - 20 swatches with live editing, matching the CSS custom properties.
  - Can build on top of Chunk 1 infrastructure.

Alternatively, pick a smaller feature from §4 if Chunk 1 is too large.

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
  curl -s -d "Phase 30 done — <summary>" ntfy.sh/p9SKpYzY70LlyK1N

NOTE: Run pytest as: python3 -m pytest /home/mediafront/git/chatwire-dev/tests/ --tb=short -q
```
