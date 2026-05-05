"""First-run setup wizard.

Exposes a multi-step wizard at `/setup` that walks a fresh install through
permissions, identity, Telegram, and whitelist setup. Writes results to
`~/.imessage-bridge/config.json` directly — no in-memory wizard state.

Each step is a Jinja fragment swapped into `#wizard` via htmx. Save endpoints
return the next step's HTML and an `HX-Push-Url` header so the browser back
button works.

Mounted by `web/main.py` via `register_setup_routes(app, templates)`.
"""
from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import urllib.request
import urllib.error
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

import config as _bridge_config

STEPS = ("permissions", "identity", "telegram", "whitelist", "done")
STEP_TITLES = {
    "permissions": "Permissions",
    "identity": "Identity",
    "telegram": "Telegram",
    "whitelist": "Whitelist",
    "done": "Done",
}

CHAT_DB = Path.home() / "Library" / "Messages" / "chat.db"


# ---------- probes ----------

def probe_fda() -> dict:
    """Try to read chat.db. Success = FDA is granted to this process's python.

    Note: this checks FDA for whatever python is running the *web* process,
    which is the same binary the bridge uses (both come from the same venv).
    A fresh install where the user hasn't granted FDA yet will land here
    too — chat.db open will EPERM.
    """
    if not CHAT_DB.exists():
        return {"status": "fail",
                "detail": f"{CHAT_DB} not found — has Messages.app ever run on this account?"}
    try:
        with sqlite3.connect(f"file:{CHAT_DB}?mode=ro", uri=True) as c:
            n = c.execute("SELECT COUNT(*) FROM message").fetchone()[0]
        return {"status": "ok", "detail": f"{n:,} messages readable"}
    except sqlite3.OperationalError as e:
        return {"status": "fail",
                "detail": f"chat.db open denied: {e}. Grant Full Disk Access to "
                          f"the python.org Python framework binary."}
    except Exception as e:
        return {"status": "fail", "detail": f"{type(e).__name__}: {e}"}


def probe_automation() -> dict:
    """Probe Automation→Messages by asking Messages.app a trivial question.

    `count of services` is harmless and triggers the Automation prompt the
    first time. Once granted it returns silently. -1743 means denied.
    """
    try:
        r = subprocess.run(
            ["osascript", "-e", 'tell application "Messages" to count of services'],
            capture_output=True, text=True, timeout=10,
        )
    except FileNotFoundError:
        return {"status": "fail", "detail": "osascript not found (not on macOS?)"}
    except subprocess.TimeoutExpired:
        return {"status": "fail",
                "detail": "osascript timed out — Messages.app may not be running"}
    out = (r.stdout or "").strip()
    err = (r.stderr or "").strip()
    if r.returncode == 0 and out.isdigit():
        return {"status": "ok", "detail": f"Messages.app reachable ({out} services)"}
    if "1743" in err:
        return {"status": "fail",
                "detail": "Automation denied — System Settings → Privacy & Security "
                          "→ Automation, allow this terminal/Python to control Messages."}
    return {"status": "fail", "detail": err or out or "unknown osascript failure"}


def detect_self_handles() -> list[str]:
    """Read distinct chat.account_login values from chat.db.

    These are the iMessage/SMS accounts the user is signed into; they're the
    obvious "self" candidates. Format is "E:user@example.com" or
    "P:+15551234567" — we strip the prefix.
    """
    if not CHAT_DB.exists():
        return []
    try:
        with sqlite3.connect(f"file:{CHAT_DB}?mode=ro", uri=True) as c:
            rows = c.execute(
                "SELECT DISTINCT account_login FROM chat WHERE account_login IS NOT NULL"
            ).fetchall()
    except sqlite3.OperationalError:
        return []
    out = []
    for (login,) in rows:
        if not login:
            continue
        if login.startswith(("E:", "P:")):
            login = login[2:]
        if login and login not in out:
            out.append(login)
    return sorted(out)


# ---------- config helpers ----------

def _save_keys(updates: dict[str, str]) -> None:
    """Merge updates into config.json. Keys with empty values are removed."""
    cfg = _bridge_config.load_config()
    for k, v in updates.items():
        if v == "" or v is None:
            cfg.pop(k, None)
        else:
            cfg[k] = v
    _ensure_vapid(cfg)
    _bridge_config.save_config(cfg)


def _ensure_vapid(cfg: dict) -> None:
    """Generate a VAPID keypair on first save if absent.

    Web push subscriptions are tied to the public key; rotating means
    re-subscribing every browser. Generate once, persist forever.
    """
    if cfg.get("VAPID_PRIVATE_KEY") and cfg.get("VAPID_PUBLIC_KEY"):
        return
    try:
        priv_b64, pub_b64 = _generate_vapid_keypair()
    except Exception:
        # Don't block the wizard on a keygen failure; push is optional.
        return
    cfg["VAPID_PRIVATE_KEY"] = priv_b64
    cfg["VAPID_PUBLIC_KEY"] = pub_b64
    cfg.setdefault("VAPID_CONTACT", "mailto:admin@example.com")


def _generate_vapid_keypair() -> tuple[str, str]:
    """Return (private_b64url_der, public_b64url_raw) — exactly the shapes
    pywebpush and the browser PushManager accept.

    pywebpush.webpush(vapid_private_key=...) routes a non-file string through
    py_vapid.Vapid.from_string, which b64url-decodes and dispatches by length:
    32 bytes → raw scalar, else → DER. We emit DER because it round-trips
    cleanly with cryptography's PKCS8 export.

    Public side is the raw uncompressed P-256 point, base64url-no-pad — what
    `applicationServerKey` requires for PushManager.subscribe.
    """
    import base64
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    priv = ec.generate_private_key(ec.SECP256R1())
    priv_der = priv.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_raw = priv.public_key().public_bytes(
        encoding=serialization.Encoding.X962,
        format=serialization.PublicFormat.UncompressedPoint,
    )
    priv_b64url = base64.urlsafe_b64encode(priv_der).rstrip(b"=").decode()
    pub_b64url = base64.urlsafe_b64encode(pub_raw).rstrip(b"=").decode()
    return priv_b64url, pub_b64url


# ---------- step rendering ----------

def _ctx(step: str, *, request: Request, **extra: Any) -> dict:
    cfg = _bridge_config.load_config()
    return {
        "request": request,
        "step": step,
        "step_title": STEP_TITLES[step],
        "steps": STEPS,
        "step_titles": STEP_TITLES,
        "step_index": STEPS.index(step),
        "cfg": cfg,
        **extra,
    }


def _step_extras(step: str, cfg: dict) -> dict:
    """Per-step extra context, computed from current config + chat.db."""
    if step == "permissions":
        return {"fda": probe_fda(), "automation": probe_automation()}
    if step == "identity":
        configured = [h.strip() for h in
                      (cfg.get("SELF_HANDLES") or "").split(",") if h.strip()]
        detected = detect_self_handles()
        return {
            "configured": configured,
            "detected": detected,
            "all_candidates": sorted(set(detected) | set(configured)),
        }
    if step == "telegram":
        return {
            "token": cfg.get("TELEGRAM_BOT_TOKEN", ""),
            "allowed_user_ids": cfg.get("TELEGRAM_ALLOWED_USER_IDS", ""),
        }
    return {}


def register_setup_routes(app: FastAPI, templates: Jinja2Templates) -> None:
    """Mount wizard routes on the FastAPI app."""

    def render_step(request: Request, step: str, full_page: bool = False,
                    **extra) -> HTMLResponse:
        cfg = _bridge_config.load_config()
        ctx = _ctx(step, request=request, **_step_extras(step, cfg), **extra)
        template = "wizard/index.html" if full_page else f"wizard/_{step}.html"
        return templates.TemplateResponse(request, template, ctx)

    @app.get("/setup", response_class=HTMLResponse)
    async def setup_page(request: Request, step: str = "permissions"):
        if step not in STEPS:
            step = "permissions"
        return render_step(request, step, full_page=True)

    @app.get("/setup/step/{step}", response_class=HTMLResponse)
    async def setup_step(request: Request, step: str):
        if step not in STEPS:
            raise HTTPException(404, "unknown step")
        resp = render_step(request, step)
        resp.headers["HX-Push-Url"] = f"/setup?step={step}"
        return resp

    @app.post("/setup/check/permissions", response_class=HTMLResponse)
    async def setup_check_permissions(request: Request):
        return render_step(request, "permissions")

    @app.post("/setup/save/identity", response_class=HTMLResponse)
    async def setup_save_identity(request: Request):
        form = await request.form()
        # Multiple checkboxes named "self" + a free-text "extra".
        picks = [v.strip() for v in form.getlist("self") if v.strip()]
        extra = (form.get("extra") or "").strip()
        if extra:
            for h in extra.replace(",", " ").split():
                if h not in picks:
                    picks.append(h)
        _save_keys({"SELF_HANDLES": ",".join(picks)})
        resp = render_step(request, "telegram")
        resp.headers["HX-Push-Url"] = "/setup?step=telegram"
        return resp

    @app.post("/setup/save/telegram", response_class=HTMLResponse)
    async def setup_save_telegram(
        request: Request,
        token: str = Form(""),
        allowed_user_ids: str = Form(""),
    ):
        _save_keys({
            "TELEGRAM_BOT_TOKEN": token.strip(),
            "TELEGRAM_ALLOWED_USER_IDS": allowed_user_ids.strip(),
        })
        resp = render_step(request, "whitelist")
        resp.headers["HX-Push-Url"] = "/setup?step=whitelist"
        return resp

    @app.post("/setup/test/telegram", response_class=HTMLResponse)
    async def setup_test_telegram(request: Request, token: str = Form("")):
        token = token.strip()
        if not token:
            return HTMLResponse('<span class="probe-fail">Enter a token first.</span>')
        url = f"https://api.telegram.org/bot{token}/getMe"
        try:
            with urllib.request.urlopen(url, timeout=10) as r:
                data = json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            try:
                body = json.loads(e.read().decode())
                msg = body.get("description") or str(e)
            except Exception:
                msg = str(e)
            return HTMLResponse(f'<span class="probe-fail">{msg}</span>')
        except Exception as e:
            return HTMLResponse(f'<span class="probe-fail">{type(e).__name__}: {e}</span>')
        if not data.get("ok"):
            return HTMLResponse(
                f'<span class="probe-fail">{data.get("description", "unknown error")}</span>'
            )
        u = data.get("result", {})
        username = u.get("username", "?")
        first = u.get("first_name", "")
        return HTMLResponse(
            f'<span class="probe-ok">Connected to @{username} ({first}).</span>'
        )

    @app.get("/setup/done/restart-hint", response_class=HTMLResponse)
    async def setup_restart_hint(request: Request):
        # Convenience endpoint that just prints the kickstart command. The
        # done page links to it because we can't actually restart ourselves
        # from inside the running process (that would orphan the request).
        return HTMLResponse(
            'Run from a terminal:<br>'
            '<code>launchctl kickstart -k gui/$(id -u)/dev.imessagebridge.bridge</code><br>'
            '<code>launchctl kickstart -k gui/$(id -u)/dev.imessagebridge.web</code>'
        )
