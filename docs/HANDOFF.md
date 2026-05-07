# Handoff after chatwire v0.6.2 ship (Rosé Pine Moon + Dawn)

> Transient priming. v0.6.2 deployed to mbair on 2026-05-07.

## 1. State as of 2026-05-07 (post-0.6.2)

- **PyPI**: chatwire 0.6.2 published via OIDC trusted publisher. GH
  Actions completed; release at https://pypi.org/project/chatwire/0.6.2/
- **GitHub Release**: `v0.6.2` auto-created with generated notes by
  the publish workflow.
- **mbair**: upgraded to 0.6.2 via the standard pipx-venv recipe:
  `~/.local/pipx/venvs/chatwire/bin/python -m pip install
  --no-cache-dir --index-url https://pypi.org/simple/
  'chatwire==0.6.2'`. Web agent kickstarted twice;
  `/healthz` on port 8723 reports `release: 0.6.2`.
  Note: the first kickstart after the pip install didn't pick up the
  new binary — the old process was still in memory. A second
  `launchctl kickstart -k` is always needed after a pip upgrade to
  ensure the new code is running.
- **Brew tap**: formula bumped to v0.6.2 and pushed
  (`allenbina/homebrew-tap` `main`).
- **Auth still off on mbair**, web.theme still `default` — themes are
  opt-in via the Appearance settings card.

## 2. What 0.6.2 ships

**Rosé Pine Moon** and **Rosé Pine Dawn**: two variants of the Rosé Pine
theme family. Moon is a softer dark variant; Dawn is a warm light theme.
Committed to main in session `b590c7c`, tagged and shipped in this session.
Total theme catalog: 19 themes (1 default + 18 ports).

## 3. Active follow-ups (carried forward)

- **Telegram → external plugin.** Still pending. Goal: extract
  `integrations/telegram/` into its own pip-installable package
  (`chatwire-telegram`?) and discover plugins via the
  `chatwire.integrations` entry-point group instead of hardcoded
  imports. Entry-point seam already in place — see
  `integrations/base.py` + the `0002_integration_split` migration.
  Bigger architectural item; needs a decision on monorepo-with-
  packages/ vs separate-repo before starting. Likely v0.7.0 or v1.0.

- **Theme catalog — complete.** All planned themes are shipped as of
  0.6.2. No further theme pickups in the backlog.

- **`prefers-color-scheme` system theme.** Noted but not scoped —
  themes today are deliberate explicit choices. See THEMES.md.

- **Auth hardening (remaining from 0.5.1).** Unchanged:
  - **CSRF on `/login` POST and `/api/auth/password`.** SameSite=Lax
    on the session cookie blocks the standard cross-site-form vector
    on modern browsers. Defense-in-depth but not a real gap.
  - **`Secure` cookie flag.** Still off so LAN-over-http installs
    keep working.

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

v0.6.2 is shipped (Rosé Pine Moon + Dawn). Theme catalog is complete
at 19 themes. No pending ship cycle.

Check §3 for follow-ups. The most actionable item is the Telegram
→ external plugin extraction (chatwire-telegram). If tackling that,
start by sketching the package layout and entry-point wiring in a
scratch doc before touching any code — it's a larger architectural
change.

If no big items feel right, look for small polish: test coverage,
docs, or any rough edges in the 19 theme CSS files.
```
