# HANDOFF: Whitelist Handle Normalization Bug

## Problem

Short codes (e.g. `89361`) in chat.db don't have a `+` prefix, but the whitelist stores them as `+89361`. The sidebar comparison fails because `"89361" != "+89361"`.

User added "edward jones emergency" (short code `89361`) to the whitelist. It appears in Settings but NOT in the sidebar because of this mismatch.

## Root cause

Two places need fixing:

### 1. Whitelist add normalization (`whitelist.py`)

When a handle is added to the whitelist, it should normalize short codes. Currently the `add()` function lowercases but doesn't strip `+` from non-phone-number short codes.

**File:** `/home/mediafront/git/chatwire/whitelist.py`

Find the `add()` function. It normalizes to lowercase but doesn't handle the `+` prefix on short codes. A short code is a numeric string under ~6 digits. Phone numbers are 10+ digits with country code.

**Fix:** When adding a handle, if it's `+` followed by only digits AND the digit count is ≤ 6, strip the `+`. This distinguishes short codes (`89361` → 5 digits) from phone numbers (`+14153594356` → 11 digits).

```python
def _normalize_handle(h: str) -> str:
    h = h.strip().lower()
    # Short codes: +NNNNN (≤6 digits) → strip the +
    # Phone numbers: +1NNNNNNNNNN (≥7 digits) → keep the +
    if h.startswith('+') and h[1:].isdigit() and len(h[1:]) <= 6:
        h = h[1:]
    return h
```

Apply this normalization in `add()` and anywhere else handles are normalized for comparison.

### 2. Sidebar comparison (`web/main.py` line 1230)

The comparison `if h.lower() not in scope` doesn't normalize the chat.db handle. If chat.db has `89361` and whitelist has `+89361`, they won't match.

**File:** `/home/mediafront/git/chatwire/web/main.py`, function `list_conversations()`, line ~1230.

**Fix:** Apply the same normalization to both sides. Either:
- Normalize `h` from chat.db before comparing: `if _normalize_handle(h) not in scope`
- Or normalize the whitelist entries when loading them (better — single point of normalization)

The cleanest fix is normalizing in `wl_all()` when the whitelist is loaded, so every consumer gets normalized handles.

### 3. Immediate data fix

**File on mbair:** `/Users/allen/.chatwire/whitelist.json`

Change `"+89361"` to `"89361"` in the handles array. This is a one-line fix via SSH:

```bash
ssh allen@192.168.50.89 "python3 -c \"
import json
p = '/Users/allen/.chatwire/whitelist.json'
d = json.load(open(p))
d['handles'] = [h.lstrip('+') if h.lstrip('+').isdigit() and len(h.lstrip('+')) <= 6 else h for h in d['handles']]
json.dump(d, open(p, 'w'), indent=2)
print('Fixed. Handles:', [h for h in d['handles'] if len(h) < 8])
\""
```

## Files to modify

| File | Change |
|------|--------|
| `whitelist.py` | Add `_normalize_handle()`, apply in `add()` and `wl_all()` |
| `web/main.py` | No change needed if normalization happens at the whitelist layer |
| mbair `whitelist.json` | Strip `+` from short code `89361` (data fix) |

## Acceptance criteria

- [ ] Adding `+89361` to the whitelist stores it as `89361`
- [ ] `89361` in chat.db matches `89361` in whitelist (sidebar shows the contact)
- [ ] Phone numbers like `+14153594356` are NOT affected (keep the `+`)
- [ ] Existing whitelist entries are normalized on load
- [ ] Data fix applied on mbair — `89361` shows in sidebar after fix

## Do NOT

- Change how phone numbers (7+ digits) are stored
- Modify the sidebar SQL query
- Touch the frontend
- Add new dependencies
