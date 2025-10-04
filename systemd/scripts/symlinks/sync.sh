# file: systemd/scripts/symlinks/sync.sh
#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="/home/samhillman/Documents/PersonalProjects/MonitorBot/MonitorBot"
UNIT_SRC_DIR="$REPO_ROOT/systemd/user"
UNIT_DST_DIR="$HOME/.config/systemd/user"

mkdir -p "$UNIT_DST_DIR"

mapfile -t UNITS < <(find "$UNIT_SRC_DIR" -maxdepth 1 -type f \( -name "*.service" -o -name "*.timer" \) -printf "%f\n")

for u in "${UNITS[@]}"; do
  ln -sf "$UNIT_SRC_DIR/$u" "$UNIT_DST_DIR/$u"
done

systemctl --user daemon-reload
echo "Symlinked ${#UNITS[@]} unit(s) and reloaded."
