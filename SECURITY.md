# Security

## Threat model

chatwire is a single-user home server application. The expected deployment is on a private LAN, behind Tailscale, or fronted by Cloudflare Access. It is not designed for multi-tenant or public-internet deployment without a network-layer access control.

The guiding principle: **you can reach the box, you can read messages.** Auth is an additional layer, not the only one.

## Authentication

### Web UI (cookie auth)

- Passwords hashed with **PBKDF2-SHA256 at 200,000 rounds** with 16-byte random salt
- Session cookies are **HMAC-SHA256 signed**, 30-day TTL with sliding refresh
- Cookie flags: **HttpOnly**, **SameSite=lax**. `Secure` flag off by default (LAN installs use HTTP); enable via `WEB_SECURE_COOKIE=1` for HTTPS deployments
- **Login rate limiting**: 10 attempts per 15-minute sliding window per IP
- **CSRF protection**: HMAC-signed tokens with 1-hour TTL, validated on all cookie-authed POST/PUT/DELETE requests

### API keys (bearer auth)

- Keys hashed with **PBKDF2-SHA256** (same scheme as passwords) — plaintext never stored
- Validated with **timing-safe comparison** (`hmac.compare_digest`)
- Scoped: each key has explicit capability scopes (e.g., `send`, `read`, `mcp`)
- Bearer-authed requests are not subject to CSRF checks (token in header, not cookie)

### Rate limiting

- **Login**: 10 failures per 15min per IP (sliding window)
- **API**: 60 requests per minute per IP for all state-changing endpoints (POST/PUT/DELETE on /api/*)
- In-memory only — resets on restart (intentional: prevents permanent lockout)

## Input validation

- **Path traversal**: `/attachment` endpoint uses `.resolve().relative_to()` to enforce directory bounds
- **SQL injection**: All queries use parameterized placeholders — no string formatting with user input
- **XSS**: Message content rendered via `dangerouslySetInnerHTML` is sanitized through **DOMPurify**
- **ZIP handling**: Export uses sanitized filenames; theme upload extracts only specific named files

## Content Security Policy

```
default-src 'self'; frame-src 'self'; script-src 'self' 'unsafe-inline'
```

`unsafe-inline` is required for the React/Vite bootstrap. CORS headers are not sent (no cross-origin resource sharing).

## Plugin trust model

Plugins operate in one of four tiers:

| Tier | Access | Signing |
|------|--------|---------|
| **ui** | CSS/themes only, no bridge hooks | Not required |
| **notify** | Sanitized events (display name, is_group, timestamp — NO message text, phone, email, file paths) | Required |
| **official** | Message text + opaque conversation IDs (NO raw phone/email, NO contact list) | Required + maintainer review |
| **core** | Full bridge access | Built-in only, ships with chatwire |

- Plugin signatures use **Ed25519** with a project-maintained public key
- Unsigned plugins are rejected unless `CHATWIRE_TRUST_UNSIGNED=1` is set (development only)
- The `SandboxedContext` wrapper blocks all BridgeContext attributes not explicitly allowed for the tier

## Network exposure

The web server binds to `0.0.0.0` by default so it's accessible from other devices on the network. A startup warning is logged when no password is configured.

**Recommended deployment postures:**
- **LAN only**: Router firewall, no port forwarding
- **Tailscale**: Zero-config private network, no ports exposed
- **Cloudflare Access**: Identity-based access control in front of a CF Tunnel

## Reporting

If you find a security issue, email allenbina@gmail.com.
