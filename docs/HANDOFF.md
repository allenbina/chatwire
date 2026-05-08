# Handoff — Wave 4: Media, Integrations & UX (6 chunks)

> Custom CSS, smart notifications, export, Home Assistant, media
> improvements, XMPP relay. Ship as v1.4.0.

## 1. State

- **PyPI**: chatwire 1.3.0 (wave 4 in progress — not bumped yet).
- **In-progress**: wave 4 chunks 1+2+3+4+5 shipped in main; 1 chunk remains.
- **mbair**: running 1.3.0, healthz green.
- **Tests**: 703 green.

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

## 3. Task list

1. [x] Custom CSS textarea — textarea in Appearance, `<style>` injection
2. [x] Smart notifications — per-contact picker, hiatus mode, reminder timers
3. [x] Export plugin — contact page Export button, JSON/TXT/CSV messages,
   ZIP for photos
4. [x] Home Assistant plugin — keyword → HA service call, long-lived access
   token auth, separate repo `chatwire-ha`
5. [x] Media improvements — gallery grid (2=side-by-side, 3=1+2, 4=2x2,
   5+=2x2 with "+N" overlay), lightbox with thumbnail strip + Escape key,
   time-window grouping (~3s same sender = bundle)
6. [ ] XMPP relay — slixmpp, same plugin structure as telegram, 1:1 relay
   + group chat (MUC) + media (HTTP upload XEP-0363)

## 4. Follow-ups (wave 5)

- Thumbnail size setting in Appearance (360/720/1080/Full dropdown →
  `web.thumbnail_max_size`, applied in sips resize + CSS max-width)
- Mac toolbar icon (rumps)
- Onboarding docs (Allen will do fresh install + screencaps)
- Plugin READMEs

## 5. Chunks

### Chunk 1–4: Done

See git log for details.

---

### Chunk 5: Media improvements — gallery grid + lightbox (DONE)

**Shipped**: commit 9b37bb5

- `_bundle_galleries()` in `web/main.py`: merges consecutive all-image
  messages (no text, all `kind=image`, all `ready=True`) from same sender
  within 3 000 000 000 ns (3 s). Called at end of `history_for()` and
  `history_for_group()`. Merged entry has `gallery=True` and combined
  `attachments` list from all grouped messages.
- `web/templates/_messages.html`: ready images split into `ready_imgs` /
  `other_atts`. `ready_imgs` rendered as `.gallery-grid.gallery-{1|2|3|4|5p}`;
  4th cell gets `.gallery-overflow` with "+N" when n > 4. Non-image/pending
  attachments still use the old `.attachments` div.
- `web/static/style.css`: `.gallery-grid` + layout variants + `.gallery-overflow`
  + `#media-thumb-strip` CSS.
- `web/templates/_conversation.html`: `#media-thumb-strip` div inside
  `#media-dialog`; JS updated with `buildThumbStrip()`, active highlight,
  scroll-into-view, and Escape key handler.
- 39 new tests in `tests/test_media_gallery.py` (703 green total).

---

### Chunk 6: Thumbnail size setting + XMPP relay

**Goal**: Appearance thumbnail size dropdown + XMPP relay plugin.

**Part A — Thumbnail size setting**:
- Add dropdown to Appearance settings: Small (360px) / Medium (720px) /
  Large (1080px) / Full (no resize).
- Persist to `web.thumbnail_max_size` in config.json.
- Apply in thumbnail generation (sips resize) and in CSS max-width on
  `.gallery-grid` and single image elements.

**Part B — XMPP relay**:
- Separate repo: `chatwire-xmpp/`
- Uses `slixmpp` (async XMPP library).
- Config: JID, password, server URL (if different from JID domain),
  contact mappings (same pattern as chatwire-telegram).
- `start()`: connect to XMPP server, maintain presence.
- `on_inbound()`: forward iMessage to mapped XMPP JID.
- XMPP inbound handler: forward to iMessage via `ctx.send_text()`.
- Group chat: MUC (multi-user chat) rooms mapped to iMessage group GUIDs.
- Media: HTTP upload (XEP-0363) if server supports it, otherwise send
  download link.

**Files**:
- `web/templates/_appearance_card.html` (thumbnail size dropdown)
- `web/main.py` (thumbnail size config route + pass to template context)
- `web/static/style.css` (max-width CSS var driven by config)
- `chatwire-xmpp/chatwire_xmpp/__init__.py` (XMPPIntegration class)
- `chatwire-xmpp/pyproject.toml` (entry point, deps: slixmpp)

**Verify**: Thumbnail size changes apply. XMPP: configure with a test
server, send/receive messages. Tests pass.

---

## 6. Next prompt

```
Read docs/HANDOFF.md. You are in wave 4. Chunks 1 (Custom CSS), 2
(Smart notifications), 3 (Export plugin), 4 (Home Assistant plugin),
and 5 (Media gallery grid + lightbox) are done. Pick up chunk 6:
Thumbnail size setting + XMPP relay.

Part A — Thumbnail size setting:
- Add dropdown to Appearance settings section (Small/Medium/Large/Full).
- Save to web.thumbnail_max_size in config.json via htmx POST.
- Apply as CSS max-width on .gallery-grid and single <img> elements.
- (Sips resize on mbair is out of scope — CSS-only is fine for now.)

Part B — XMPP relay plugin:
- Create chatwire-xmpp/ repo structure (same layout as chatwire-ha/).
- Uses slixmpp (async XMPP library, pure-Python).
- XMPPIntegration class: start() connects, on_inbound() relays to XMPP,
  XMPP message handler relays back via ctx.send_text().
- Config: jid, password, server_url, contact_mappings list.
- 1:1 relay only for MVP; no MUC yet.
- Whitelisted contacts only (inherits bridge whitelist).

Write tests:
- Thumbnail: POST saves value, template renders correct CSS.
- XMPP: unit test XMPPIntegration with mock slixmpp client.

Run pytest. Commit. Update HANDOFF.md: mark chunk 6 done, bump version
to 1.4.0 in _version.py, commit + tag v1.4.0, push tag. Wait ~2 min for
PyPI CDN. Then ssh mbair to upgrade + restart services + health check.
Update brew tap formula to 1.4.0. Write §6 for wave 5.
```

## 7. Verbatim opening prompt for next session

```
Read docs/HANDOFF.md. You are in wave 4. Chunks 1 (Custom CSS), 2
(Smart notifications), 3 (Export plugin), 4 (Home Assistant plugin),
and 5 (Media gallery grid + lightbox) are done. Pick up chunk 6:
Thumbnail size setting + XMPP relay.

Part A — Thumbnail size setting:
- Add dropdown to Appearance settings section (Small/Medium/Large/Full).
- Save to web.thumbnail_max_size in config.json via htmx POST.
- Apply as CSS max-width on .gallery-grid and single <img> elements.
- (Sips resize on mbair is out of scope — CSS-only is fine for now.)

Part B — XMPP relay plugin:
- Create chatwire-xmpp/ repo structure (same layout as chatwire-ha/).
- Uses slixmpp (async XMPP library, pure-Python).
- XMPPIntegration class: start() connects, on_inbound() relays to XMPP,
  XMPP message handler relays back via ctx.send_text().
- Config: jid, password, server_url, contact_mappings list.
- 1:1 relay only for MVP; no MUC yet.
- Whitelisted contacts only (inherits bridge whitelist).

Write tests:
- Thumbnail: POST saves value, template renders correct CSS.
- XMPP: unit test XMPPIntegration with mock slixmpp client.

Run pytest. Commit. Update HANDOFF.md: mark chunk 6 done, bump version
to 1.4.0 in _version.py, commit + tag v1.4.0, push tag. Wait ~2 min for
PyPI CDN. Then ssh mbair to upgrade + restart services + health check.
Update brew tap formula to 1.4.0. Write §6 for wave 5.
```
