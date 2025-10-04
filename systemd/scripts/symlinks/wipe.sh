#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd -P)"
UNIT_DST_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"

# Disable/stop and remove any unit symlink that points back into this repo
while IFS= read -r -d '' link; do
  base="$(basename "$link")"
  target="$(readlink -f "$link" || true)"
  [[ -z "$target" ]] && continue
  if [[ "$target" == "$REPO_ROOT/"* ]]; then
    systemctl --user disable --now "$base" || true
    rm -f "$link"
  fi
done < <(find "$UNIT_DST_DIR" -maxdepth 1 -type l -print0)

systemctl --user daemon-reload
systemctl --user reset-failed || true
echo "Removed unit symlinks pointing to $REPO_ROOT"
