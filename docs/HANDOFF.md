# Handoff — chatwire 0.9.0

> Probe page UX landed. 0.9.0 live on PyPI and mbair.

## 1. State as of 2026-05-08

- **PyPI**: chatwire 0.9.0 live.
- **mbair**: running 0.9.0, healthz green (port 8723).
- **brew tap**: bumped to 0.9.0 (allenbina/homebrew-tap).
- **Tests**: 135, all green.
- **CI**: all four GitHub Actions on Node.js 24 runtimes (actions/checkout v5,
  setup-python v6, upload-artifact v7, download-artifact v8).
- **Themes**: 20 themes ship, all wired via `_bridge.css` token vocabulary.

## 2. What shipped (prior sessions)

- 0.7.0: Telegram extraction into chatwire-telegram plugin.
- chatwire-telegram PyPI publish (OIDC trusted publisher + GH Actions).
- Brew tap bump to 0.7.0.
- chatwire-loop.sh: widened tool allowlist, added mbair deployment preamble.
- Open Props chunk 1: CDN import, --app-space-* + --app-font-size-* tokens,
  radius aliased to Open Props, all hardcoded px spacing/type in style.css
  replaced with token references (commit 144e671).
- 0.8.0: Open Props chunk 2 (shadows + easing + radius cleanup). Full design
  token system complete — no more hardcoded px values for spacing, type,
  shadows, or radii in style.css.
- CI Node.js 24 upgrade: checkout@v5, setup-python@v6, upload-artifact@v7,
  download-artifact@v8 (commit d8eac39).
- 0.9.0: Probe page UX — "Refresh all" button (renamed from "Re-check") and
  hidden HTMX polling div (`hx-trigger="every 30s"`) that re-runs both
  probes (FDA + Automation) automatically while the permissions step is in
  the DOM. Timer cleans itself up when the element is removed (commit 76efd30).

## 3. Suggested follow-ups

No must-do items. Nice-to-haves in rough priority order:

1. **chatwire-telegram 0.2.0**: add outbound document/video/audio handling
   (Telegram → iMessage file sends). The inbound direction already relays
   all media types; outbound only handles text and photos. A catch-all
   `MessageHandler(filters.Document | filters.Video | filters.Audio, …)`
   that downloads the file and calls `send_file` on the bridge would cover
   most of the gap.
2. **chatwire 0.10.0 release**: once telegram 0.2.0 or any other feature
   lands, run the full ship cycle.

## 4. Release pipeline (for reference)

Bump `_version.py`, commit, tag vX.Y.Z, push tag. Wait ~2 min for PyPI CDN, then:
```
ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir --index-url https://pypi.org/simple/ chatwire==X.Y.Z"
ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge && /bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake"
ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
```
Brew tap: clone/pull github.com/allenbina/homebrew-tap on plinux, update
`Formula/chatwire.rb` (url + sha256), commit, push.

## 5. Pointers

- Core repo:   <https://github.com/allenbina/chatwire>
- Plugin repo: <https://github.com/allenbina/chatwire-telegram>
- Tap:         <https://github.com/allenbina/homebrew-tap>
- Web port on mbair: **8723**
- Open Props docs: <https://open-props.style/>

## 6. Verbatim opening prompt for next session

```
Continuing chatwire. Read docs/HANDOFF.md first.

0.9.0 is shipped. Pick a follow-up from §3:

Option A: chatwire-telegram 0.2.0.
Add outbound file handling to the Telegram plugin: when a user sends a
document, video, or audio message to the bot, download it and relay it
to iMessage via send_file (or equivalent bridge call). Inbound relay
already works for all media types — this closes the outbound gap.
Bump the plugin version, publish to PyPI.

Option B: chatwire 0.10.0 release.
If Option A landed (or any other feature), run the full ship cycle:
bump _version.py, commit, tag, push tag, wait for PyPI, upgrade mbair,
bump brew tap.

Pick whichever makes most sense. If nothing is clearly ready, do the
most useful small cleanup you can find.
```
