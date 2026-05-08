# Handoff — Open Props integration (2 chunks)

> v0.7.0 deployed. chatwire-telegram on PyPI. Brew tap bumped.
> Next: integrate Open Props design tokens to make the UI look polished.

## 1. State as of 2026-05-07

- **PyPI**: chatwire 0.7.0, chatwire-telegram 0.1.0 — both live.
- **mbair**: running 0.7.0, Telegram plugin from PyPI, healthz green (port 8723).
- **brew tap**: bumped to 0.7.0.
- **Tests**: 135, all green.
- **UI problem**: Colors are fine (21 themes via --app-color-* variables), Shoelace
  handles components, but spacing/shadows/radii/font-sizes use arbitrary hardcoded
  pixel values. No design scale — looks homemade.

## 2. What shipped (prior sessions)

- 0.7.0: Telegram extraction into chatwire-telegram plugin.
- chatwire-telegram PyPI publish (OIDC trusted publisher + GH Actions).
- Brew tap bump to 0.7.0.
- chatwire-loop.sh: widened tool allowlist, added mbair deployment preamble.

## 3. Open Props integration chunks

Open Props is a CSS-only library of design tokens. Import one CDN file, get a
professional spacing scale, shadow ramp, typography scale, and border-radius
system. No HTML changes, no build tools, no Shoelace conflicts.

Each chunk: edit CSS files, run pytest (135 must pass), commit, push to main.
Do NOT bump version or deploy per chunk — save for one 0.8.0 release after
both chunks land.

### Chunk 1: Import + Bridge + Spacing + Typography ☐

**Files**: `web/templates/index.html`, `web/templates/wizard/index.html`,
`web/templates/_login.html`, `web/static/themes/_bridge.css`,
`web/static/style.css`

**1a. Add Open Props CDN** to all three HTML `<head>` sections, BEFORE the
_bridge.css link:
```html
<link rel="stylesheet" href="https://unpkg.com/open-props">
```

**1b. Expand `_bridge.css`** with spacing + typography tokens in the existing
`:root` block. Use Open Props variables with px fallbacks:
```css
--app-space-1: var(--size-1, 0.25rem);   /* ~4px  */
--app-space-2: var(--size-2, 0.5rem);    /* ~8px  */
--app-space-3: var(--size-3, 1rem);      /* ~16px */
--app-space-4: var(--size-4, 1.25rem);   /* ~20px */
--app-space-5: var(--size-5, 1.5rem);    /* ~24px */
--app-space-6: var(--size-6, 2.25rem);   /* ~36px */
--app-space-7: var(--size-7, 3rem);      /* ~48px */

--app-font-size-xxs: var(--font-size-00, 0.625rem);  /* ~10px */
--app-font-size-xs:  var(--font-size-0, 0.75rem);    /* ~12px */
--app-font-size-sm:  var(--font-size-1, 0.875rem);   /* ~14px */
--app-font-size-md:  var(--font-size-2, 1rem);       /* ~16px */
--app-font-size-lg:  var(--font-size-3, 1.25rem);    /* ~20px */
--app-font-size-xl:  var(--font-size-5, 2rem);       /* ~32px */
```

Update existing radius tokens:
```css
--app-radius-sm: var(--radius-2, 4px);
--app-radius-md: var(--radius-2, 4px);
--app-radius-lg: var(--radius-3, 8px);
```

**1c. Replace hardcoded spacing in `style.css`**: every padding/margin/gap
in px → the appropriate --app-space-N variable.
- 4px → var(--app-space-1)
- 6-8px → var(--app-space-2)
- 10-12px → var(--app-space-2)
- 14-16px → var(--app-space-3)
- 20px → var(--app-space-4)
- 24px → var(--app-space-5)
- 28-32px → var(--app-space-5)

**1d. Replace hardcoded font sizes in `style.css`**:
- 10-11px → var(--app-font-size-xxs)
- 12-13px → var(--app-font-size-xs)
- 14-15px → var(--app-font-size-sm)
- 16px → var(--app-font-size-md)
- 19-22px → var(--app-font-size-lg)
Leave icon font-sizes (20px, 28px decorative icons) as hardcoded.

### Chunk 2: Shadows + Radii Cleanup + Easing ☐

**Files**: `web/static/themes/_bridge.css`, `web/static/style.css`

**2a. Add shadow + easing tokens to `_bridge.css`**:
```css
--app-shadow-sm: var(--shadow-1);
--app-shadow-md: var(--shadow-2);
--app-shadow-lg: var(--shadow-3);
--app-ease-out: var(--ease-out-3);
--app-ease-in-out: var(--ease-in-out-3);
```

Map to Shoelace:
```css
--sl-shadow-x-small: var(--app-shadow-sm);
--sl-shadow-small:   var(--app-shadow-sm);
--sl-shadow-medium:  var(--app-shadow-md);
--sl-shadow-large:   var(--app-shadow-lg);
```

**2b. Replace 4 hardcoded shadows** in style.css:
- Emoji popover box-shadow → var(--app-shadow-lg)
- Update banner box-shadow → var(--app-shadow-md)
- Wizard shell box-shadow → var(--app-shadow-sm)
- Login card box-shadow → var(--app-shadow-sm)

**2c. Normalize stray border-radius** values (8px, 10px, 999px) to
--app-radius-lg or --app-radius-pill. Keep 14px on .bubble (chat convention).
Keep 50% for circles.

## 4. After both chunks

Bump `_version.py` to 0.8.0, tag v0.8.0, push tag. Wait for PyPI. Then:
```
ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir --index-url https://pypi.org/simple/ chatwire==0.8.0"
ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge && /bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake"
ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"
```

## 5. Pointers

- Core repo:   <https://github.com/allenbina/chatwire>
- Plugin repo: <https://github.com/allenbina/chatwire-telegram>
- Tap:         <https://github.com/allenbina/homebrew-tap>
- Web port on mbair: **8723**
- Open Props docs: <https://open-props.style/>
- Plan file: `.claude/plans/cozy-bouncing-globe.md`

## 6. Verbatim opening prompt for next session

```
Continuing chatwire. Read docs/HANDOFF.md first.

Open Props integration chunk 1/2: Import + Bridge + Spacing + Typography.

Do exactly what §3 chunk 1 describes:
1a. Add <link rel="stylesheet" href="https://unpkg.com/open-props"> to
    index.html, wizard/index.html, and _login.html — BEFORE the _bridge.css link.
1b. Expand _bridge.css :root with --app-space-* and --app-font-size-* tokens
    aliasing Open Props variables (with fallbacks). Update --app-radius-* too.
1c. In style.css, replace every hardcoded padding/margin/gap px value with
    the appropriate --app-space-N variable.
1d. In style.css, replace every hardcoded font-size px value with the
    appropriate --app-font-size-* variable. Leave icon sizes hardcoded.

After: run pytest (135 must pass), commit, push to origin main.
Do NOT bump version or deploy — save for 0.8.0 after both chunks.

Update HANDOFF.md: mark chunk 1 done (☐ → ☑), write chunk 2 prompt in §6.
```
