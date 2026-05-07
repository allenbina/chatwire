# Handoff after Telegram extraction (0.7.0)

> Transient priming. v0.7.0 tagged and pushed; PyPI publish in flight via GH Actions.
> mbair upgrade + brew tap bump are the FIRST THINGS the next session must do.

## 1. State as of 2026-05-07 (post-0.7.0)

- **PyPI**: v0.7.0 tag pushed; GH Actions wheel build triggered. Allow ~2 min for
  the CDN before `pip install chatwire==0.7.0` resolves.
- **mbair**: still running 0.6.2 (not yet upgraded — headless plinux can't ssh there).
- **brew tap**: still pinned to 0.6.2 (not yet bumped).
- **chatwire-telegram**: v0.1.0 published to GitHub at
  <https://github.com/allenbina/chatwire-telegram>. NOT yet on PyPI — still needs
  a PyPI publish before mbair can `pipx inject chatwire chatwire-telegram`.
- **Tests**: 135 tests total, all green (`python3 -m pytest` from repo root).
  - `tests/test_auth.py` (21)
  - `tests/test_prefix.py` (23)
  - `tests/test_themes.py` (35)
  - `tests/test_config.py` (56)
  - `tests/test_telegram_helpers.py` → **moved** to chatwire-telegram repo.
    The 77 helper tests now live at
    `github.com/allenbina/chatwire-telegram/tests/test_telegram_helpers.py`.

**Auth / security summary (carried forward):**
- Cookie: HttpOnly, SameSite=Lax. `Secure` flag controlled by `web.secure_cookie`.
- Passwords: PBKDF2-SHA256, 200k rounds.
- Sessions: custom HMAC-SHA256 cookie; 30-day TTL, 15-day sliding refresh.
- Rate limiting: 10 failed attempts / 15-min window per IP.
- CSRF: signed `{ts}.{nonce}.{hmac}` tokens, 1-hour TTL, per-process secret.

**Theme system summary (carried forward):**
- `web/static/themes/` has 21 selectable CSS files.
- Picker order: "system" first, "default" second, rest alphabetical.

## 2. What this session ships

**Telegram extraction — chatwire 0.7.0** — `43af08c`

Steps completed in this session:

1. Created `github.com/allenbina/chatwire-telegram` repo (Option A from
   `docs/plugin-arch.md`).
2. Copied `integrations/telegram/__init__.py` → `chatwire_telegram/__init__.py`.
   Updated `from integrations.telegram._helpers import …` to
   `from chatwire_telegram._helpers import …`. No other logic changes.
3. Copied `integrations/telegram/_helpers.py` → `chatwire_telegram/_helpers.py`.
   Unchanged.
4. Wrote `chatwire-telegram/pyproject.toml`:
   - `dependencies = ["chatwire>=0.7.0", "python-telegram-bot>=21.0,<22"]`
   - entry point: `telegram = "chatwire_telegram:TelegramIntegration"`
5. Moved `tests/test_telegram_helpers.py` to the plugin repo. Simplified the
   importlib dance to a direct `from chatwire_telegram._helpers import …`
   (since python-telegram-bot is a dep in that repo, triggering `__init__.py`
   is fine during test runs).
6. Removed `python-telegram-bot` from chatwire core `pyproject.toml`. Also
   cleaned up the `httpx` comment that referenced the removed dep.
7. Bumped `_version.py` to `0.7.0`. Deleted `integrations/telegram/`.
8. 135 tests green. Tagged `v0.7.0`, pushed `main` + tag.

chatwire-telegram was committed and pushed to GitHub but **not yet published
to PyPI**. mbair upgrade **not yet done** (requires ssh from a Mac session).

## 3. Active follow-ups (ordered by urgency)

### URGENT: mbair upgrade (do this at the start of the next session)

```bash
# 1. Wait for PyPI CDN (tag was just pushed; allow 2–3 min if starting immediately)

# 2. Publish chatwire-telegram to PyPI (from a Mac session with PyPI creds,
#    OR set up GH Actions for chatwire-telegram first):
#    cd /path/to/chatwire-telegram && python -m build && twine upload dist/*
#    OR just do a local editable install on mbair for now (see below).

# 3. Upgrade chatwire core on mbair:
ssh mbair 'pip install --upgrade chatwire==0.7.0'
# or if managed via pipx:
ssh mbair 'pipx upgrade chatwire'

# 4. Install the Telegram plugin on mbair.
#    Option A — once chatwire-telegram is on PyPI:
ssh mbair 'pipx inject chatwire chatwire-telegram'
#    Option B — local editable install from the cloned repo (temporary):
ssh mbair 'cd ~/git/chatwire-telegram && pip install -e . --no-deps'
#    (--no-deps because chatwire is already installed)

# 5. Restart launchd agents:
ssh mbair 'launchctl unload ~/Library/LaunchAgents/com.allenbina.chatwire*.plist \
  && launchctl load ~/Library/LaunchAgents/com.allenbina.chatwire*.plist'

# 6. Confirm bridge came up and Telegram bot responds to /start.
```

### Next: publish chatwire-telegram to PyPI

The plugin repo has a `pyproject.toml` but no GH Actions workflow and no PyPI
credentials configured. Options:
- Add `.github/workflows/publish.yml` (push-on-tag, like chatwire core has).
- Or publish manually from mbair: `python -m build && twine upload dist/*`.

Until it's on PyPI, mbair must use the local editable install workaround above.

### Bump brew tap to 0.7.0

Once PyPI confirms 0.7.0 (check `pip index versions chatwire`), bump the
homebrew-tap formula SHA and version string. See `feedback_brew_tap_push.md`.

### Low priority
- **`TelegramIntegration` class tests** in the chatwire-telegram repo — mocking
  the `telegram.ext.Application` lifecycle. All 8 helpers are covered; class
  tests are low priority until there's a regression risk.
- **Prune backup**: `~/backups/2026-05-06-chatwire-pre-0.3.0/` on mbair.
  Target removal: 2026-06-06 or later.

## 4. Pointers

- Core repo:   <https://github.com/allenbina/chatwire>
- Plugin repo: <https://github.com/allenbina/chatwire-telegram>
- Tap:         <https://github.com/allenbina/homebrew-tap>
- Plugin arch: `docs/plugin-arch.md`
- Memory: `reference_pipx_upgrade_cache.md` (PyPI CDN lag);
  `user_release_experience.md` (release blast-radius);
  `feedback_brew_tap_push.md` (brew tap push allow rule);
  `feedback_chatwire_release_push.md` (chatwire push allow rules).

## 5. Verbatim opening prompt for next session

```
Continuing chatwire. Read docs/HANDOFF.md first.

v0.7.0 is tagged and pushed to GitHub (PyPI publish triggered via GH Actions).
mbair is still on 0.6.2 — upgrade is the first task.

This session extracted Telegram into a standalone plugin package:
- github.com/allenbina/chatwire-telegram (v0.1.0)
- chatwire core no longer depends on python-telegram-bot
- 135 tests green (77 telegram helper tests moved to plugin repo)

chatwire-telegram is NOT yet on PyPI. mbair upgrade steps are in §3.

Priority order:
1. Wait for PyPI CDN, then ssh mbair: upgrade chatwire to 0.7.0, install
   chatwire-telegram (editable or from PyPI if it's up), restart agents,
   confirm /start responds on Telegram.
2. Set up GH Actions publish workflow for chatwire-telegram so future
   releases go to PyPI automatically.
3. Bump brew tap formula to 0.7.0.
```
