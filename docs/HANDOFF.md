# Handoff — Wave 5: Toolbar, Onboarding & Plugin Polish

> Mac toolbar icon, onboarding docs, plugin READMEs, minor UX wins.
> Ship as v1.5.0.

## 1. State

- **PyPI**: chatwire 1.4.0 (wave 4 complete, shipped).
- **In-progress**: wave 5 not started.
- **mbair**: running 1.3.0 → upgrade to 1.4.0 pending (see §3).
- **Tests**: 746 green.

## 2. Architecture decisions (locked in)

- All prior decisions carry forward.
- **Anti-spam**: normalized hash broadcast detection + escalating timeouts
  in `chat_send.py`. Whitelist immutable from plugins.
- **Transform pipeline**: `transform_inbound()` / `transform_outbound()`
  in place. Content filter plugin uses it.
- **REST API**: FastAPI sub-app at `/api/v1/`, API key auth.
- **MCP**: stdio + SSE transports, same API key for SSE.
- **Gallery grouping**: `_bundle_galleries()` in `web/main.py` — merges
  consecutive all-image messages from same sender within 3 s into a single
  gallery entry. Called from both `history_for()` and `history_for_group()`.
- **Thumbnail size**: CSS var `--gallery-max-width` injected via `<style>`
  in `index.html` head. Stored as `web.thumbnail_max_size` (360/720/1080/full).
- **XMPP relay**: `chatwire-plugins/chatwire-xmpp/`, slixmpp, 1:1 relay
  with bidirectional contact_mappings. slixmpp runs on a daemon thread.

## 3. Immediate follow-up (do first in wave 5)

**Finish mbair deploy** (was skipped because this is headless — GUI tools
required for visual QA):
1. `ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir --index-url https://pypi.org/simple/ chatwire==1.4.0"`
2. `ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge && /bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake"`
3. `ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"` — expect `{"ok":true,...}`
4. Update brew tap: `chatwire 1.4.0` in allenbina/homebrew-tap formula.
5. Visual QA: verify thumbnail dropdown and gallery in the browser.

## 4. Task list

1. [ ] mbair 1.4.0 deploy + health check (see §3 — blocked on GUI/visual QA,
       do from mbair GUI session)
2. [ ] Mac toolbar icon — `rumps` tray app, show/hide web window, quit
3. [ ] Onboarding docs — Allen does fresh install + screencaps, writes SETUP.md
4. [ ] Plugin READMEs — chatwire-ha, chatwire-xmpp (brief, install + config)
5. [ ] Outgoing photo thumbnail investigation — may show full-size on mbair;
       reproduce after 1.4.0 deploy (tracked in memory: project_outgoing_thumb_bug.md)
6. [ ] Link preview phase 1 — pluginPayloadAttachment cards (tracked in
       memory: project_link_previews.md, phase 1)

## 5. What shipped in wave 4

| Chunk | Feature | Commit |
|-------|---------|--------|
| 1 | Custom CSS textarea | (git log) |
| 2 | Smart notifications — per-contact, hiatus, reminders | (git log) |
| 3 | Export plugin — JSON/TXT/CSV + ZIP for photos | (git log) |
| 4 | Home Assistant plugin — keyword → HA service call | 3411028 |
| 5 | Media gallery grid + lightbox thumbnail strip | 9b37bb5 |
| 6 | Thumbnail size setting (CSS var) + XMPP relay plugin | 65a762d |

## 6. Next prompt

```
Read docs/HANDOFF.md. You are starting wave 5.

First, finish the mbair 1.4.0 deploy (§3 of HANDOFF.md):
  ssh mbair to upgrade chatwire to 1.4.0, restart services, health check.
  Update brew tap formula to 1.4.0.

Then pick ONE task from §4. Recommended starting point:
  - Plugin READMEs: write a concise README for chatwire-ha and chatwire-xmpp
    (install section, config JSON example, how it works). Commit to each
    plugin directory.

Run pytest after any code changes. Commit. Update HANDOFF.md.
If version bump is needed, bump to 1.5.0 and follow the full ship cycle.
```
