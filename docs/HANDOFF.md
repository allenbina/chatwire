# Handoff after chatwire v0.6.0 ship (UI themes)

> Transient priming. v0.6.0 deployed to mbair on 2026-05-07.

## 1. State as of 2026-05-07 (post-0.6.0)

- **PyPI**: chatwire 0.6.0 published via OIDC trusted publisher. CDN
  lag pattern is unchanged from 0.5.x — the
  `--no-cache-dir --index-url https://pypi.org/simple/` install pattern
  still doesn't bypass the lag (see `reference_pipx_upgrade_cache.md`);
  retry once if the first install can't find the new version.
- **GitHub Release**: `v0.6.0` auto-created with generated notes by
  the publish workflow.
- **mbair**: upgraded to 0.6.0 via the usual recipe:
  `~/.local/pipx/venvs/chatwire/bin/python -m pip install
  --no-cache-dir --index-url https://pypi.org/simple/
  'chatwire==0.6.0'`. All three launchd agents
  (`dev.chatwire.{bridge,web,keepawake}`) restarted via
  `launchctl kickstart -k`. `/healthz` reports `release: 0.6.0`.
- **Brew tap**: formula bumped to v0.6.0 and pushed
  (`allenbina/homebrew-tap` `main`).
- **Auth still off on mbair**, web.theme still `default` — themes are
  opt-in via the new Appearance settings card; the rest of 0.5.1's
  posture is unchanged.

## 2. What 0.6.0 ships

**The themes pipeline §3 listed since 0.5.1.** The `--app-*` token
plumbing landed in 0.4.0; this release fills out the catalog and adds
the in-app switcher.

- **17 themes shipped.** 1 default + 16 ports (Dracula, Nord, Tokyo
  Night, One Dark/Light, Night Owl, Solarized Dark/Light, Gruvbox,
  GitHub Dark/Light, Catppuccin Latte/Frappé/Macchiato/Mocha, Rosé
  Pine). Each is a small CSS file under `web/static/themes/` setting
  `--app-*` values; the bridge (`_bridge.css`) propagates them onto
  Shoelace's `--sl-*` tokens so app CSS and Shoelace components
  stay coherent across every theme. Catalog + sources + licenses are
  in `web/static/themes/THEMES.md`.

- **In-app switcher.** A new "Appearance" card on the settings panel
  exposes a Shoelace `<sl-select>` driven from `themes.list_themes()`.
  Selecting a theme htmx-posts to `/api/settings/theme`, which
  validates the slug against the directory listing, persists it to
  `web.theme` in `~/.chatwire/config.json`, and re-renders the card.
  The response handler calls `window.__applyTheme(slug)` (defined in
  `index.html`) which swaps `data-theme` on `<html>` and reloads the
  per-theme stylesheet — the entire UI recolors live, no reload.

- **`web.theme` config key.** Migration `0004_web_theme.py` adds the
  key with default `"default"`. `web/themes.py` is the single source
  of truth for the catalog (slug + label + display order); the
  template loop reads from there.

Implementation notes worth remembering:

- The theme bridge model — themes set `--app-*`, the bridge maps to
  Shoelace's `--sl-*` — is a deliberate seam. It means swapping
  Shoelace for another component library would only rewrite
  `_bridge.css`; the 17 theme files would not need to touch their
  per-component overrides. If a Shoelace component looks off in one
  theme, the answer is to override the specific `--sl-color-*-NNN`
  in that theme's file, not to expand the bridge.

- `window.__applyTheme(slug)` is the only client-side seam. Because
  per-theme CSS is loaded as `<link rel="stylesheet"
  href="/static/themes/{{slug}}.css">`, switching is a `<link>` swap
  on the existing element, not adding/removing rules. This avoids
  flash-of-unstyled-content.

- The settings shot script (`/tmp/shot-themes.sh` on mbair) drives
  visual QA across all 17 themes. The default 1280x800 viewport
  shows everything down to the whitelist; the appearance card itself
  lives below the fold and needs `scrollIntoView` or a taller
  viewport — captured in `/tmp/cw-shots/appearance-*.png` for the
  0.6.0 ship review.

## 3. Active follow-ups (carried forward)

- **Telegram → external plugin.** Still pending. Goal: extract
  `integrations/telegram/` into its own pip-installable package
  (`chatwire-telegram`?) and discover plugins via the
  `chatwire.integrations` entry-point group instead of hardcoded
  imports. Entry-point seam already in place — see
  `integrations/base.py` + the `0002_integration_split` migration.
  Bigger architectural item; needs a decision on monorepo-with-
  packages/ vs separate-repo before starting. Likely v0.7.0 or v1.0.

- **Theme catalog pickups.** `gruvbox-light` is coded (CSS +
  themes.py + THEMES.md) but not yet shipped — needs version bump to
  0.6.1, commit, tag, push (triggers PyPI via GH Actions), mbair
  upgrade + launchd restart, brew tap bump. Remaining siblings:
  `rose-pine-moon`, `rose-pine-dawn`. Each is a drop-in file in
  `web/static/themes/` + a row in the catalog + a registration in
  `web/themes.py`.

- **`prefers-color-scheme` system theme.** The wizard currently picks
  one explicit theme; a future "system" option could pair a light and
  a dark theme and flip on `prefers-color-scheme`. Noted but not
  scoped — themes today are deliberate explicit choices for easier
  reasoning. See the bottom of THEMES.md for the rationale.

- **Auth hardening (remaining from 0.5.1).** The two items 0.5.1 left
  on the shelf are unchanged:
  - **CSRF on `/login` POST and `/api/auth/password`.** SameSite=Lax
    on the session cookie blocks the standard cross-site-form vector
    on modern browsers, so this is defense-in-depth rather than a
    real gap. Adding it means a token route (or per-form token
    minting) plus htmx-side wiring on every form that already works.
  - **`Secure` cookie flag.** Still off so LAN-over-http installs
    keep working. Flipping it on requires either gating the LAN
    pattern out of the README or adding a config knob. Not pressing.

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
- Memory: `reference_pipx_upgrade_cache.md` (PyPI CDN lag);
  `user_release_experience.md` (release blast-radius);
  `feedback_visual_qa_loop.md` (self-screenshot loop);
  `feedback_brew_tap_push.md` (brew tap push allow rule);
  `feedback_chatwire_release_push.md` (chatwire push allow rules).

## 6. Verbatim opening prompt for next session

```
Continuing chatwire. Read docs/HANDOFF.md first.

gruvbox-light theme is coded but not shipped. Finish the ship cycle:
bump _version.py to 0.6.1, commit, tag v0.6.1, push tag (triggers
PyPI publish via GH Actions), wait for PyPI CDN (~2min), ssh mbair
to upgrade chatwire + restart launchd agents, bump brew tap formula.
Then pick the next item from §3 (rose-pine-moon/dawn, or another
follow-up) and continue.
```
