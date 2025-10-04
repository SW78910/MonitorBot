#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd -P)"

# 1) permissions on our scripts
find "$REPO_ROOT/systemd/scripts" -type f -name '*.sh' -exec chmod +x {} +

# 2) link user units
"$REPO_ROOT/systemd/scripts/symlinks/sync.sh"

# 3) quick dependency checks (non-fatal hints)
need() { command -v "$1" >/dev/null 2>&1 || echo "Hint: missing '$1'"; }
need systemctl
need python3
need docker
if ! docker compose version >/dev/null 2>&1; then echo "Hint: install docker compose plugin"; fi
if ! id -nG "$USER" | grep -qw docker; then
  echo "Hint: add user to docker group: sudo usermod -aG docker $USER && newgrp docker"
fi

echo "Repo prepared. Units linked. You can now run per-service setup."
