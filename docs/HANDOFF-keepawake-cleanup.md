# Handoff — Keepawake Removal Cleanup (1 chunk)

> The keepawake launchd agent was removed in a previous wave (template
> deleted, `PLIST_NAMES` trimmed to bridge+web). But stale references
> remain throughout the codebase — code, tests, docs, and scripts.
> Clean them all out.

## 1. State

- **Template deleted**: `templates/launchd/keepawake.plist.template` — already gone.
- **PLIST_NAMES**: `chatwire_cli.py` line 42 — already `("bridge", "web")`.
- **Install/uninstall agents**: `chatwire_cli.py` — already correct (bridge + web only).
- **mbair**: still has `dev.chatwire.keepawake.plist` loaded from a previous install.
  User will manually `launchctl bootout` + remove the file. Not in scope for this chunk.
- **Recommendation**: Users who want sleep prevention should use Amphetamine
  (Mac App Store) or `caffeinate` manually. Not chatwire's job.

## 2. Stale references to remove

### Code files

1. **`web/service_control.py`** line 11
   - Remove `"keepawake": "dev.chatwire.keepawake"` from the `SERVICES` dict.
   - Update the docstring (line 18) — remove keepawake from the return dict description.

2. **`web/main.py`** lines 3240, 3262
   - Line 3240: docstring mentions `{bridge: bool, web: bool, keepawake: bool}` —
     remove keepawake.
   - Line 3262: Body description mentions `"bridge"|"web"|"keepawake"` —
     remove keepawake.

3. **`scripts/uninstall.sh`** lines 20, 65
   - Line 20: `SERVICES=(bridge web keepawake)` → `SERVICES=(bridge web)`
   - Line 65: `echo "  • launchd agents (bridge, web, keepawake)"` →
     `echo "  • launchd agents (bridge, web)"`

4. **`scripts/chatwire-loop.sh`** line 300
   - Remove `dev.chatwire.keepawake` from the restart command example in the
     help/usage text.

5. **`templates/launchd/bridge.plist.template`** line 15
   - Remove the comment referencing keepawake. The line says:
     `chat.db reads fail. Keep-awake is the separate ${LABEL_PREFIX}.keepawake`
   - Delete or rewrite the sentence — keepawake no longer exists.

### Tests

6. **`tests/test_uninstall.py`** line 55
   - Remove `"keepawake"` from the service list being tested.

7. **`tests/test_advanced_settings.py`** lines 176-216
   - Line 176: Remove keepawake from mock launchctl output.
   - Line 181: Remove `assert result["keepawake"] is True`.
   - Line 187: Remove `assert result["keepawake"] is False`.
   - Line 194: Remove `assert result["keepawake"] is False`.
   - Lines 196-201: Delete `test_only_keepawake_running` test entirely.
   - Line 212: Remove `assert result["keepawake"] is False`.
   - Line 216: `assert set(result.keys()) == {"bridge", "web", "keepawake"}` →
     `assert set(result.keys()) == {"bridge", "web"}`.

### Docs

8. **`docs/onboarding.md`** lines 53, 108
   - Line 53: Remove keepawake from agent plists table row.
   - Line 108: Remove `dev.chatwire.keepawake` row from service table.

9. **`docs/wiki/architecture.md`** lines 3, 14
   - Line 3: Remove "plus a keepawake" from the description.
   - Line 14: Remove `└── dev.chatwire.keepawake` from the tree diagram.

10. **`docs/wiki/disk-layout.md`** lines 67, 79
    - Line 67: Remove `dev.chatwire.keepawake.plist` row from table.
    - Line 79: Remove `keepawake-stderr.log` row from table.

11. **`docs/wiki/install-uninstall.md`** lines 61, 107
    - Line 61: Remove `dev.chatwire.keepawake` row from service table.
    - Line 107: Remove `launchctl bootout gui/$(id -u)/dev.chatwire.keepawake` line.

12. **`docs/REFERENCE_INSTALL.md`** lines 190-194
    - Remove the entire "Dedicated keep-awake agent" paragraph and the
      `cp`/`launchctl load` commands that follow it.

### Handoff docs (leave as-is)

- `docs/HANDOFF.md`, `docs/HANDOFF-wave3.md`, `docs/HANDOFF-wave5.md` —
  these are historical records. The keepawake references document what
  was true at the time. Do NOT edit handoff docs.

## 3. Verification

1. `grep -r keepawake --include='*.py' --include='*.sh' --include='*.md' .`
   — should only match HANDOFF docs (historical) and this file.
2. `python3 -m pytest tests/test_uninstall.py tests/test_advanced_settings.py -v`
   — all pass.
3. `python3 -m pytest tests/ --tb=short -q` — full suite passes.

Commit message: `fix: remove stale keepawake references from code, tests, and docs`

## 4. Next prompt

```
Read docs/HANDOFF-keepawake-cleanup.md and execute the cleanup.

Remove all stale keepawake references from code, tests, and docs as
listed in §2. Do NOT edit HANDOFF docs (they're historical records).

Key files:
- web/service_control.py (line 11, 18)
- web/main.py (lines 3240, 3262)
- scripts/uninstall.sh (lines 20, 65)
- scripts/chatwire-loop.sh (line 300)
- templates/launchd/bridge.plist.template (line 15)
- tests/test_uninstall.py (line 55)
- tests/test_advanced_settings.py (lines 176-216)
- docs/onboarding.md (lines 53, 108)
- docs/wiki/architecture.md (lines 3, 14)
- docs/wiki/disk-layout.md (lines 67, 79)
- docs/wiki/install-uninstall.md (lines 61, 107)
- docs/REFERENCE_INSTALL.md (lines 190-194)

Run pytest after. Commit: "fix: remove stale keepawake references
from code, tests, and docs"
```
