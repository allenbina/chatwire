#!/bin/sh
set -e

# Check SSH key if bridge mode is enabled
if [ -n "$CHATWIRE_OSASCRIPT_SSH" ]; then
  if [ ! -f /root/.ssh/id_ed25519 ]; then
    echo "ERROR: No SSH key found at /root/.ssh/id_ed25519."
    echo ""
    echo "Either generate a dedicated key:"
    echo "  ssh-keygen -t ed25519 -f ~/.ssh/chatwire-docker -N \"\""
    echo "  cat ~/.ssh/chatwire-docker.pub >> ~/.ssh/authorized_keys"
    echo ""
    echo "Or point to an existing key:"
    echo "  CHATWIRE_SSH_KEY=~/.ssh/id_ed25519 docker compose up -d"
    exit 1
  fi
fi

exec "$@"
