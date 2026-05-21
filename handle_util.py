"""Canonical handle normalization. Every component must use this."""
from __future__ import annotations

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

    # Only treat as phone-like if the string contains ONLY phone-number characters
    # (digits, spaces, parens, dashes, dots, plus). Strings with letters or other
    # characters (e.g. arbitrary IDs) fall through to the lowercase fallback.
    if not re.match(r'^[+\d\s().\\-]+$', h):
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
