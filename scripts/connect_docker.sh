#!/usr/bin/env bash
set -euo pipefail

HOST=${1:-}
CONTEXT=${2:-remote}
SSH_KEY=${3:-}

function check_docker() {
  if ! command -v docker >/dev/null 2>&1; then
    echo "Docker CLI not found. Install Docker first." >&2
    exit 1
  fi
  docker version >/dev/null 2>&1 || { echo "Cannot talk to Docker daemon." >&2; exit 1; }
}

check_docker

if [ -z "$HOST" ]; then
  echo "No host supplied — showing local Docker info"
  docker info
  exit 0
fi

if [[ $HOST == ssh://* ]]; then
  HOST_URI="$HOST"
else
  HOST_URI="ssh://$HOST"
fi

echo "Creating docker context '$CONTEXT' -> $HOST_URI"
if ! docker context create "$CONTEXT" --docker "host=$HOST_URI" 2>/dev/null; then
  echo "docker context create failed (it may already exist). Continuing..."
fi

echo "Switching to context '$CONTEXT'"
docker context use "$CONTEXT"

echo "Listing containers on $HOST_URI"
docker ps

echo
echo "If an SSH key is required, add it to your agent or ~/.ssh/config. Example ~/.ssh/config entry:"
echo "Host myremote"
echo "    HostName example.com"
if [ -n "$SSH_KEY" ]; then
  echo "    IdentityFile $SSH_KEY"
fi

echo "To switch back to local Docker: docker context use default"
