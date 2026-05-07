# Handoff after chatwire v0.5.0 ship (optional web-UI password)

> Transient priming. v0.5.0 deployed to mbair on 2026-05-06.

## 1. State as of 2026-05-06 (post-0.5.0)

- **PyPI**: chatwire 0.5.0 published via OIDC trusted publisher
  (run `25469938534`). CDN lag hit again — first install attempt
  failed with "no matching distribution"; an ~8s retry loop got it
  on the second try. The
  `--no-cache-dir --index-url https://pypi.org/simple/` install
  pattern still doesn't bypass that lag (see
  `reference_pipx_upgrade_cache.md`); just retry.
- **GitHub Release**: `v0.5.0` auto-created with generated notes by
  the publish workflow.
- **mbair**: upgraded to 0.5.0 via the usual recipe:
  `~/.local/pipx/venvs/chatwire/bin/python -m pip install
  --no-cache-dir --index-url https://pypi.org/simple/
  'chatwire==0.5.0'`. All three launchd agents
  (`dev.chatwire.{bridge,web,keepawake}`) restarted via
  `launchctl kickstart -k`. `/healthz` reports `release: 0.5.0`;
  unauth'd `/login` 302s to `/` (auth defaulted off, as expected);
  htmx GET `/conversations` returns 200. Auth left **off** on
  mbair after the smoke-test (no `web.auth` block in config) —
  turning it on is a per-deployment choice, not the default.
- **Brew tap**: formula bumped to v0.5.0 and pushed
  (`allenbina/homebrew-tap` `main` at commit `f351f48`). sha256
  `e5e121f3efbe050547433e742a2fc7f1b016deaa2e8781409eab392f36a30b13`.

## 2. What 0.5.0 ships

**Optional cookie-session password for the web UI.** The historical
posture — "auth is whoever can reach the box; gate at the network
layer" — still applies by default. For deployments that drift past the
network boundary (Tailscale-then-public, CF Access on a flaky
hostname, sharing the URL with a friend) there's now a built-in
password.

Implementation notes worth remembering:

- New module `web/auth.py`. Pure stdlib: PBKDF2-HMAC-SHA256 (200k
  rounds, 16-byte salt) for the password, HMAC-SHA256 of
  `issued_at_ns` for the session cookie, signed with a 32-byte
  `session_secret` per install. No external dep added.
- Config shape is `web.auth: {password_hash, session_secret}` — both
  fields required for auth to be considered enabled. Absence means
  off. No schema-version bump; v3 cfg gains the block additively when
  the user opts in.
- Cookie format `{ts}.{sig}`; rotating `session_secret` invalidates
  every existing session at once. Done automatically on every
  password change in settings (it's the natural "log out everywhere"
  hook). Done on first-set in the wizard too, but the wizard mints a
  fresh cookie on the response so the in-flight setup session
  doesn't get redirected to /login mid-flow.
- Middleware is a single `@app.middleware("http")` in `web/main.py`,
  reading from `app.state.auth_block` (refreshed on startup and on
  every password set/clear). Public-paths whitelist:
  `{/login, /logout, /healthz, /version, /favicon.*}` plus `/static/*`
  prefix. Everything else is gated.
- htmx fragment requests (identified by `HX-Request: true`) get
  `401 + HX-Redirect: /login` instead of a 302, because htmx-following
  a redirect would swap the login form into a `#main` div. Plain HTML
  requests get a 302 to `/login?next=<path>`.
- Lockout escape hatch: stop the web agent, edit
  `~/.chatwire/config.json` (already `chmod 600`), delete the
  `web.auth` block, restart. Documented in the wizard step, the
  settings card, and the README.
- Settings UI gets a "Web UI password" card under whitelist. Same
  endpoint (`/api/auth/password`) for set/change/clear; change
  requires `current_password`, clear requires it too iff auth is
  already on (so a stolen-cookie attacker can read messages but
  can't lock you out).
- Wizard gains a new step: `permissions → identity → telegram →
  whitelist → security → done`. Step numbers in the existing
  templates didn't shift because security slots in *before* done.
  When auth is already on, the security step renders a "protected,
  change in Settings" panel instead of re-prompting.
- `/setup` itself is gated when auth is on — runs through the same
  middleware. The wizard's HTML step links are htmx fragments, so
  re-running setup after enabling auth bounces through /login first.

## 3. Active follow-ups (carried forward)

- **Telegram → external plugin.** Still pending. Goal: extract
  `integrations/telegram/` into its own pip-installable package
  (`chatwire-telegram`?) and discover plugins via the
  `chatwire.integrations` entry-point group instead of hardcoded
  imports. Entry-point seam partially in place — see
  `integrations/base.py` + the `0002_integration_split` migration.
  Likely v0.6.0 or v1.0.
- **Themes pipeline (Phase 2/3 of redesign).** Still skipped. The
  `--app-*` plumbing is in place; adding a theme is a drop-in (new
  file in `web/static/themes/`, register in `THEMES.md`,
  schema-migrated `web.theme` config). Not blocking anything; pick
  up if there's appetite.
- **Auth hardening (deferred).** Things that would matter if this
  ever ships behind a real adversary, none of which v0.5.0 does:
  rate-limit on /login (currently no throttle on guesses);
  CSRF token on /login POST and /api/auth/password (currently
  cookie-auth only — same-site=lax cookie helps but isn't ironclad);
  `Secure` cookie flag (currently off so LAN-over-http still works);
  per-request session refresh (currently a fixed 30-day cookie).
  None of these are pressing for the home-Mac use case but listing
  them so they're not surprises later.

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

v0.5.0 is fully shipped — optional cookie-session password for the
web UI. Pick from §3 (Telegram → external plugin, themes pipeline,
auth hardening) or §4 (backup prune scheduled for ~2026-06-06).
```
