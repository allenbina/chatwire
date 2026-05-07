# Handoff after plugin-arch.md design doc (post-0.6.2)

> Transient priming. v0.6.2 on mbair. No version bump this session.

## 1. State as of 2026-05-07 (post-plugin-arch-doc)

- **PyPI / mbair / brew tap**: unchanged at 0.6.2. No version bump this session.
- **Tests**: 212 tests total, all green on mbair. `python3 -m pytest` from repo root.
  - `tests/test_auth.py` (21): CSRF token structure, validity, expiry, tampering.
  - `tests/test_prefix.py` (23): relay prefix format/parse roundtrip.
  - `tests/test_themes.py` (35): theme label resolution, discovery, selection.
  - `tests/test_config.py` (56): `_flatten_v2_to_env`, `_read_legacy_env`,
    `save_config`/`load_config` — includes 3 `secure_cookie` tests.
  - `tests/test_telegram_helpers.py` (77): pure helper functions extracted
    from the Telegram integration.
- Infrastructure: `conftest.py` at project root; `[tool.pytest.ini_options]` in
  `pyproject.toml` (`testpaths = ["tests"]`, `addopts = "-v"`).

**Auth / security summary:**
- Cookie: HttpOnly, SameSite=Lax. `Secure` flag controlled by `web.secure_cookie`
  config key (off by default for LAN-over-http; set to `true` behind TLS proxy).
- Passwords: PBKDF2-SHA256, 200k rounds.
- Sessions: custom HMAC-SHA256 cookie `{timestamp}.{sig}`; 30-day TTL, 15-day
  sliding refresh.
- Rate limiting: 10 failed attempts / 15-min window per IP.
- CSRF: signed `{ts}.{nonce}.{hmac}` tokens, 1-hour TTL, per-process secret.
  Tokens embedded in `_login.html` and both forms in `_password_card.html`;
  verified on `POST /login` and `POST /api/auth/password`.

**Theme system summary (carried forward):**
- `web/static/themes/` has 21 selectable CSS files (no underscore prefix).
- `_bridge.css` maps `--app-*` tokens onto Shoelace's `--sl-*` tokens.
- Shoelace base sheet: `index.html` and `wizard/index.html` pick `light.css` or
  `dark.css` based on `prefers-color-scheme` at load time, with a `matchMedia`
  listener for runtime OS switches.
- Picker order: "system" first, "default" second, rest alphabetical.

## 2. What this session ships

**`docs/plugin-arch.md`** — plugin architecture design doc — `1f5305d`

Full extraction plan for moving `integrations/telegram/` into a separate
`chatwire-telegram` pip-installable package. Key findings:

- Entry-point group `chatwire.integrations` already exists in `pyproject.toml`
  with the right wiring — no bridge changes needed.
- `prefix` and `whitelist` imports from Telegram work from an external package
  because they ship in the chatwire wheel; no API changes needed in core.
- `BridgeContext` Protocol needs 6 new method declarations for attributes
  the Telegram class accesses informally today (`contacts`, `reload_contacts`,
  `relay_scope`, `list_groups`, `services_for`, `outcomes_for`).
- Recommended path: **Option A** (separate `chatwire-telegram` repo), not a
  monorepo packages/ subdir.
- Removing `python-telegram-bot` from core deps is the main semver-breaking
  change → version bump to `0.7.0`.
- 7 concrete ordered steps + decision checklist in the doc.

## 3. Active follow-ups (ordered by readiness)

### Immediate / small
- **`BridgeContext` Protocol cleanup** — add `contacts`, `reload_contacts`,
  `relay_scope`, `list_groups`, `services_for`, `outcomes_for` to the
  Protocol in `integrations/base.py`. Verify `_BridgeCtx` in `bridge.py`
  already satisfies all of them (it should). Small, self-contained, no
  behaviour change. Step 1 of the extraction plan.

### Medium / one-session
- **Telegram → external plugin (step 2–7)** — see `docs/plugin-arch.md`.
  Needs the BridgeContext cleanup first. Creates `chatwire-telegram` repo,
  moves code, removes `python-telegram-bot` from core, bumps to `0.7.0`.

### Low priority / skip unless regression risk
- **`TelegramIntegration` class tests** — mocking the `telegram.ext.Application`
  lifecycle. All 8 `_helpers.py` helpers are covered; skip the class itself
  until there's a clear regression risk.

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
- Plugin design: `docs/plugin-arch.md` (extraction plan, BridgeContext
  extensions, step checklist)
- Memory: `reference_pipx_upgrade_cache.md` (PyPI CDN lag);
  `user_release_experience.md` (release blast-radius);
  `feedback_visual_qa_loop.md` (self-screenshot loop);
  `feedback_brew_tap_push.md` (brew tap push allow rule);
  `feedback_chatwire_release_push.md` (chatwire push allow rules).

## 6. Verbatim opening prompt for next session

```
Continuing chatwire. Read docs/HANDOFF.md first.

v0.6.2 is on mbair (unchanged). Test suite has 212 tests, all green.

This session wrote docs/plugin-arch.md — the full design for extracting
integrations/telegram/ into a separate chatwire-telegram pip package.
See §2 and the doc itself for details.

Good next options (ordered by size):

1. **BridgeContext Protocol cleanup** — add the 6 informal attributes
   (contacts, reload_contacts, relay_scope, list_groups, services_for,
   outcomes_for) as explicit Protocol members in integrations/base.py.
   Verify _BridgeCtx in bridge.py satisfies all of them. Small change,
   no behaviour delta, prerequisite for the extraction. See §3.

2. **Telegram extraction (larger)** — follow the 7 steps in
   docs/plugin-arch.md. Needs the BridgeContext cleanup first.
   This is a 0.7.0 version bump.

3. **Small polish / rough edges** — look through §3 for anything else
   small and self-contained.

If no big items feel right, do the BridgeContext Protocol cleanup (option 1)
— it's tiny and unblocks everything else.
```
