"""Optional cookie-session auth for the chatwire web UI.

Disabled by default — when no `web.auth` block is in config, every request
is allowed through (matching the historic "you can reach the box, you can
read messages" posture noted in `web/main.py`'s module docstring).

When enabled, requests outside a small public-paths whitelist (login,
logout, healthz, version, /static, favicons) need a valid signed session
cookie or they get redirected (HTML) or 401'd (htmx fragment, identified
by `HX-Request: true`).

Storage shape under `web.auth`:
  password_hash:    pbkdf2_sha256$rounds$salt_b64$hash_b64
  session_secret:   urlsafe_b64(32 random bytes)

Cookie format: `{issued_at}.{hex_sig}` where
  hex_sig = HMAC-SHA256(session_secret, str(issued_at)).
Sessions live `SESSION_TTL_S` and rotate when `session_secret` rotates.

Lockout escape hatch: stop the web agent, edit `~/.chatwire/config.json`
(already chmod 600), drop the `web.auth` block, restart. Auth is disabled
by absence — no separate "off" flag needed.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import time
from typing import Optional

PBKDF2_ROUNDS = 200_000
SESSION_TTL_S = 30 * 86_400
COOKIE_NAME = "chatwire_session"

# Anything matching these patterns bypasses the auth check. /login itself
# must be public (otherwise you can't ever log in); /healthz/version are
# probes the bridge process and update-check use; /static and the favicons
# are fetched before any login UI renders.
_PUBLIC_PATHS = frozenset({
    "/login", "/logout", "/healthz", "/version",
    "/favicon.ico", "/favicon.svg",
})
_PUBLIC_PREFIXES = ("/static/",)


def is_public_path(path: str) -> bool:
    if path in _PUBLIC_PATHS:
        return True
    return any(path.startswith(p) for p in _PUBLIC_PREFIXES)


# ---------- password hashing ----------

def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ROUNDS,
    )
    return "pbkdf2_sha256${rounds}${salt}${hash}".format(
        rounds=PBKDF2_ROUNDS,
        salt=_b64e(salt),
        hash=_b64e(digest),
    )


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, rounds_s, salt_b64, hash_b64 = stored.split("$", 3)
    except ValueError:
        return False
    if algo != "pbkdf2_sha256":
        return False
    try:
        rounds = int(rounds_s)
        salt = _b64d(salt_b64)
        expected = _b64d(hash_b64)
    except (ValueError, _Base64Error):
        return False
    actual = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, rounds,
    )
    return hmac.compare_digest(actual, expected)


# ---------- session cookies ----------

def new_session_secret() -> str:
    return _b64e(secrets.token_bytes(32))


def issue_cookie(session_secret: str, *, now: Optional[int] = None) -> str:
    issued_at = int(time.time()) if now is None else int(now)
    sig = _sign(session_secret, str(issued_at))
    return f"{issued_at}.{sig}"


def verify_cookie(
    cookie: Optional[str], session_secret: str, *, now: Optional[int] = None,
) -> bool:
    if not cookie or "." not in cookie:
        return False
    ts_s, sig = cookie.split(".", 1)
    if not ts_s.isdigit():
        return False
    expected = _sign(session_secret, ts_s)
    if not hmac.compare_digest(expected, sig):
        return False
    issued_at = int(ts_s)
    cur = int(time.time()) if now is None else int(now)
    if issued_at < cur - SESSION_TTL_S:
        return False
    # Generous clock-skew window: a cookie issued slightly in the future
    # (NTP nudge between issuer and verifier) is fine; a cookie far in the
    # future is bogus.
    if issued_at > cur + 60:
        return False
    return True


# ---------- config helpers ----------

def auth_block(cfg: dict) -> Optional[dict]:
    """Return the configured `web.auth` block iff fully populated.

    A half-populated block (one of the two fields missing) reads as
    "auth not configured" — same as a missing block. This protects
    against a partial write leaving the UI in an unrecoverable state.
    """
    auth = (cfg.get("web") or {}).get("auth") or {}
    pw = auth.get("password_hash")
    secret = auth.get("session_secret")
    if pw and secret:
        return {"password_hash": pw, "session_secret": secret}
    return None


def has_password(cfg: dict) -> bool:
    return auth_block(cfg) is not None


# ---------- internals ----------

class _Base64Error(Exception):
    pass


def _b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64d(s: str) -> bytes:
    pad = "=" * (-len(s) % 4)
    try:
        return base64.urlsafe_b64decode(s + pad)
    except Exception as e:  # pragma: no cover — surface as a typed error
        raise _Base64Error(str(e))


def _sign(session_secret: str, payload: str) -> str:
    return hmac.new(
        session_secret.encode("utf-8"),
        payload.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
