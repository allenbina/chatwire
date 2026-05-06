# Handoff after chatwire v0.3.0 ship + cleanup

> Transient priming. v0.3.0/0.3.1 deployed to mbair on 2026-05-06;
> legacy state moved to a dated backup folder. Delete this file once
> the backup-folder prune (§3) is done and the redesign in §0 has
> shipped.

## 0. Active work — Shoelace + theme redesign

In progress on branch `feat/shoelace-frontend`. Plan and phase status
live in **`docs/THEME_REDESIGN_PLAN.md`** — open that file first if
continuing this work. Each phase ends with a commit + a HANDOFF
update; you can `/clear` between phases without losing context.

The plan owns its own state. This HANDOFF only points at it.

## 1. State as of 2026-05-06 ~10:00 PDT

- **PyPI**: chatwire 0.3.0 published, propagated to the simple index.
- **Brew tap**: `allenbina/tap/chatwire` at v0.3.0 (commit `2047109`).
- **mbair**: upgraded to 0.3.0; all three launchd agents
  (`dev.chatwire.{bridge,web,keepawake}`) up at status 0. Bridge
  resumed cleanly from `last_seen_rowid=40811`, no replay. Web tailing
  `~/.chatwire/mirror.jsonl`. config.json now `version: 3`,
  `debug.mirror_file` repointed to `~/.chatwire/mirror.jsonl`.
- **Legacy state dir**: `~/.imessage-tg/` is gone (moved). The new
  `~/.chatwire/` is the only state dir.
- **Disabled legacy plists**: gone (moved). Only the
  `dev.chatwire.{bridge,web,keepawake}.plist` files remain in
  `~/Library/LaunchAgents/`.

The state-dir migration was non-trivial on mbair because the
`~/.chatwire/` dir held stale snapshots from the v0.2.0 cutover that
would have blocked `migrate_state_dir()`'s "skip if dst exists"
guard. Resolved by renaming those three files to `*.cutover-snapshot`
and re-running migration. New users without that history get a clean
copy on first 0.3.0 boot.

## 2. Backup location (rollback path)

Everything that would have been deleted lives at:

```
~/backups/2026-05-06-chatwire-pre-0.3.0/
├── .imessage-tg/                                # entire legacy state dir
├── state.json.cutover-snapshot                   # stale ~/.chatwire/ snapshot
├── mirror.jsonl.cutover-snapshot
├── whitelist.json.cutover-snapshot
├── uk.allenbina.imessage-tg.plist.disabled       # legacy launchd agents
└── uk.allenbina.imessage-tg-web.plist.disabled
```

Rollback recipe if 0.3.0 misbehaves:

```bash
ssh mbair
launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/dev.chatwire.bridge.plist
launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/dev.chatwire.web.plist
launchctl bootout gui/$(id -u) ~/Library/LaunchAgents/dev.chatwire.keepawake.plist
mv ~/backups/2026-05-06-chatwire-pre-0.3.0/.imessage-tg ~/.imessage-tg
mv ~/backups/2026-05-06-chatwire-pre-0.3.0/uk.allenbina.imessage-tg.plist.disabled \
   ~/Library/LaunchAgents/uk.allenbina.imessage-tg.plist
mv ~/backups/2026-05-06-chatwire-pre-0.3.0/uk.allenbina.imessage-tg-web.plist.disabled \
   ~/Library/LaunchAgents/uk.allenbina.imessage-tg-web.plist
~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir 'chatwire==0.2.2'
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/uk.allenbina.imessage-tg.plist
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/uk.allenbina.imessage-tg-web.plist
```

(0.2.2 plists, not 0.3.0, because the legacy bridge expects the legacy
`~/.imessage-tg/` paths. The `dev.chatwire.*` plists remain unloaded
during a rollback.)

## 3. Pending: prune the backup folder (~1 month from now)

Target: 2026-06-06 or later, once 0.3.0 has clearly survived. By that
point the backup is digital landfill — Time Machine has it if it ever
mattered.

```bash
ssh mbair 'rm -rf ~/backups/2026-05-06-chatwire-pre-0.3.0/'
```

If `~/backups/` is empty after that, also `rmdir ~/backups`.

## 4. Resolved (in 0.3.1): update-check banner always visible

Root cause was a CSS specificity bug: `.update-banner { display: flex }`
overrode the user-agent stylesheet's `[hidden] { display: none }`, so
the banner element was visible on every render regardless of whether
JS had set `hidden = false`. The static template content
("Update available:" + a dead "release notes" link + an empty version
span) rendered on every page. The JS was working correctly — it just
wasn't load-bearing for the banner's visibility.

Fixed by adding `.update-banner[hidden] { display: none; }` so the
class+attribute selector wins specificity over the bare class rule.

The latent housekeeping item flagged here originally — that the publish
workflow only created a tag, not a GitHub Release — was resolved on
2026-05-06 in commit `a24231e`. `publish.yml` now runs
`gh release create --generate-notes --verify-tag` after a successful
PyPI upload. v0.3.0 and v0.3.1 were backfilled as Releases so
`/releases/latest` returns v0.3.1.

## 4a. Known issue: deployed `/setup` 500s

Both `https://messages.allenbina.uk/setup` and
`http://192.168.50.89:8723/setup` return 500 on chatwire 0.3.1.
Locally on a fresh dev server (Windows, editable install) the same
route returns 200, so this is environment- or config-state-specific
on mbair, not a code bug in the wizard itself. Wizard code hasn't
been touched since the chatwire rebrand (`eb693f5`).

To debug: tail mbair's `${LOG_DIR}/web-stderr.log` — the launchd
agent redirects stderr there per `templates/launchd/web.plist.template`.
Likely causes worth checking first: a config-schema field the wizard
expects but the post-0.3.0 v3 config doesn't carry; an exception
inside `probe_fda` / `probe_automation` that escapes a try/except.

Not blocking — `/setup` is wizard-only, the main UI works. Pick it
up after the redesign or as a quick separate fix, whichever fits.

## 5. Pointers

- Repo: <https://github.com/allenbina/chatwire>
- Tap:  <https://github.com/allenbina/homebrew-tap>
- Memory: `reference_pipx_upgrade_cache.md` (pipx-cache gotcha on mbair
  upgrades); `user_release_experience.md` (release blast-radius framing).

## 6. Verbatim opening prompt for next session

```
Continuing chatwire. Read docs/HANDOFF.md first.

If continuing the frontend redesign: open docs/THEME_REDESIGN_PLAN.md,
find the next ☐ phase, follow its task list. Branch is
feat/shoelace-frontend.

Otherwise: §3 has a backup-folder prune scheduled for ~2026-06-06.
If today is on/after that date, run the prune. Otherwise nothing
else is queued.
```
