# Handoff after chatwire v0.4.2 ship (load-older paging)

> Transient priming. v0.4.2 deployed to mbair on 2026-05-06.

## 1. State as of 2026-05-06 (post-0.4.2)

- **PyPI**: chatwire 0.4.2 published via OIDC trusted publisher (run
  `25469232238`). PyPI took ~30s to propagate past the CDN — the
  `--no-cache-dir --index-url https://pypi.org/simple/` install
  pattern still doesn't bypass that lag (see
  `reference_pipx_upgrade_cache.md`); just retry.
- **GitHub Release**: `v0.4.2` auto-created with generated notes by
  the publish workflow.
- **mbair**: upgraded to 0.4.2 via
  `~/.local/pipx/venvs/chatwire/bin/python -m pip install
  --no-cache-dir --index-url https://pypi.org/simple/
  'chatwire==0.4.2'`. All three launchd agents
  (`dev.chatwire.{bridge,web,keepawake}`) restarted via
  `launchctl kickstart -k`. `/healthz` reports `release: 0.4.2`,
  `/history` returns a paged fragment.
- **Brew tap**: formula bumped to v0.4.2 and pushed
  (`allenbina/homebrew-tap` `main` at commit `dfdb280`). sha256
  `00deb15eed1c1049955614958be832391f787e9cc7278146d1459129282140d4`.

## 2. What 0.4.2 ships

**Load-older paging for conversation history.** Threads were capped
at the most-recent 100 messages with no way to scroll back further.
0.4.2 adds an htmx-powered "load older" trigger at the top of the
messages list that auto-fires once when scrolled into view and
prepends the next page.

Implementation notes worth remembering:

- New endpoint `GET /history?handle=…&before_date=N&before_rowid=M`
  (and `chat=` variant for groups). Same authz as `/conversation`.
  Cursor is `(date, rowid)` — `m.date` alone is not a safe cursor
  because two messages can share an Apple-time millisecond, so the
  query orders by `date DESC, ROWID DESC` and uses a tuple compare
  on the cursor.
- Fetch `HISTORY_LIMIT + 1` rows so `has_more` is computed without a
  second query. This avoids the empty-trigger flicker at the
  exactly-100 boundary.
- `hx-trigger="intersect once"` (not `revealed`). With `revealed`,
  the trigger fired multiple times per visibility transition; with
  `intersect once` each trigger element fires exactly once.
- Cascading auto-loads (the entire thread loading on one scroll-up)
  prevented by a `htmx:beforeSwap` / `htmx:afterSwap` pair that
  captures `scrollHeight - scrollTop` before the swap and restores
  it after. The freshly inserted trigger ends up above the
  viewport, so the user has to scroll up *again* to fire the next
  page. Verified end-to-end via Playwright on mbair: 4 scroll-ups,
  4 distinct cursors, 500 total bubbles (100 + 4×100).
- Bubble loop extracted from `_conversation.html` into
  `_messages.html` so `_history_page.html` can `{% include %}` the
  same rendering. No more per-bubble divergence between the initial
  render and paged responses.

Bubble entries now also include `date` (Apple-time int) so the
template can build the cursor URL for the embedded trigger. Existing
non-paging callers don't read it — additive only.

## 3. Active follow-ups (carried forward)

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
- Memory: `reference_pipx_upgrade_cache.md` (PyPI-side CDN lag, hit
  three times now); `user_release_experience.md` (release
  blast-radius); `feedback_visual_qa_loop.md` (self-screenshot
  loop); `feedback_brew_tap_push.md` (brew tap push allow rule);
  `feedback_chatwire_release_push.md` (chatwire push allow rules).

## 6. Verbatim opening prompt for next session

```
Continuing chatwire. Read docs/HANDOFF.md first.

v0.4.2 is fully shipped — load-older trigger for conversation
history. Pick from §3 (active follow-ups: optional password auth,
Telegram → external plugin, themes pipeline) or §4 (backup prune
scheduled for ~2026-06-06).
```
