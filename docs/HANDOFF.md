# Handoff — chatwire 0.7.0 / chatwire-telegram pre-publish

> brew tap bumped to 0.7.0. chatwire-telegram publish workflow is ready.
> ONE manual step remains: configure PyPI pending publisher, then tag v0.1.0.

## 1. State as of 2026-05-07

- **PyPI chatwire**: 0.7.0 published and live.
- **mbair**: running 0.7.0 (healthz confirmed). Telegram plugin still installed
  as editable from `~/git/chatwire-telegram` (PyPI publish not yet triggered).
- **brew tap**: bumped to **0.7.0** (commit f52ffe9 in allenbina/homebrew-tap).
- **chatwire-telegram**: v0.1.0 on GitHub. NOT yet on PyPI.
  - `.github/workflows/publish.yml` added (commit 9de1618 on master).
  - `pypi` GitHub environment created.
  - **BLOCKED on**: PyPI pending publisher — requires one web-UI step (see §3).
- **Tests**: 135 tests, all green (`python3 -m pytest` from repo root).

**Auth / security summary (carried forward):**
- Cookie: HttpOnly, SameSite=Lax. `Secure` flag controlled by `web.secure_cookie`.
- Passwords: PBKDF2-SHA256, 200k rounds.
- Sessions: custom HMAC-SHA256 cookie; 30-day TTL, 15-day sliding refresh.
- Rate limiting: 10 failed attempts / 15-min window per IP.
- CSRF: signed `{ts}.{nonce}.{hmac}` tokens, 1-hour TTL, per-process secret.

**Theme system summary (carried forward):**
- `web/static/themes/` has 21 selectable CSS files.
- Picker order: "system" first, "default" second, rest alphabetical.

## 2. What shipped

**This session**

- `chatwire-telegram`: added `.github/workflows/publish.yml` (OIDC trusted
  publisher, push-on-tag, same pattern as chatwire core). Created `pypi`
  GitHub environment.
- **brew tap**: bumped `allenbina/homebrew-tap` Formula/chatwire.rb from
  0.6.2 → 0.7.0 (SHA `1425b88b…`).

**0.7.0 — Telegram extraction + deployment (previous session)**

- Extracted Telegram integration into standalone plugin: `chatwire-telegram`
  (github.com/allenbina/chatwire-telegram).
- chatwire core no longer depends on `python-telegram-bot`.
- 77 Telegram helper tests moved to the plugin repo.
- mbair upgraded to 0.7.0 with Telegram plugin (editable install).

## 3. Active follow-ups (ordered by urgency)

### ⚠️ ACTION REQUIRED: PyPI pending publisher for chatwire-telegram

The publish workflow is wired up but cannot fire until a pending publisher is
registered on PyPI. This is a one-time web-UI step:

1. Go to **https://pypi.org/manage/account/publishing/**
2. Click **"Add a new pending publisher"** and fill in:
   - PyPI Project name: `chatwire-telegram`
   - GitHub owner:       `allenbina`
   - Repository name:   `chatwire-telegram`
   - Workflow name:     `publish.yml`
   - Environment name:  `pypi`
3. Submit, then from the `chatwire-telegram` repo:
   ```
   git tag v0.1.0 && git push origin v0.1.0
   ```
4. Watch the Actions run at github.com/allenbina/chatwire-telegram/actions.
5. Once PyPI publish succeeds (~2–3 min), replace the editable install on mbair:
   ```
   ssh mbair '~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir chatwire-telegram'
   ssh mbair '/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge'
   ssh mbair '/usr/bin/curl -sf localhost:8723/healthz'
   ```

### Low priority
- **`TelegramIntegration` class tests** in chatwire-telegram — mocking the
  `telegram.ext.Application` lifecycle. Helpers are fully covered; class
  tests are low priority until there's a regression risk.
- **Prune backup**: `~/backups/2026-05-06-chatwire-pre-0.3.0/` on mbair.
  Target removal: 2026-06-06 or later.

## 4. Pointers

- Core repo:   <https://github.com/allenbina/chatwire>
- Plugin repo: <https://github.com/allenbina/chatwire-telegram>
- Tap:         <https://github.com/allenbina/homebrew-tap>
- Plugin arch: `docs/plugin-arch.md`
- Web port on mbair: **8723** (not 8080)

## 5. Ship cycle reference

See preamble in `scripts/chatwire-loop.sh` for full mbair deployment
commands with correct binary paths.

## 6. Verbatim opening prompt for next session

```
Continuing chatwire. Read docs/HANDOFF.md first.

brew tap is now on 0.7.0. chatwire-telegram publish workflow is ready but
the PyPI pending publisher step in §3 requires manual web-UI action — check
if Allen has done it before proceeding.

Priority order:
1. Check if the PyPI pending publisher for chatwire-telegram has been configured
   (pypi.org/manage/account/publishing/). If yes: tag v0.1.0 in the
   chatwire-telegram repo, push, confirm the GH Actions publish run succeeds,
   then on mbair replace the editable install with the PyPI package and restart
   the bridge. If not yet configured: send ntfy reminding Allen (topic
   p9SKpYzY70LlyK1N).
2. Any low-priority items from §3 if time permits.
```
