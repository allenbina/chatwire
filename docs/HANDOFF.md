# Handoff — Phase 27: The Big One — COMPLETE

> Phase 27 all 10 chunks shipped. 800 pytest + 163 Vitest — all passing.

## §1 Current state

- **chatwire-dev main**: v1.14.0 tagged and pushed. GH Actions workflow triggered.
- **PyPI**: 1.14.0 publish FAILED — see §5 blocker below.
- **mbair**: Still running v1.13.0 (deploy blocked by PyPI issue).
- **Brew tap**: Updated to v1.14.0 tarball from chatwire-dev.
- **Tests**: 800 pytest / 163 Vitest — all green.

## §2 What shipped in Phase 27

### Chunk 1 — Logout icon + read receipts
- SettingsPage.tsx: `LogOut` icon added to sign-out link
- `web/main.py`: `is_read`, `date_read` added to HISTORY_SQL_TEMPLATE and
  HISTORY_GROUP_SQL_TEMPLATE. API returns `read: bool`, `read_at: str`.
- Frontend: shows "Read at H:MM AM/PM" below sent iMessage bubbles.

### Chunk 2 — Tapbacks / reactions
- Backend: aggregate tapbacks via `associated_message_guid` / `associated_message_type`
- API: `tapbacks: [{type, count}]` in message response
- Frontend: small emoji pills anchored to bottom-right of bubble

### Chunk 3 — Inline replies
- Backend: `reply_to_guid` joined to get parent text + sender
- API: `reply_to: {text, sender, rowid}` in message response
- Frontend: quoted block above bubble; click to scroll to original

### Chunk 4 — Location share cards
- Detect `balloon_bundle_id = com.apple.messages.MapBalloonProvider`
- Render 📍 Shared Location card with Google Maps link

### Chunk 5 — Stickers / Memoji
- Verified display works as inline images
- Fixed attachment `kind` field for sticker MIME types

### Chunk 6 — chatwire-ntfy standalone plugin (#78)
- `chatwire-plugins/chatwire-ntfy/` created with pyproject.toml + entry point
- `TIER = "notify"`. ntfy code removed from core.

### Chunk 7 — chatwire-telegram standalone plugin (#81)
- `chatwire-plugins/chatwire-telegram/` created
- Telegram code removed from core `integrations/`

### Chunk 8 — chatwire-webhook standalone plugin (#80)
- `chatwire-plugins/chatwire-webhook/` created
- Webhook code removed from core `integrations/`

### Chunk 9 — Theme ecosystem foundation (#76)
- `web/theme_loader.py`: `sanitize_custom_css()` strips `@import` and external
  `url(http/https)` references; `parse_package()` sets `custom_css_sanitized` flag.
- `web/api_ui.py`: expose `custom_css_sanitized` in list response.
- `SettingsPage.tsx`: warning when active pack has custom CSS.
- `docs/wiki/theme-format.md`: full JSON schema reference.
- `docs/examples/`: 3 example themes (github-dark, compact-mono, bubbly-pink).
- 13 new sanitizer tests (800 total).

### Chunk 10 — Compatibility matrix + v1.14.0 (#86)
- `docs/wiki/compatibility.md`: macOS 12-15 feature matrix, Python versions,
  hardware, chat.db schema notes, known issues.
- `README.md`: linked to compatibility matrix.
- `_version.py`: bumped to 1.14.0.
- `CHANGELOG.md`: documented all Phase 27 changes.
- Tag `v1.14.0` pushed. GH Actions triggered (see §5 for blocker).

## §3 Follow-ups (Phase 28 candidates)

**IMMEDIATE** — fix PyPI publish (see §5 blocker):
- Allen needs to add OIDC trusted publisher on PyPI for chatwire-dev,
  OR add `PYPI_API_TOKEN` secret to repo settings.
- After fixed: `gh workflow run publish.yml --repo allenbina/chatwire-dev --ref v1.14.0`
- Then deploy to mbair: `ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir --index-url https://pypi.org/simple/ chatwire==1.14.0"`
- Then restart: `ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge && /bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake"`
- Then health check: `ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"`

**Next features**:
- #79 Theme color editor UI plugin (needs theme ecosystem — now done)
- #39 Full semantic color picker (20 swatches with live editing)
- #73 Audio alerts — editable sounds, sound packs
- #53 Hiatus mode + reminders
- #44 Apprise notification plugin
- #43 Downloadable theme packages (Winamp sharing)
- #41 Demo app on chatwire.app
- #38 Photo CDN
- #36 Pinnable settings
- #20 Automation engine + #28 trigger grammar
- #27 MQTT output + #23 data exposure warning
- #65 Offline mode
- #15 Per-theme custom CSS scoping
- #14 Theme plugin registration
- #24 Discord server
- #21, #22 Documentation
- #25 Uninstaller testing
- #1 Mac DMG, #2 Custom marketplaces

## §4 Architecture notes

### CSS sanitizer (new in v1.14.0)
`web/theme_loader.py::sanitize_custom_css()` — strips `@import` and `http/https`
`url()` from custom CSS in theme packages. Called by `parse_package()`.
`custom_css_sanitized: bool` added to parsed package dict.

### Theme package format
Full schema at `docs/wiki/theme-format.md`. Example packs in `docs/examples/`.
Drop JSON in `~/.chatwire/themes/` → appears in Settings → Theme Packages dropdown.

### Standalone plugins
Three official plugins now live outside core:
- `chatwire-plugins/chatwire-ntfy/`
- `chatwire-plugins/chatwire-telegram/`
- `chatwire-plugins/chatwire-webhook/`
Install via `pipx inject chatwire <package-name>`.

## §5 Blockers

### PyPI publish blocked (CRITICAL — mbair can't upgrade)

**Symptom**: GH Actions run 25710413179 failed at "Publish to PyPI" step.
```
invalid-publisher: valid token, but no corresponding publisher
(Publisher with matching claims was not found)
```

**Root cause**: The `publish.yml` workflow uses OIDC trusted publishing, but
the trusted publisher entry on PyPI is not configured for the `chatwire-dev` repo.
The `PYPI_API_TOKEN` secret is also not set in repo secrets.

**Fix (choose one)**:
1. **OIDC (preferred)**: Go to https://pypi.org/manage/project/chatwire/settings/publishing/
   Add a new trusted publisher:
   - Owner: `allenbina`
   - Repository: `chatwire-dev`
   - Workflow: `publish.yml`
   - Environment: `pypi`
   Then re-run: `gh workflow run publish.yml --repo allenbina/chatwire-dev --ref v1.14.0`

2. **API token**: Create a PyPI token at https://pypi.org/manage/account/token/
   (scope: project "chatwire"), then add it as `PYPI_API_TOKEN` in the repo's
   GitHub Actions secrets. Then re-run the workflow.

**Ntfy sent**: Yes — Allen notified at 2026-05-12.

## §6 Next prompt

```
Read docs/HANDOFF.md in full. This is your state file.

STATE: Phase 27 complete — v1.14.0 tagged, all 10 chunks done.
  800 pytest + 163 Vitest — all green.

IMMEDIATE TASK: The PyPI publish for v1.14.0 failed (see §5 for details).
Check if Allen has fixed the PyPI publisher issue:
  curl -s https://pypi.org/pypi/chatwire/1.14.0/json | python3 -c "import sys,json; d=json.load(sys.stdin); print(d['info']['version'])"

If 1.14.0 IS on PyPI: deploy to mbair:
  ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir --index-url https://pypi.org/simple/ chatwire==1.14.0"
  ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge && /bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake"
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
  curl -s -d "v1.14.0 deployed to mbair — Phase 27 fully shipped" ntfy.sh/p9SKpYzY70LlyK1N

If 1.14.0 NOT on PyPI yet: send ntfy reminder and pick ONE feature from §3
  to start Phase 28. Prefer #79 (theme color editor UI) as it builds on the
  new theme ecosystem from Phase 27 Chunk 9.

NOTE: Run pytest as: python3 -m pytest tests/ --tb=short -q
```
