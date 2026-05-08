# Handoff — chatwire 0.8.0 + CI Node.js 24 upgrade

> Open Props integration complete. GH Actions upgraded to Node.js 24 runtimes
> before the June 2026 forced cutover. chatwire 0.8.0 still current on PyPI/mbair.

## 1. State as of 2026-05-07

- **PyPI**: chatwire 0.8.0 live.
- **mbair**: running 0.8.0, healthz green (port 8723).
- **brew tap**: bumped to 0.8.0 (allenbina/homebrew-tap).
- **Tests**: 135, all green.
- **CI**: all four GitHub Actions now on Node.js 24 runtimes (commit d8eac39).
  - actions/checkout v5, setup-python v6, upload-artifact v7, download-artifact v8.
  - Safe until Node.js 20 removal on 2026-09-16 and beyond.
- **Themes**: 20 themes ship (dracula, nord, tokyo-night, one-dark/light, night-owl,
  solarized-dark/light, gruvbox/gruvbox-light, github-light/dark, catppuccin ×4,
  rose-pine ×3, system). All wired via `_bridge.css` token vocabulary. No work
  needed here — the suggested "Dracula follow-up" in the prior handoff was stale;
  dracula.css was already present from an earlier session.

## 2. What shipped (prior sessions)

- 0.7.0: Telegram extraction into chatwire-telegram plugin.
- chatwire-telegram PyPI publish (OIDC trusted publisher + GH Actions).
- Brew tap bump to 0.7.0.
- chatwire-loop.sh: widened tool allowlist, added mbair deployment preamble.
- Open Props chunk 1: CDN import, --app-space-* + --app-font-size-* tokens,
  radius aliased to Open Props, all hardcoded px spacing/type in style.css
  replaced with token references (commit 144e671).
- 0.8.0: Open Props chunk 2 (shadows + easing + radius cleanup). Full design
  token system now complete — no more hardcoded px values for spacing, type,
  shadows, or radii in style.css.
- CI Node.js 24 upgrade: checkout@v5, setup-python@v6, upload-artifact@v7,
  download-artifact@v8 (commit d8eac39).

## 3. Suggested follow-ups

No must-do items. Nice-to-haves in rough priority order:

1. **chatwire-telegram 0.2.0**: any new Telegram features (media, commands, etc.)
2. **Probe page UX**: add a refresh-all button and auto-refresh on the wizard
   probe step.
3. **chatwire 0.9.0 release**: once any of the above land, bump the version and
   ship the full release pipeline (bump _version.py → tag → PyPI → mbair → brew).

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

0.8.0 is shipped. CI is on Node.js 24. Pick a follow-up from §3:

Option A: chatwire-telegram 0.2.0.
Look at the chatwire-telegram plugin source and identify what Telegram
features are missing (media messages, inline commands, bot commands, etc.).
Implement the most valuable one, bump the plugin version, publish to PyPI.

Option B: Probe page UX.
In the web wizard (probe step), add a "Refresh all" button that re-runs
all probe checks without a full page reload (HTMX), and wire up auto-refresh
every 30 s while the step is visible.

Option C: chatwire 0.9.0 release.
If A or B landed, run the full ship cycle: bump _version.py, commit, tag,
push tag, wait for PyPI, upgrade mbair, bump brew tap.

Pick whichever makes most sense. If nothing is clearly ready, do the most
useful small cleanup you can find.
```
