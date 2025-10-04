#!/usr/bin/env bash
set -euo pipefail

# Resolve repo root from this script's path: systemd/scripts/symlinks/sync.sh -> repo root = ../../..
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd -P)"

UNIT_SRC_DIR="$REPO_ROOT/systemd/user"
UNIT_DST_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"

mkdir -p "$UNIT_DST_DIR"

# Link all unit files (service/timer/path/socket) from the repo into the user dir
while IFS= read -r -d '' file; do
  base="$(basename "$file")"
  ln -sf "$file" "$UNIT_DST_DIR/$base"
done < <(find "$UNIT_SRC_DIR" -maxdepth 1 -type f \
        \( -name '*.service' -o -name '*.timer' -o -name '*.path' -o -name '*.socket' \) -print0)

systemctl --user daemon-reload
systemctl --user reset-failed || true
echo "Linked units from $UNIT_SRC_DIR → $UNIT_DST_DIR"
