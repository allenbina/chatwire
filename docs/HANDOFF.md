# Handoff — chatwire 0.7.0 deployed

> v0.7.0 shipped and running on mbair. Telegram plugin installed (editable).
> Next: publish chatwire-telegram to PyPI, bump brew tap.

## 1. State as of 2026-05-07

- **PyPI**: chatwire 0.7.0 published and live.
- **mbair**: running 0.7.0 (healthz confirmed). Telegram plugin installed
  as editable from `~/git/chatwire-telegram`.
- **brew tap**: still pinned to 0.6.2 (not yet bumped).
- **chatwire-telegram**: v0.1.0 on GitHub. NOT yet on PyPI — no GH Actions
  workflow, no OIDC trusted publisher configured.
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

**0.7.0 — Telegram extraction + deployment**

- Extracted Telegram integration into standalone plugin: `chatwire-telegram`
  (github.com/allenbina/chatwire-telegram).
- chatwire core no longer depends on `python-telegram-bot`.
- 77 Telegram helper tests moved to the plugin repo.
- mbair upgraded to 0.7.0 with Telegram plugin (editable install).
- `chatwire-loop.sh` updated: widened tool allowlist (ssh, curl, pytest, scp,
  rsync), added mbair deployment section with full binary paths to preamble.

## 3. Active follow-ups (ordered by urgency)

### Publish chatwire-telegram to PyPI

The plugin repo needs a GH Actions publish workflow (push-on-tag, like
chatwire core). Steps:
1. Add `.github/workflows/publish.yml` to `chatwire-telegram` repo.
2. Configure OIDC trusted publisher on PyPI for `chatwire-telegram`.
3. Tag `v0.1.0`, push tag, confirm PyPI publish.
4. On mbair, replace the editable install with the PyPI version:
   ```
   ssh mbair '~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir chatwire-telegram'
   ```

### Bump brew tap to 0.7.0

Update formula in `github.com/allenbina/homebrew-tap` — version + SHA.
Can be done from plinux: clone, edit, commit, push.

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
commands with correct paths.

## 6. Verbatim opening prompt for next session

```
Continuing chatwire. Read docs/HANDOFF.md first.

v0.7.0 is deployed on mbair and running. Telegram plugin is installed
as an editable install from ~/git/chatwire-telegram.

Priority order:
1. Set up GH Actions publish workflow for chatwire-telegram (OIDC trusted
   publisher, push-on-tag trigger — same pattern as chatwire core). Tag
   v0.1.0 and confirm PyPI publish succeeds. Then on mbair, replace the
   editable install with the PyPI package.
2. Bump brew tap formula to 0.7.0 (version + SHA in homebrew-tap repo).
3. Any low-priority items from §3 if time permits.
```
