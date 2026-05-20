# Install Method Test Results

> Automated overnight testing on mbair (macOS 12.7.6, Python 3.14.1)
> Started: 2026-05-16 ~22:06 PDT

## Phase 0: Clean Slate

| Check | Result |
|-------|--------|
| pipx uninstall | ✓ "uninstalled chatwire!" |
| which chatwire | ✓ not found |
| config.json exists | ✓ /Users/allen/.chatwire/config.json |

**Status: PASS**

---

## Phase 1: pipx

| Step | Result |
|------|--------|
| Install from git | ✓ chatwire 1.14.0, Python 3.14.1 |
| `chatwire --version` | ✓ "chatwire 1.14.0" |
| `chatwire doctor` | ✓ all critical checks passed |
| `chatwire status` | ✓ Install: pipx, Config found, Agents found |
| detect_install_method | ✓ "pipx" |
| healthz (web server) | ✓ `{"ok":true,"version":"1778994412","release":"1.14.0"}` |
| heartbeat endpoint | ✓ `{"ok":true,"ts":...,"bridge_alive":false,"last_heartbeat":null}` |
| Uninstall | ✓ "uninstalled chatwire!" |
| which after uninstall | ✓ not found |
| Reinstall | ✓ chatwire 1.14.0 |
| healthz after reinstall | ✓ `{"ok":true,"version":"1778994477","release":"1.14.0"}` |
| Final uninstall | ✓ clean |

**Doctor output:**
- ✓ macOS 12.7.6
- ✓ Python 3.14.1 ≥ 3.10
- ⚠ MCP package not installed (expected — optional extra)
- ✓ Full Disk Access — 24,747 messages readable
- ✓ Automation → Messages reachable
- ✓ pipx found
- ✓ Install method: pipx (upgrade: pipx upgrade chatwire)
- ✓ sips available
- ✓ config.json (mode 600)
- ✓ agent plists present
- ⚠ agents not loaded (expected — we stopped them)

**Notes:**
- Web server takes ~10-12s to start (contacts load: 2053 handles, image index: 1120)
- bridge_alive=false expected (bridge not running during test)
- MCP warning is info-level, not a failure

**Status: PASS**

---

## Phase 2: uv

| Step | Result |
|------|--------|
| Install from git | ✓ chatwire 1.14.0, uv downloaded cpython-3.10.20 |
| `chatwire --version` | ✓ "chatwire 1.14.0" |
| `chatwire doctor` | ✓ all critical checks passed |
| `chatwire status` | ✓ Install: uv, Config found, Agents found |
| detect_install_method | ✓ "uv" |
| healthz (web server) | ✓ `{"ok":true,"version":"1778994626","release":"1.14.0"}` |
| Uninstall | ✓ "Uninstalled 2 executables: chatwire, chatwire-toolbar" |
| which after uninstall | ✓ not found |
| Reinstall | ✓ chatwire 1.14.0 (resolved in 1.48s, installed in 93ms) |
| healthz after reinstall | ✓ ok |
| Final uninstall | ✓ clean |

**Notable findings:**
- uv downloads its OWN Python (cpython-3.10.20) — does NOT use the system Python 3.14
- Non-framework Python warning fires correctly: warns about TCC identity mismatch
- Suggests `CHATWIRE_ALLOW_NON_FRAMEWORK_PYTHON=1` to suppress
- Reinstall is FAST: 1.48s resolve + 93ms install (cached wheels)
- Site-packages at: `/Users/allen/.local/share/uv/tools/chatwire/lib/python3.10/site-packages`
- 52 packages total (full dep tree)

**Status: PASS** (with expected non-framework warning)

## Phase 3: brew

| Step | Result |
|------|--------|
| `brew tap allenbina/chatwire` | ✗ FAILED — repo doesn't exist or is private |
| `brew install chatwire` | ✗ FAILED — "No available formula with the name chatwire" |
| All subsequent steps | SKIPPED |

**Error detail:**
```
fatal: could not read Username for 'https://github.com': Device not configured
Error: Failure while executing; `git clone https://github.com/allenbina/homebrew-chatwire ...` exited with 128.
```

**Root cause:** The Homebrew tap repo `github.com/allenbina/homebrew-chatwire` either:
1. Does not exist yet (most likely — INSTALL_TESTING.md lists it as TODO)
2. Is private and brew can't authenticate (no SSH key configured for brew's git)

**Action needed:**
- Create public repo `allenbina/homebrew-chatwire` with `Formula/chatwire.rb`
- OR use SSH URL for tap: `brew tap allenbina/chatwire git@github.com:allenbina/homebrew-chatwire.git`

**Note:** Brew also found similar cask `chatwise` — no conflict but worth knowing.

**Status: EXPECTED FAILURE** (tap not yet published)

## Phase 4: Cross-method duplicates

| Step | Result |
|------|--------|
| Install pipx | ✓ chatwire 1.14.0 |
| Install uv on top (no --force) | ✗ "Executables already exist" — uv refuses by default |
| Install uv --force | ✓ overwrites symlink at ~/.local/bin/chatwire |
| which chatwire after force | → `/Users/allen/.local/bin/chatwire` → uv's copy |
| Doctor duplicate warning | ✗ **NOT triggered** — see analysis below |
| pipx venv still exists? | ✓ yes, at ~/.local/pipx/venvs/chatwire/bin/chatwire |
| pipx list shows issue | ✓ "symlink missing or pointing to unexpected location" |
| Uninstall uv | ✓ removes symlinks |
| which after uv uninstall | ✗ not found (pipx symlink was overwritten, not restored) |
| pipx binary directly | ✓ still works: `~/.local/pipx/venvs/chatwire/bin/chatwire --version` = 1.14.0 |
| Uninstall pipx | ✓ clean |

**Key findings:**

1. **No true duplicate scenario possible** — both pipx and uv symlink to the SAME path (`~/.local/bin/chatwire`). `uv --force` overwrites pipx's symlink. They can't coexist on PATH.

2. **`check_duplicate_installs()` won't trigger** because there's only ever one `chatwire` binary on PATH at a time. The function scans PATH for multiple `chatwire` executables — since both tools target `~/.local/bin/`, only one wins.

3. **Orphaned pipx venv**: After `uv --force`, pipx's venv still exists but its PATH symlink is gone. `pipx list` correctly warns "symlink missing or pointing to unexpected location."

4. **Uninstall uv doesn't restore pipx**: After removing uv's chatwire, `which chatwire` fails — the pipx symlink was overwritten and not restored. User would need `pipx reinstall chatwire` to fix.

5. **Brew WOULD create a true duplicate** (installs to `/usr/local/bin/chatwire`) — but brew tap doesn't exist yet to test this.

**Bug/improvement suggestion:** `check_duplicate_installs()` should also check for orphaned pipx venvs that have lost their symlinks, and warn if a venv exists but the PATH binary points elsewhere.

**Status: PARTIAL PASS** — duplicate detection can't trigger with pipx+uv (same bin dir), but the scenario is handled gracefully by uv's refusal without --force

## Phase 5: Install over existing (same method)

### pipx

| Step | Result |
|------|--------|
| Install | ✓ chatwire 1.14.0 |
| Install again (no uninstall) | ✓ Refused: "already seems to be installed. Pass '--force' or use 'pipx upgrade'" |
| Install --force | ✓ Overwrites cleanly, version still 1.14.0 |
| Version after force | ✓ 1.14.0 |

### uv

| Step | Result |
|------|--------|
| Install | ✓ chatwire 1.14.0 |
| Install again (no uninstall) | ✓ **Succeeds silently** — "Checked 52 packages in 3ms, Installed 2 executables" |
| Install --force | ✓ Full reinstall |
| Version after force | ✓ 1.14.0 |

**Key findings:**

1. **pipx behavior**: Refuses to overwrite without `--force`. Suggests `pipx upgrade` as alternative. Clean, safe default.
2. **uv behavior**: Happily reinstalls over itself without `--force` (idempotent). No error, no warning. This is arguably better UX for CI/scripted installs.
3. Both tools work correctly after force-reinstall — version, doctor, health all pass.
4. Neither tool corrupts config or loses state on force-reinstall.

**Status: PASS**

## Phase 6: Silent install + step-by-step user flow

### chatwire init — existing config

| Step | Result |
|------|--------|
| `chatwire init` (config exists) | ✓ Prompts "Config already exists. Re-run setup? [y/N]" |
| Pipe empty input | ✗ EOFError crash (no graceful handling of EOF on re-run prompt) |

### chatwire init — fresh install (non-interactive)

| Step | Result |
|------|--------|
| Remove config, pipe `+15551234567\ny\n` | ✓ Full flow completes |
| Config written | ✓ install_method: pipx, self_handles, VAPID keypair, port 8723 |
| VAPID auto-generated | ✓ EC P-256 keypair in config.json |
| Plists written | ✓ bridge + web plists in ~/Library/LaunchAgents/ |
| Agents loaded | ✓ "loaded dev.chatwire.bridge.plist / web.plist" |
| Amphetamine note | ✓ Printed |
| Doctor hint | ✓ Printed |

### Full user flow (post-init)

| Step | Result |
|------|--------|
| `chatwire doctor` | ✓ ALL checks pass (including loaded agents) |
| healthz (after 14s) | ✓ `{"ok":true,"version":"1778995359","release":"1.14.0"}` |
| heartbeat | ✓ `{"ok":true,...,"bridge_alive":false}` (expected — fake handles) |
| `chatwire status` | ✓ Install: pipx, Config found, Agents found |
| launchctl list | ✓ web running (PID 77789), bridge exited (code 1 — fake handles) |

**Key findings:**

1. **Non-interactive init works**: Pipe `phone_number\ny\n` to fully automate setup. No env vars needed.
2. **EOFError on re-run prompt**: When config exists and stdin is empty/piped, `chatwire init` crashes with an unhandled EOFError instead of gracefully defaulting to "N". **This is a bug.**
3. **VAPID auto-generation works**: EC P-256 keypair generated without user input.
4. **Bridge fails with fake handles**: Expected — no real phone number in whitelist, so bridge exits. Not a bug in the install flow.
5. **keepawake plist still exists**: `init` wrote a keepawake plist even though keepawake was removed in Phase 93. Old plist file lingering from previous installs — `install-agents` should not write it.

**Bug filed:**
- `chatwire init` should catch EOFError on the "Re-run setup?" prompt and default to "N"

**Status: PASS** (with one minor bug noted)

## Phase 7: Restore production

| Step | Result |
|------|--------|
| Uninstall test install | ✓ |
| Reinstall via pipx | ✓ chatwire 1.14.0 |
| Restore original config | ✓ config.json.bak → config.json |
| Load web agent | ✓ PID 77876, exit 0 |
| Load bridge agent | ✓ PID 77878, exit 0 |
| /healthz | ✓ `{"ok":true,"version":"1778995541","release":"1.14.0"}` |
| /api/heartbeat | ✓ `{"ok":true,"bridge_alive":true,"last_heartbeat":1778995556.7}` |

**Status: PASS — production fully restored and healthy**

---

## Summary

| Phase | Test | Status |
|-------|------|--------|
| 0 | Clean slate | ✓ PASS |
| 1 | pipx (install/healthz/uninstall/reinstall/uninstall) | ✓ PASS |
| 2 | uv (install/healthz/uninstall/reinstall/uninstall) | ✓ PASS (with expected non-framework warning) |
| 3 | brew (tap + install) | ⚠ EXPECTED FAILURE (tap repo doesn't exist) |
| 4 | Cross-method duplicate detection | ⚠ PARTIAL (pipx+uv share bin dir, can't truly coexist) |
| 5 | Install over existing (force reinstall) | ✓ PASS |
| 6 | Silent install + step-by-step user flow | ✓ PASS (1 minor bug: EOFError) |
| 7 | Restore production | ✓ PASS |

### Bugs found

1. **`chatwire init` EOFError** — When config exists and stdin is piped/empty, the "Re-run setup? [y/N]" prompt crashes with unhandled EOFError. Should catch and default to "N".

### Improvements suggested

1. **`check_duplicate_installs()`** — Can't detect pipx vs uv conflict because both use `~/.local/bin/`. Should also check for orphaned pipx venvs whose symlinks were overwritten.
2. **Homebrew tap** — Needs `github.com/allenbina/homebrew-chatwire` repo created before brew install can work.
3. **uv Python choice** — uv downloads cpython-3.10.20 instead of using the system Python 3.14. Users may want `uv tool install --python /Library/Frameworks/Python.framework/Versions/3.14/bin/python3.14 chatwire` to use framework Python.

### Timing

- pipx install: ~15s (builds from git)
- pipx reinstall: ~15s
- uv first install: ~30s (downloads Python + builds)
- uv reinstall: ~3s (cached)
- Web startup: ~12s (contacts load: 2053 handles)

### Final state

mbair is healthy and running chatwire 1.14.0 via pipx with original config restored. Bridge alive, web responding on port 8723.
