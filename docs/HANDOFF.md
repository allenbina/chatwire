# Handoff after chatwire v0.4.0 ship (Shoelace + theme vocabulary)

> Transient priming. v0.4.0 deployed to mbair on 2026-05-06.

## 1. State as of 2026-05-06

- **PyPI**: chatwire 0.4.0 published via OIDC trusted publisher (run
  `25466808168`).
- **GitHub Release**: `v0.4.0` auto-created with generated notes (per
  the `a24231e` workflow change shipped with 0.3.x).
- **mbair**: upgraded to 0.4.0 via
  `~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir
  'chatwire==0.4.0'` (the `--upgrade chatwire` form initially hit a
  stale PyPI-index view per `reference_pipx_upgrade_cache.md`; pinning
  the exact version forced the resolver). All three launchd agents
  (`dev.chatwire.{bridge,web,keepawake}`) restarted via `launchctl
  kickstart -k`, all in `state = running`. `/healthz` reports
  `release: 0.4.0`. Production UI smoke-tested at
  http://localhost:8723/ — Shoelace components, modernized
  conversation rows, info-circle on the conversation header all
  render.
- **Brew tap**: formula bumped to v0.4.0 and pushed (commit `c8b7ee2`
  on `allenbina/homebrew-tap` main). The user added a narrowly-scoped
  Bash allow rule (`Bash(cd C:/Users/allen/git/homebrew-tap && git
  push *)`) to `~/.claude/settings.json` so future releases can push
  directly without a manual handoff — see
  `feedback_brew_tap_push.md`. `brew upgrade allenbina/tap/chatwire`
  picks up v0.4.0 (sha256
  `1b4a2781130b2461b281cde10067bae563479dba400266f7406cc28e6b4a5ef7`).

## 2. What 0.4.0 ships (one-paragraph summary)

The web UI now uses Shoelace 2.x web components for the composer
input/send button, settings/whitelist buttons, the toast (now
`<sl-alert>`), the update-banner dismiss (`<sl-icon-button>`), wizard
buttons + inputs, delivery indicators (`<sl-badge>` with variant per
status), the pending-attachment row (now `<sl-spinner>`), and the
inline media viewer (an `<sl-dialog>` overlay with keyboard nav
instead of opening photos in a new tab). A new contact view
(`/contact`) shows the contact's avatar + handles + capability
badges plus a per-contact thumbnail gallery of every image/video
exchanged across their handles (or scoped by chat GUID for groups);
entry is an info-circle button on the conversation header. The
sidebar dropped its redundant "CONVERSATIONS" header — settings
moved to a Discord-style gear pinned to a new `.sidebar-foot` at
the bottom of the conversation list. Conversation rows were
modernized (44px avatars, iMessage-style relative timestamps via a
new `_short_ts()`, hover-only divider). The conversation header is
now centered on desktop; mobile retains the back-button + left
text. All `style.css` colors moved to a `--app-*` vocabulary
defined in `web/static/themes/default.css`, bridged onto Shoelace's
`--sl-*` tokens via `_bridge.css`. iOS blue swapped for Tailwind
blue-500; SMS-bubble green to Tailwind green-500; Apple system font
keyword dropped in favor of generic `system-ui`.

## 3. Deferred from the redesign (themes pipeline)

Phases 2 and 3 of the redesign plan — porting the OPEN_SOURCE_PLAN.md
editor themes (Dracula, Nord, Tokyo Night, etc.) and a theme-switcher
UI in the wizard + settings panel — were intentionally skipped. The
`--app-*` plumbing is in place (Phase 1), so adding a theme is a
self-contained drop-in: create a new file in `web/static/themes/`,
set the `--app-*` values, register in `THEMES.md`, add a row to a
new schema-migrated `web.theme` config field. Pick this up if there's
appetite; not blocking anything.

## 4. Active follow-ups (carried forward from the plan doc)

- **Conversation history paging.** `web/main.py` caps each thread at
  `HISTORY_LIMIT = 100` most-recent messages — no scroll-back UI to
  load older. Adequate for now; want a "load older" affordance for
  long threads.
- **Optional password protection.** The web UI currently has no auth
  — anyone on the LAN (and via `messages.allenbina.uk` if exposed)
  can read and send messages. Add an opt-in `web.password` config
  setting with a login flow (single shared password, not
  multi-user). Decisions: HTTP basic auth (simple, browser-native
  prompt) vs. a cookie-session login page (nicer UX). Settings UI:
  a row in the settings panel + a wizard step. Probably its own
  minor release (0.5.0).
- **Telegram → external plugin.** The bridge currently bundles
  Telegram. Goal: extract `integrations/telegram/` into its own
  pip-installable package (`chatwire-telegram`?) and make the
  integration loader discover plugins via entry points instead of
  hardcoded imports. Entry-point seam partially in place — see
  `integrations/base.py` + the `0002_integration_split` migration.
  Likely v0.5.0 or v1.0.

## 4a. Carried-over: deployed `/setup` 500 from 0.3.1 — likely fixed in 0.4.0

In 0.3.1 both `https://messages.allenbina.uk/setup` and
`http://192.168.50.89:8723/setup` returned 500, while a fresh dev
tree returned 200. The dev tree at `~/dev/chatwire-shoelace/` (now
running 0.4.0's code via cwd-on-sys.path) renders `/setup` cleanly
in QA, so the most likely outcome is that something on the path
between 0.3.1 and 0.4.0 fixed it. Worth a quick re-test on
production once the brew tap push lands and the deploy
clearly settles. If it still 500s, tail
`${LOG_DIR}/web-stderr.log` per
`templates/launchd/web.plist.template`.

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
- Memory: `reference_pipx_upgrade_cache.md` (pipx-cache gotcha — bit
  this deploy too); `user_release_experience.md` (release blast-radius
  framing); `feedback_visual_qa_loop.md` (self-screenshot loop, set up
  during the 0.4.0 redesign).

## 7. Verbatim opening prompt for next session

```
Continuing chatwire. Read docs/HANDOFF.md first.

v0.4.0 is fully shipped. Pick from §4 (active follow-ups: history
paging, optional password auth, Telegram → external plugin), §4a
(re-test deployed /setup, may already be fixed in 0.4.0), or §5
(backup prune scheduled for ~2026-06-06).
```
