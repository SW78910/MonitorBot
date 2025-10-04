#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd -P)"

# ensure units are linked
"$REPO_ROOT/systemd/scripts/symlinks/sync.sh"

# enable/start rust-monitor (if present)
if systemctl --user cat rust-monitor.service >/dev/null 2>&1; then
  systemctl --user enable --now rust-monitor.service
  echo "rust-monitor.service enabled and started."
else
  echo "rust-monitor.service not found; ensure the unit exists under systemd/user/."
  exit 1
fi
