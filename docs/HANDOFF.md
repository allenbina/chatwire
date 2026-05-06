# Handoff after chatwire v0.2.2 ship + mbair cutover

> Transient priming. Last session shipped v0.2.2 and cut mbair over from
> the legacy launchd agents to the chatwire-branded ones. Delete this
> file once the state-dir rebrand in §3 ships.

## 1. State as of 2026-05-06

- **PyPI**: chatwire 0.2.0, 0.2.1, 0.2.2 published. 0.2.2 is latest.
- **mbair**: running chatwire 0.2.2 via pipx + framework Python 3.14.1.
  Launchd labels `dev.chatwire.bridge / .web / .keepawake`. Web on :8723.
  Cutover happened 2026-05-05 ~22:16 PDT; bridge & web have been clean
  since (resumed from `last_seen_rowid=40806`, no errors in stderr).
- **Brew tap**: `allenbina/tap/chatwire` at v0.2.2 (`Formula/chatwire.rb`).
- **GitHub**: `allenbina/chatwire` (post-rename; old `chat-bridge` URLs
  still redirect).

Verify mbair quickly:

```bash
ssh mbair 'launchctl list | grep dev.chatwire && /Users/allen/.local/bin/chatwire --version'
# expect: 3 agents present, version 0.2.2
# note: bridge/web may show last-exit -15 — that's the cutover SIGTERM,
# not a current crash. Confirm liveness via `ps -o pid,etime -p <pid>`.
```

## 2. The big surprise from the 2026-05-06 session

The chatwire rebrand (commit `eb693f5`) was **packaging-only**. State
paths were never moved. The running bridge still reads/writes to
`~/.imessage-tg/`:

| File                         | Source                  |
| ---------------------------- | ----------------------- |
| `~/.imessage-tg/state.json`  | `bridge.py:69` STATE_DIR |
| `~/.imessage-tg/whitelist.json` | `whitelist.py:27`    |
| `~/.imessage-tg/echo_log.jsonl` | `echo_log.py:17`     |
| `~/.imessage-tg/push_subs.json` | `web/main.py:69`     |
| `~/.imessage-tg/thumb_cache/`   | `web/main.py:235`    |
| `~/.imessage-tg/mirror.jsonl`   | `web/main.py:60` (env-overridable) |

What `migrate` did: copied a one-time snapshot of these into `~/.chatwire/`
at cutover. The snapshots are now stale; the live data is still in
`~/.imessage-tg/`.

**Implication:** the legacy state dir on mbair is *not* legacy. It's the
live state dir. Do not delete it.

## 3. Next work: state-dir rebrand (ship as 0.3.0)

Move the runtime state from `~/.imessage-tg/` to `~/.chatwire/` so the
rebrand is end-to-end and the legacy dir can finally go away. Scope:

1. Replace each hardcoded path in §2 with a `STATE_DIR` constant rooted
   at `~/.chatwire/` (or `XDG_DATA_HOME`-aware).
2. Extend the existing migration runner with a one-time copy/move from
   `~/.imessage-tg/` → `~/.chatwire/` for any files still present.
   Preserve `mirror.jsonl` semantics: if `DEBUG_MIRROR_FILE` is set in
   the user's config, leave it alone; otherwise repoint default to the
   new dir.
3. Ship as 0.3.0 (state-format-affecting). On mbair: stop agents,
   `pip install --upgrade --no-cache-dir`, run `chatwire migrate`,
   restart agents, watch for one full bridge poll cycle, then:
   - `rm -rf ~/.imessage-tg/`
   - `rm ~/Library/LaunchAgents/uk.allenbina.imessage-tg{,-web}.plist.disabled`
     (the only reason these were still around was as a rollback path
     into the legacy state dir; once that's gone, so is their value)

## 4. Other small notes

- **Logger rename** (`imessage-tg-web` → `chatwire.web`) shipped on
  `main` in `5bb5a2c`. mbair won't show the new label until the next
  release/upgrade. Cosmetic.
- **`DEBUG_MIRROR_FILE` config** is currently correct as-is — it points
  at `~/.imessage-tg/mirror.jsonl`, which is where the live bridge
  writes and the web service tails. Don't repoint it until §3 ships.

## 5. Pointers

- Repo: <https://github.com/allenbina/chatwire>
- Tap:  <https://github.com/allenbina/homebrew-tap>
- Memory: a `reference_pipx_upgrade_cache.md` note explains why
  `pipx upgrade chatwire` won't reliably pick up a just-shipped release;
  use `<venv>/bin/python -m pip install --upgrade --no-cache-dir chatwire`
  instead.
- Auto mode: on by default this session. Production-touching ops still
  need confirmation (anything that boots agents out, modifies the live
  state dir, or pushes to `main` / tags a release).

## 6. Verbatim opening prompt for next session

```
Continuing chatwire post-v0.2.2. Read docs/HANDOFF.md first — §2 has
the important correction about the state dir not being moved during
the rebrand. The next work is the §3 state-dir rebrand (ship as 0.3.0).
```
