# Handoff — Shoelace full migration (6 chunks)

> v0.7.0 deployed. chatwire-telegram on PyPI. Brew tap bumped.
> Next: migrate all remaining native HTML elements to Shoelace 2.18.0.

## 1. State as of 2026-05-07

- **PyPI**: chatwire 0.7.0, chatwire-telegram 0.1.0 — both live.
- **mbair**: running 0.7.0, Telegram plugin from PyPI, healthz green.
- **brew tap**: bumped to 0.7.0.
- **Tests**: 135, all green.
- **Shoelace**: 9 components in use (sl-button, sl-input, sl-select, sl-dialog,
  sl-spinner, sl-icon, sl-icon-button, sl-badge, sl-alert). Large parts of the
  UI still use native HTML elements with custom CSS — inconsistent look and feel.

## 2. What shipped (prior sessions)

- 0.7.0: Telegram extraction into chatwire-telegram plugin.
- chatwire-telegram PyPI publish (OIDC trusted publisher + GH Actions).
- Brew tap bump to 0.7.0.
- chatwire-loop.sh: widened tool allowlist, added mbair deployment preamble.

## 3. Shoelace migration chunks

HTMX 1.9.10 works with Shoelace form elements via FormData/ElementInternals —
confirmed by the existing sl-input in the composer. No compatibility issues.

Each chunk: edit templates + style.css, run pytest (135 must pass), commit,
push, ssh mbair to upgrade + restart + healthz.

### Chunk 1: Password inputs → sl-input ☐

Replace all 4 native `input[type=password]` elements.

**Files**: `web/templates/_login.html`, `web/templates/_password_card.html`,
`web/static/style.css`

| File | Line | Before | After |
|------|------|--------|-------|
| `_login.html` | 27 | `<input type="password" name="password" ...>` | `<sl-input type="password" name="password" autocomplete="current-password" autofocus required></sl-input>` |
| `_password_card.html` | 15 | `<input type="password" name="current_password" ...>` | `<sl-input type="password" name="current_password" autocomplete="current-password" required></sl-input>` |
| `_password_card.html` | 19 | `<input type="password" name="new_password" ...>` | `<sl-input type="password" name="new_password" autocomplete="new-password" minlength="6"></sl-input>` |
| `_password_card.html` | 39 | `<input type="password" name="new_password" ...>` | `<sl-input type="password" name="new_password" autocomplete="new-password" minlength="6" required></sl-input>` |

**CSS**: Remove `.login-field input[type=password]` (~line 970) and
`.pw-form input[type=password]` (~line 999) rules. Shoelace handles styling.

### Chunk 2: Whitelist input + wizard checkbox + details ☐

**Files**: `web/templates/_settings.html`, `web/templates/wizard/_identity.html`,
`web/templates/wizard/_telegram.html`, `web/static/style.css`

- Whitelist add: `<input type="text" name="input" list="contact-names">` →
  `<sl-input name="input" ...>`. Drop `<datalist>` (Shoelace doesn't support it;
  the autocomplete was server-rendered and limited).
- Identity checkboxes: `<input type="checkbox" name="self">` →
  `<sl-checkbox name="self" value="...">`.
- Telegram how-to: `<details><summary>` → `<sl-details summary="...">`.

**CSS**: Replace `.wl-add input[type=text]` and `.self-picks` rules.

### Chunk 3: Native buttons → sl-icon-button ☐

**Files**: `web/templates/_conversation.html`, `web/templates/_settings.html`,
`web/templates/_contact.html`, `web/templates/_conversations.html`,
`web/static/style.css`

- Back buttons (3 locations): `<button class="back-btn">‹</button>` →
  `<sl-icon-button name="chevron-left" class="back-btn" label="back">`.
- Gear link: `<a class="gear">⚙</a>` →
  `<sl-icon-button name="gear" class="gear" label="settings" hx-get="/settings" hx-target="#main" hx-swap="innerHTML">`.
- Attach label: `<label class="attach-btn">+</label>` →
  `<sl-icon-button name="paperclip" class="attach-btn" label="attach" onclick="document.getElementById('attach-input').click()">`.
- Emoji button: `<button class="emoji-btn">` (inline SVG) →
  `<sl-icon-button name="emoji-smile" id="emoji-btn" label="emoji">`.

**CSS**: Remove `.back-btn`, `.attach-btn`, `.emoji-btn` manual chrome (~80 lines).
Keep layout rules.

**JS**: Attach label uses `<label for=...>` trick → replace with onclick handler.
Emoji button getElementById still works (same id).

### Chunk 4: Error/hint divs → sl-alert ☐

**Files**: `web/templates/_login.html`, `web/templates/wizard/_security.html`,
`web/templates/wizard/_permissions.html`, `web/templates/wizard/_identity.html`,
`web/static/style.css`

- Login error: `<div class="login-error">` → `<sl-alert variant="warning" open>`.
- Wizard hints: `<p class="wizard-hint">` → `<sl-alert variant="primary" open>`.

**CSS**: Remove `.login-error` and `.wizard-hint` rules.

### Chunk 5: Section containers → sl-card ☐

**Files**: `web/templates/_login.html`, `web/templates/_settings.html`,
`web/templates/_password_card.html`, `web/templates/_appearance_card.html`,
`web/templates/_contact.html`, `web/static/style.css`

- Login card: `<div class="login-card">` → `<sl-card class="login-card">`.
- Settings sections: `<section class="settings-block">` →
  `<sl-card class="settings-block">`.
- Contact card: `<div class="contact-card">` → `<sl-card class="contact-card">`.

**Key**: `hx-target="#password-card"` with `hx-swap="outerHTML"` works because
the id stays on the sl-card element. Slotted content keeps CSS classes.

**CSS**: Remove explicit background/border/box-shadow from card classes.

### Chunk 6: Emoji popover → sl-dropdown + tooltips + dividers ☐

**Files**: `web/templates/_conversation.html`, `web/templates/_contact.html`,
`web/templates/_whitelist_rows.html`, `web/static/style.css`

- Emoji popover: `<div id="emoji-popover" hidden>` + manual JS →
  `<sl-dropdown>` wrapping trigger + picker (auto-positioning, auto-dismiss).
- Title attributes → `<sl-tooltip content="...">` wrappers.
- Contact list separators: CSS border-bottom → `<sl-divider>`.

**JS**: Remove manual show/hide + click-outside handlers (~20 lines).

## 4. Pointers

- Core repo:   <https://github.com/allenbina/chatwire>
- Plugin repo: <https://github.com/allenbina/chatwire-telegram>
- Tap:         <https://github.com/allenbina/homebrew-tap>
- Plugin arch: `docs/plugin-arch.md`
- Web port on mbair: **8723**
- Shoelace docs: <https://shoelace.style/components/input>

## 5. Ship cycle reference

See preamble in `scripts/chatwire-loop.sh` for full mbair deployment
commands with correct binary paths.

## 6. Verbatim opening prompt for next session

```
Continuing chatwire. Read docs/HANDOFF.md first.

Shoelace migration chunk 1/6: Password inputs → sl-input.

Replace all 4 native input[type=password] elements with sl-input:
- web/templates/_login.html line 27
- web/templates/_password_card.html lines 15, 19, 39

Then clean up the CSS in web/static/style.css:
- Remove .login-field input[type=password] rules (~line 970)
- Remove .pw-form input[type=password] rules (~line 999)

Shoelace handles its own styling — the theme bridge already maps --app-*
to --sl-* tokens. Keep the label/wrapper structure, just swap the element.

After: run pytest (135 must pass), commit, push to origin main.
Then deploy to mbair:
  ssh mbair "~/.local/pipx/venvs/chatwire/bin/python -m pip install --no-cache-dir --index-url https://pypi.org/simple/ chatwire==0.7.0"
  ssh mbair "/bin/launchctl kickstart -k gui/501/dev.chatwire.bridge && /bin/launchctl kickstart -k gui/501/dev.chatwire.web && /bin/launchctl kickstart -k gui/501/dev.chatwire.keepawake"
  ssh mbair "/usr/bin/curl -sf localhost:8723/healthz"

Update HANDOFF.md: mark chunk 1 done (☐ → ☑), write chunk 2 prompt in §6.
```
