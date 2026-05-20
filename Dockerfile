# ─────────────────────────────────────────────────────────────────────────────
# Stage 1: Build the React frontend
# ─────────────────────────────────────────────────────────────────────────────
FROM node:22-slim AS frontend-builder
WORKDIR /build

COPY web/frontend/package*.json ./
RUN npm ci --prefer-offline

COPY web/frontend/ ./
RUN npm run build

# ─────────────────────────────────────────────────────────────────────────────
# Stage 2: Runtime image
#
# chatwire is an iMessage bridge designed for macOS. This image supports
# two modes:
#
# 1. Full bridge (recommended): Set CHATWIRE_OSASCRIPT_SSH and bind-mount
#    chat.db from the macOS host. iMessage reading AND sending work via
#    SSH to the host for osascript calls.
#
# 2. Web-only: Without CHATWIRE_OSASCRIPT_SSH, the image serves the
#    dashboard only (same as before).
#
# What works in full-bridge mode:
#   ✓ Web dashboard + React SPA (served from /app)
#   ✓ REST API (api/v1/*)
#   ✓ SSE live-update stream (tails a mounted mirror.jsonl)
#   ✓ Push-notification subscription endpoint
#   ✓ Healthz probe (/healthz)
#   ✓ Reading chat.db          (bind-mounted from macOS host)
#   ✓ Sending iMessages        (via SSH osascript to macOS host)
#
# What DOES NOT work in Docker:
#   ✗ macOS menu-bar toolbar   (rumps, PyObjC)
#
# Runtime environment variables (all optional):
#   WEB_PORT=8723              Override the listening port.
#   SELF_HANDLES               Comma-separated iMessage handles to treat as self.
#   TG_BOT_TOKEN               Telegram bot token (enables Telegram relay).
#   TG_CHAT_ID                 Telegram chat/group ID.
#   WEB_SECRET_KEY             HMAC secret for session cookies.
#   CHATWIRE_OSASCRIPT_SSH     SSH target for osascript (e.g. user@host.docker.internal)
#   CHATWIRE_CHAT_DB           Path to chat.db inside container (e.g. /data/messages/chat.db)
#
# State / config is read from ~/.chatwire (i.e. /root/.chatwire when running
# as root, the default). Mount a host directory there to persist state or to
# supply a pre-built config.json:
#   docker run -v /path/to/chatwire-state:/root/.chatwire ...
# ─────────────────────────────────────────────────────────────────────────────
FROM python:3.13-slim AS runtime
WORKDIR /app

# gcc + libffi-dev are needed to build cffi (pulled in by cryptography).
RUN apt-get update && apt-get install -y --no-install-recommends \
        gcc \
        libffi-dev \
        openssh-client \
        curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python runtime dependencies.
# rumps is macOS-only and is excluded automatically on Linux by the
# `sys_platform == 'darwin'` marker in pyproject.toml, so we install
# the remaining deps directly here.
RUN pip install --no-cache-dir \
        "fastapi>=0.110" \
        "uvicorn[standard]>=0.27" \
        "jinja2>=3.1" \
        "python-multipart>=0.0.9" \
        "pywebpush>=2.0" \
        httpx \
        "jsonschema>=4" \
        "cryptography>=2.6"

# Copy the source tree (node_modules and other large dirs are in .dockerignore).
COPY . .

# Overwrite the (empty) web/frontend/dist/ with the production build from Stage 1.
COPY --from=frontend-builder /build/dist/ web/frontend/dist/

EXPOSE 8723
ENV WEB_PORT=8723

COPY docker-entrypoint.sh /usr/local/bin/
RUN chmod +x /usr/local/bin/docker-entrypoint.sh
ENTRYPOINT ["docker-entrypoint.sh"]

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD curl -sf http://localhost:${WEB_PORT}/healthz || exit 1

CMD ["python", "bridge.py"]
