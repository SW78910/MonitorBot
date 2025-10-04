# file: systemd/scripts/symlinks/wipe.sh
#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="/home/samhillman/Documents/PersonalProjects/MonitorBot/MonitorBot"
UNIT_DST_DIR="$HOME/.config/systemd/user"

# Stop & disable known units if present
systemctl --user disable --now browser-ms.service rust-monitor.service || true

# Disable all vgg-login timers
while read -r t; do
  [[ -z "$t" ]] && continue
  systemctl --user disable --now "$t" || true
done < <(systemctl --user list-unit-files | awk '/vgg-login@.*\.timer/ {print $1}')

# Remove only symlinks that point into our repo
while read -r path; do
  [[ -z "$path" ]] && continue
  target="$(readlink -f "$path" || true)"
  if [[ "$target" == "$REPO_ROOT/"* ]]; then
    rm -f "$path"
  fi
done < <(find "$UNIT_DST_DIR" -maxdepth 1 -type l -printf "%p\n")

systemctl --user daemon-reload
echo "Wiped symlinks pointing to $REPO_ROOT and reloaded."
