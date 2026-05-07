# Handoff after CSRF tokens on /login and /api/auth/password (post-0.6.2)

> Transient priming. v0.6.2 on mbair. No version bump this session.

## 1. State as of 2026-05-07 (post-csrf-tokens)

- **PyPI / mbair / brew tap**: unchanged at 0.6.2. No version bump this session.
- **Tests**: 209 tests total, all green. `python3 -m pytest` from repo root.
  - `tests/test_auth.py` (21): new — CSRF token structure, validity, expiry,
    tampering, and edge cases.
  - `tests/test_prefix.py` (23): relay prefix format/parse roundtrip.
  - `tests/test_themes.py` (35): theme label resolution, discovery, selection.
  - `tests/test_config.py` (53): `_flatten_v2_to_env`, `_read_legacy_env`,
    `save_config`/`load_config`.
  - `tests/test_telegram_helpers.py` (77): pure helper functions extracted
    from the Telegram integration.
- Infrastructure: `conftest.py` at project root; `[tool.pytest.ini_options]` in
  `pyproject.toml` (`testpaths = ["tests"]`, `addopts = "-v"`).

**Auth / security summary:**
- Cookie: HttpOnly, SameSite=Lax, no Secure (LAN-over-http installs need it off).
- Passwords: PBKDF2-SHA256, 200k rounds.
- Sessions: custom HMAC-SHA256 cookie `{timestamp}.{sig}`; 30-day TTL, 15-day
  sliding refresh.
- Rate limiting: 10 failed attempts / 15-min window per IP.
- CSRF (this session): signed `{ts}.{nonce}.{hmac}` tokens, 1-hour TTL, using a
  per-process secret (`app.state.csrf_secret`) generated at startup. Tokens
  embedded in `_login.html` and both forms in `_password_card.html`; verified on
  `POST /login` (redirects with "Form expired" error) and
  `POST /api/auth/password` (raises 403).

**Theme system summary (carried forward):**
- `web/static/themes/` has 21 selectable CSS files (no underscore prefix).
- `_bridge.css` maps `--app-*` tokens onto Shoelace's `--sl-*` tokens.
- Shoelace base sheet: `index.html` and `wizard/index.html` pick `light.css` or
  `dark.css` based on `prefers-color-scheme` at load time, with a `matchMedia`
  listener for runtime OS switches.
- Picker order: "system" first, "default" second, rest alphabetical.

## 2. What this session ships

**CSRF tokens on /login and /api/auth/password** — `29cdfd4`

Added signed, time-limited CSRF tokens (format `{ts}.{nonce}.{hmac-sha256}`,
1-hour TTL) as defense-in-depth on the two auth-mutating forms. SameSite=Lax
already blocks the primary cross-site-form vector; this is the second layer.

Key points:
- `app.state.csrf_secret` is a fresh `new_session_secret()` string at startup;
  rotates on restart (intentional — home server can tolerate in-flight form
  invalidation).
- `new_csrf_token` / `verify_csrf_token` live in `web/auth.py`.
- `_render_password_card(request, csrf_token=None)` auto-generates a token when
  called without one (e.g. on initial settings page render; htmx swap after a
  successful POST also gets a fresh token).
- 21 new tests in `tests/test_auth.py`.

## 3. Active follow-ups (carried forward)

- **Auth hardening (remaining).**
  - **`Secure` cookie flag.** Off so LAN-over-http installs work. Still true.
    Could be opt-in config flag (`web.secure_cookie: true`) for users behind
    a TLS-terminating proxy — low priority.

- **Telegram → external plugin.** Still pending. Goal: extract
  `integrations/telegram/` into its own pip-installable package
  (`chatwire-telegram`?) via the `chatwire.integrations` entry-point group.
  Bigger architectural item; needs a monorepo-with-packages/ vs separate-repo
  decision before starting. Likely v0.7.0 or v1.0.

- **`TelegramIntegration` class tests.** All 8 `_helpers.py` helpers are now
  covered. The next natural target is the class itself — requires mocking the
  `telegram.ext.Application` lifecycle. Skip unless there's a clear regression
  risk.

- **Telegram → external plugin sketch** — write `docs/plugin-arch.md`
  outlining the package layout and entry-point wiring. No code changes
  — just the design so the next session has a starting point.

## 4. Pending: prune the backup folder (~1 month from now)

The 0.3.0 cutover backup at `~/backups/2026-05-06-chatwire-pre-0.3.0/`
on mbair is still in place. Target removal: 2026-06-06 or later.

```bash
ssh mbair 'rm -rf ~/backups/2026-05-06-chatwire-pre-0.3.0/'
```

If `~/backups/` is empty after that, also `rmdir ~/backups`.

## 5. Pointers

- Repo: <https://github.com/allenbina/chatwire>
- Tap:  <https://github.com/allenbina/homebrew-tap>
- Memory: `reference_pipx_upgrade_cache.md` (PyPI CDN lag);
  `user_release_experience.md` (release blast-radius);
  `feedback_visual_qa_loop.md` (self-screenshot loop);
  `feedback_brew_tap_push.md` (brew tap push allow rule);
  `feedback_chatwire_release_push.md` (chatwire push allow rules).

## 6. Verbatim opening prompt for next session

```
Continuing chatwire. Read docs/HANDOFF.md first.

v0.6.2 is on mbair (unchanged). Test suite has 209 tests, all green.

This session shipped CSRF tokens on /login and /api/auth/password:
signed {ts}.{nonce}.{hmac} tokens (1-hour TTL, per-process secret) are
now embedded in _login.html and both _password_card.html forms, and
verified on both POST handlers. See §1 and §2 for details.

Good next options:

1. **Telegram → external plugin sketch** — write docs/plugin-arch.md
   outlining the package layout and entry-point wiring. No code changes
   — just the design doc so a future session has a starting point.

2. **TelegramIntegration class tests** — mock the Application lifecycle
   and cover the class constructor / handler registration. Low priority
   unless there's a regression risk.

3. **Secure cookie opt-in flag** — add `web.secure_cookie: true` config
   option for users behind a TLS proxy. Small, self-contained. See §3.

If no big items feel right, look for small polish or rough edges in §3.
```
