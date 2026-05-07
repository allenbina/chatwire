# Handoff after chatwire v0.5.1 ship (auth hardening)

> Transient priming. v0.5.1 deployed to mbair on 2026-05-06.

## 1. State as of 2026-05-06 (post-0.5.1)

- **PyPI**: chatwire 0.5.1 published via OIDC trusted publisher
  (run `25471935711`). CDN lag bit again — first install on mbair
  failed with "no matching distribution"; the ~5s retry loop got it
  on the second try. Same pattern as 0.5.0; the
  `--no-cache-dir --index-url https://pypi.org/simple/` install
  pattern still doesn't bypass that lag (see
  `reference_pipx_upgrade_cache.md`).
- **GitHub Release**: `v0.5.1` auto-created with generated notes by
  the publish workflow.
- **mbair**: upgraded to 0.5.1 via the usual recipe:
  `~/.local/pipx/venvs/chatwire/bin/python -m pip install
  --no-cache-dir --index-url https://pypi.org/simple/
  'chatwire==0.5.1'`. All three launchd agents
  (`dev.chatwire.{bridge,web,keepawake}`) restarted via
  `launchctl kickstart -k`. `/healthz` reports `release: 0.5.1`;
  unauth'd `/login` 302s to `/` (auth still off on mbair, as in 0.5.0).
- **Brew tap**: formula bumped to v0.5.1 and pushed
  (`allenbina/homebrew-tap` `main` at commit `5d4ec90`). sha256
  `68cf4398916a756cc5eb7b6ac470c432af07463df9c1061b7cf6c045ada32f71`.
- **Auth still off on mbair.** The 0.5.1 changes are no-ops when
  `web.auth` is absent, so production behaviour is unchanged. The
  rate-limit and sliding-refresh paths were exercised end-to-end
  locally via the FastAPI TestClient (forged old cookies, secret
  rotation race, 11-attempt lockout, /api/auth/password 429).

## 2. What 0.5.1 ships

**Defense-in-depth on top of 0.5.0's optional password.** Two of the
four items the 0.5.0 handoff listed under "Auth hardening (deferred)"
landed; the other two (CSRF, Secure cookie flag) stayed deferred for
the same reasons noted there.

- **Login rate limit.** `web/auth.py` adds `LoginRateLimiter`: per-key
  sliding-window failure counter, default 10 fails / 15 min. Keyed on
  `request.client.host`. On hit, both `/login` POST and the
  `current_password` verification path inside `/api/auth/password`
  refuse to call PBKDF2 and return a "Too many attempts. Try again in
  N minutes." error (303 for /login, 429 for the API). Successful
  verification clears the bucket. In-memory only; resets on
  web-agent restart so a stuck lockout can't survive the owner's
  recovery hatch (stop agent → edit config → restart).

- **Sliding session refresh.** `cookie_age()` (new) returns the age
  of a valid signed cookie; `verify_cookie()` is now a thin bool
  wrapper. The auth middleware reissues a fresh cookie when the
  current one is past `SESSION_REFRESH_S = SESSION_TTL_S // 2`
  (≈15 days). Active users get a rolling 30-day session; idle users
  still expire at TTL. The middleware deliberately skips the rewrite
  when the `session_secret` rotated mid-request (e.g. user changed
  their password) — the handler has already set a cookie under the
  new secret, and the middleware's pre-call snapshot would shadow it.

Implementation notes worth remembering:

- The rate limiter trades persistence for owner-friendliness. A
  persistent store (dbm, json on disk) would survive restart but
  also let an attacker pre-lock the owner before they wake up. The
  in-memory choice means the owner's existing recovery hatch (stop
  the web agent, edit `~/.chatwire/config.json`, restart) also clears
  any stuck lockout for free.
- The bucket key is `request.client.host`, *not* `X-Forwarded-For`.
  Behind a reverse proxy this collapses every source onto one bucket
  — that's still useful (caps aggregate guess rate from any single
  transit) but means a single attacker can lock the owner out. The
  README's deployment posture (LAN / Tailscale / CF Access) keeps
  that risk narrow; the lockout window is short enough (15 min) to
  be tolerable if it bites. Trusting `X-Forwarded-For` would let an
  attacker forge a fresh bucket per attempt, defeating the throttle.
- Sliding refresh is skipped on fresh cookies (age < refresh
  threshold) so we don't ship a `Set-Cookie` header on every fragment
  swap. This also avoids racing against `/api/auth/password`: the
  handler rotates `session_secret` and sets a new cookie itself; if
  the middleware then reissues with the pre-rotation snapshot it
  would shadow that new cookie. The middleware re-reads
  `app.state.auth_block` and skips the reissue when the secret no
  longer matches.

## 3. Active follow-ups (carried forward)

- **Telegram → external plugin.** Still pending. Goal: extract
  `integrations/telegram/` into its own pip-installable package
  (`chatwire-telegram`?) and discover plugins via the
  `chatwire.integrations` entry-point group instead of hardcoded
  imports. Entry-point seam already in place — see
  `integrations/base.py` + the `0002_integration_split` migration.
  Bigger architectural item; needs a decision on monorepo-with-
  packages/ vs separate-repo before starting. Likely v0.6.0 or v1.0.
- **Themes pipeline (Phase 2/3 of redesign).** Still skipped. The
  `--app-*` plumbing is in place; adding a theme is a drop-in (new
  file in `web/static/themes/`, register in `THEMES.md`,
  schema-migrated `web.theme` config). Not blocking anything; pick
  up if there's appetite.
- **Auth hardening (remaining).** The two items 0.5.1 left on the
  shelf:
  - **CSRF on `/login` POST and `/api/auth/password`.** SameSite=Lax
    on the session cookie blocks the standard cross-site-form vector
    on modern browsers, so this is defense-in-depth rather than a
    real gap. Adding it means a token route (or per-form token
    minting) plus htmx-side wiring on every form that already works.
  - **`Secure` cookie flag.** Still off so LAN-over-http installs
    keep working. Flipping it on requires either gating the LAN
    pattern out of the README or adding a config knob. Not pressing.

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

v0.5.1 is fully shipped — login rate limit + sliding session refresh
on top of 0.5.0's optional password. Pick from §3 (Telegram → external
plugin, themes pipeline, remaining auth hardening) or §4 (backup
prune scheduled for ~2026-06-06).
```
