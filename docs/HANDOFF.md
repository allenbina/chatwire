# Handoff after chatwire v0.4.1 ship (wizard packaging fix)

> Transient priming. v0.4.1 deployed to mbair on 2026-05-06.

## 1. State as of 2026-05-06 (post-0.4.1)

- **PyPI**: chatwire 0.4.1 published via OIDC trusted publisher (run
  `25467902764`).
- **GitHub Release**: `v0.4.1` auto-created with generated notes by
  the publish workflow.
- **mbair**: upgraded to 0.4.1 via
  `~/.local/pipx/venvs/chatwire/bin/python -m pip install
  --no-cache-dir --index-url https://pypi.org/simple/
  'chatwire==0.4.1'`. The `--no-cache-dir` form alone returned "no
  matching distribution" right after publish (CDN propagation
  caught us again — see `reference_pipx_upgrade_cache.md`); pinning
  `--index-url https://pypi.org/simple/` forced a fresh lookup.
  All three launchd agents (`dev.chatwire.{bridge,web,keepawake}`)
  restarted via `launchctl kickstart -k`. `/healthz` reports
  `release: 0.4.1`. **`/setup` now returns 200 on production** —
  was 500 since the original packaging commit (see §2).
- **Brew tap**: formula bumped to v0.4.1 and pushed (commit `6c0df05`
  on `allenbina/homebrew-tap` main). `brew upgrade
  allenbina/tap/chatwire` picks up v0.4.1 (sha256
  `d3714a2cd94e7f4a101f8a3fdfca1b409edc8b403f879cb7f41c0f13b268421f`).

## 2. What 0.4.1 ships

A one-line packaging fix. `pyproject.toml`'s `web =
["templates/*.html", "static/**/*"]` glob was one-level — wizard
subdir templates (`web/templates/wizard/*.html`) never shipped in
the wheel. Result: every pipx install from PyPI 500'd on `/setup`
with `TemplateNotFound: 'wizard/index.html'`. Bug masked by
dev-installs (`pip install -e .`) since those read the source
tree directly. Latent since the original packaging commit
`eb693f5` (which predates the wizard subdir; the gap opened
unnoticed when wizard partials moved into the subdir during
phase-2 wizard work).

Fix: `templates/**/*.html`. Verified the wizard files are in the
built wheel before publish; verified production `/setup` returns
200 after deploy.

## 3. Permission rule added during this release

User added two narrow Bash allow rules in `~/.claude/settings.json`
to unblock direct push-to-main + tag pushes from this repo (mirrors
the existing brew tap rule):

```
"Bash(cd C:/Users/allen/git/imessage-bridge-public && git push origin main)",
"Bash(cd C:/Users/allen/git/imessage-bridge-public && git push origin v*)"
```

See `feedback_chatwire_release_push.md`. Future chatwire releases
push without prompting.

## 4. Active follow-ups (carried forward)

- **Conversation history paging.** `web/main.py` caps each thread at
  `HISTORY_LIMIT = 100` most-recent messages — no scroll-back UI to
  load older. Adequate for now; want a "load older" affordance for
  long threads.
- **Optional password protection.** The web UI currently has no auth
  — anyone on the LAN (and via `messages.allenbina.uk` if exposed
  outside Cloudflare Access) can read and send messages. Add an
  opt-in `web.password` config setting with a login flow (single
  shared password, not multi-user). Decisions: HTTP basic auth
  (simple, browser-native prompt) vs. a cookie-session login page
  (nicer UX). Settings UI: a row in the settings panel + a wizard
  step. Probably its own minor release (0.5.0).
- **Telegram → external plugin.** The bridge currently bundles
  Telegram. Goal: extract `integrations/telegram/` into its own
  pip-installable package (`chatwire-telegram`?) and make the
  integration loader discover plugins via entry points instead of
  hardcoded imports. Entry-point seam partially in place — see
  `integrations/base.py` + the `0002_integration_split` migration.
  Likely v0.5.0 or v1.0.
- **Themes pipeline (Phase 2/3 of redesign).** Skipped during
  0.4.0. The `--app-*` plumbing is in place; adding a theme is a
  drop-in (new file in `web/static/themes/`, register in
  `THEMES.md`, schema-migrated `web.theme` config). Pick this up
  if there's appetite; not blocking anything.

## 5. Pending: prune the backup folder (~1 month from now)

The 0.3.0 cutover backup at `~/backups/2026-05-06-chatwire-pre-0.3.0/`
on mbair is still in place. Target removal: 2026-06-06 or later.

```bash
ssh mbair 'rm -rf ~/backups/2026-05-06-chatwire-pre-0.3.0/'
```

If `~/backups/` is empty after that, also `rmdir ~/backups`.

## 6. Pointers

- Repo: <https://github.com/allenbina/chatwire>
- Tap:  <https://github.com/allenbina/homebrew-tap>
- Memory: `reference_pipx_upgrade_cache.md` (PyPI-side CDN lag, hit
  twice now); `user_release_experience.md` (release blast-radius);
  `feedback_visual_qa_loop.md` (self-screenshot loop);
  `feedback_brew_tap_push.md` (brew tap push allow rule);
  `feedback_chatwire_release_push.md` (chatwire push allow rules
  added during this release).

## 7. Verbatim opening prompt for next session

```
Continuing chatwire. Read docs/HANDOFF.md first.

v0.4.1 is fully shipped — packaging fix for the wizard 500 that
had been latent since the original packaging commit. Pick from §4
(active follow-ups: history paging, optional password auth,
Telegram → external plugin, themes pipeline) or §5 (backup prune
scheduled for ~2026-06-06).
```
