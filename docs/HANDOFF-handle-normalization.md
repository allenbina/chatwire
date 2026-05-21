# HANDOFF: Unified Handle Normalization

## Problem

The codebase has **15 independent places** that normalize phone handles, each doing it differently. Every patch creates a new mismatch downstream. Short codes, phone numbers, and emails are compared inconsistently across contacts, whitelist, sidebar, history, bridge, and echo dedup.

**Specific symptom:** short code `89361` (Edward Jones) — whitelist stored `+89361`, contacts stored `+89361`, chat.db stores `89361`. Sent messages to the short code may be linked to a different handle variant (e.g. `+189361`) by Messages.app, so they're missing from the thread view.

## The Fix

ONE canonical `normalize_handle()` function. Used everywhere. Delete all other normalizers.

## Step 1: Create `handle_util.py` (new file, repo root)

```python
"""Canonical handle normalization. Every component must use this."""

import re


def normalize_handle(raw: str) -> str:
    """Normalize a handle to match how chat.db stores it.

    Rules:
    - Email addresses: lowercase, strip whitespace
    - Short codes (<=6 digits): raw digits only, no +
    - US phone numbers (10 digits): +1NNNNNNNNNN
    - US phone numbers (11 digits starting with 1): +1NNNNNNNNNN  
    - International numbers (7+ digits): +<digits>
    - Group GUIDs (contain ';'): return as-is
    - Everything else: lowercase, strip whitespace
    """
    h = raw.strip()
    if not h:
        return h

    # Group GUIDs — don't touch
    if ';' in h:
        return h

    # Email addresses
    if '@' in h:
        return h.lower()

    # Phone-like: extract digits
    digits = re.sub(r'[^\d]', '', h)
    if not digits:
        return h.lower()

    # Short codes: 6 or fewer digits — no + prefix
    if len(digits) <= 6:
        return digits

    # US 10-digit: add +1
    if len(digits) == 10:
        return '+1' + digits

    # US 11-digit starting with 1: add +
    if len(digits) == 11 and digits.startswith('1'):
        return '+' + digits

    # International: add +
    return '+' + digits


def all_handle_variants(handle: str) -> set[str]:
    """Return all forms chat.db might store a handle under.
    
    Apple's Messages.app sometimes creates multiple handle rows for the
    same logical contact (e.g. '89361' from SMS delivery vs '+189361'
    from a send attempt). This returns all plausible variants so SQL
    queries can find messages under any form.
    """
    norm = normalize_handle(handle)
    variants = {norm}

    # For short codes, Apple might store with +1 prefix
    digits = re.sub(r'[^\d]', '', norm)
    if digits and len(digits) <= 6:
        variants.add('+1' + digits)
        variants.add('+' + digits)

    # For numbers with +, also try without
    if norm.startswith('+'):
        variants.add(norm[1:])

    return variants
```

## Step 2: Create `tests/test_handle_util.py`

Test cases:
- Short codes: `"89361"`, `"+89361"`, `"893-61"` → all produce `"89361"`
- US 10-digit: `"(415) 359-4356"` → `"+14153594356"`
- US 11-digit: `"+14153594356"` → `"+14153594356"` (unchanged)
- International: `"+447911123456"` → `"+447911123456"`
- Email: `"Alice@Example.com"` → `"alice@example.com"`
- Group GUID: `"iMessage;+;chat8326345645490532"` → unchanged
- Empty string: `""` → `""`
- `all_handle_variants("89361")` → `{"89361", "+189361", "+89361"}`
- `all_handle_variants("+14153594356")` → `{"+14153594356", "14153594356"}`

## Step 3: Replace all normalizers

### `contacts.py`
- **Delete** `_norm_phone()` (lines 24-36)
- **Import** `from handle_util import normalize_handle`
- **Replace** `_norm_phone(num)` with `normalize_handle(num)` in `load_lookup()` (~line 73) and `load_image_index()`

### `whitelist.py`
- **Delete** `_normalize_handle()` (the function we added earlier today)
- **Import** `from handle_util import normalize_handle`
- **Replace** all calls to `_normalize_handle(h)` with `normalize_handle(h)` — in `_read_file()`, `add()`, `remove()`, `_seed_from_env_if_missing()`

### `bridge.py`
- **Import** `from handle_util import normalize_handle`
- **Line ~229** (`_should_relay`): replace `msg.handle.lower()` with `normalize_handle(msg.handle)`
- **Lines ~193-209** (echo dedup): replace `.lower()` with `normalize_handle()` in `_record_text_send()`, `_record_photo_send()`, `_is_bridge_text_echo()`, `_is_bridge_photo_echo()`
- **Lines ~67-71** (SELF_HANDLES construction): normalize with `normalize_handle()`

### `echo_log.py`
- **Import** `from handle_util import normalize_handle`
- **Replace** `handle.lower()` with `normalize_handle(handle)` in `register()` and `seen_recently()`

### `web/main.py` — THE CRITICAL FIXES

**list_conversations() (~line 1230):**
- Replace `h.lower()` with `normalize_handle(h)` when comparing against scope and looking up CONTACTS

**_handles_for_canonical() (~line 1195):**
- Use `all_handle_variants()` to expand the handle set before building SQL placeholders
- This is what fixes the missing sent message — it ensures the SQL queries `h.id IN ('89361', '+189361', '+89361')` instead of just `h.id IN ('89361')`

**HISTORY_SQL_TEMPLATE (~line 549):**
- Change `WHERE h.id IN ({placeholders})` to use `LOWER(h.id) IN ({placeholders})` for case-insensitive matching
- Apply the same to CONVOS_SQL, EXPORT_MSGS_HANDLE_SQL, EXPORT_PHOTOS_HANDLE_SQL, CONTACT_MEDIA_SQL, REPLY_PARENT_SQL

### `web/api_ui.py`
- **Import** `from handle_util import normalize_handle`
- **Lines ~228, 274**: replace `.lower()` with `normalize_handle()` for relay scope checks

### `web/api_v1.py`
- **Import** `from handle_util import normalize_handle`
- **Lines ~134, 163**: replace `.lower()` with `normalize_handle()` for relay scope checks

### `chat_send.py`
- Already uses `LOWER(h.id)` in SQL — verify the Python-side value is also normalized

### `read_state.py`
- Verify callers pass normalized handles. Add `normalize_handle()` to `mark_seen()` and `get_last_seen()` if not.

## Step 4: Verify

```bash
cd /home/mediafront/git/chatwire
python3 -m pytest tests/test_handle_util.py -v
python3 -m pytest tests/ -v --timeout=30
```

Also verify on mbair:
```bash
ssh allen@192.168.50.89 "sqlite3 ~/Library/Messages/chat.db \"SELECT id FROM handle WHERE id LIKE '%89361%'\""
```
This will show all handle variants Apple created for `89361` — the `all_handle_variants()` function should cover them all.

## Acceptance criteria

- [ ] `handle_util.py` created with `normalize_handle()` and `all_handle_variants()`
- [ ] `tests/test_handle_util.py` created and passing
- [ ] `contacts.py:_norm_phone()` deleted, replaced with `normalize_handle`
- [ ] `whitelist.py:_normalize_handle()` deleted, replaced with `normalize_handle`
- [ ] All 15 normalization points use `normalize_handle` from `handle_util`
- [ ] `_handles_for_canonical()` uses `all_handle_variants()` to expand SQL queries
- [ ] History SQL uses `LOWER(h.id)` for case-insensitive matching
- [ ] Existing test suite still passes
- [ ] `grep -rn "\.lower()" --include="*.py" bridge.py echo_log.py whitelist.py contacts.py web/main.py web/api_ui.py web/api_v1.py` shows no handle-related `.lower()` calls remaining (text/email lowercasing in other contexts is fine)

## Do NOT

- Add new dependencies
- Change the whitelist.json format
- Change the chat.db schema
- Modify the frontend
- Touch plugin code
- Add caching or performance optimizations
- Change any SQL query logic beyond the `h.id IN (...)` → `LOWER(h.id) IN (...)` fix and expanding placeholders via `all_handle_variants()`
