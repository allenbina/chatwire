# Handoff — chatwire 0.8.0 shipped

> Open Props integration complete (both chunks). chatwire 0.8.0 on PyPI,
> mbair upgraded, brew tap bumped to 0.8.0.

## 1. State as of 2026-05-08

- **PyPI**: chatwire 0.8.0 live.
- **mbair**: running 0.8.0, healthz green (port 8723).
- **brew tap**: bumped to 0.8.0 (allenbina/homebrew-tap).
- **Tests**: 135, all green.
- **Open Props**: both chunks complete.
  - Chunk 1 (commit 144e671): CDN import, --app-space-* + --app-font-size-*
    tokens, radius aliased to Open Props, all hardcoded px spacing/type in
    style.css replaced with token refs.
  - Chunk 2 (commit 84f04f8): --app-shadow-{sm,md,lg} + --app-ease-{out,in-out}
    + --app-radius-pill tokens; Shoelace shadow mapping; 4 hardcoded box-shadows
    replaced; stray border-radius values (8px, 10px, 12px, 999px) normalized to
    token refs.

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

## 3. Suggested follow-ups

No must-do items. Nice-to-haves in rough priority order:

1. **Dracula/dark theme**: the token vocabulary is now fully in place. A
   `web/static/themes/dracula.css` that overrides --app-color-* and --app-shadow-*
   is the natural next step for visual differentiation.
2. **Node.js 24 GH Actions**: the workflow warns about Node.js 20 deprecation
   (June 2026 default cutover). Update action versions:
   `actions/checkout@v4` → check for v5, `actions/setup-python@v5` → check
   for v6, etc.
3. **chatwire-telegram 0.2.0**: any new Telegram features (media, commands, etc.)
4. **Probe page UX**: add a refresh-all button and auto-refresh on the wizard
   probe step.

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

0.8.0 is shipped. Pick a follow-up from §3:

Option A (recommended): Dracula/dark theme.
Create web/static/themes/dracula.css that overrides the --app-color-*
and shadow tokens for a dark Dracula palette. Wire it into the theme
selector (if one exists) or add a data-theme="dracula" toggle.
Run pytest (135 must pass), commit, push to main. No version bump needed.

Option B: Node.js 24 GH Actions.
Update .github/workflows/ action versions to avoid the June 2026 cutover.
Check actions/checkout, actions/setup-python, actions/upload-artifact,
actions/download-artifact for newer major versions that support Node.js 24.
Commit, push, verify CI is green.

Pick whichever makes most sense given repo state. If neither is clearly
ready, check §3 for other ideas and do the most useful thing.
```
