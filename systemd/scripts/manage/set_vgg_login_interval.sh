# file: systemd/scripts/manage/set_vgg_login_interval.sh
#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 1 ]]; then
  echo "usage: $0 <interval>   (examples: 5min, 300s, 1h)"
  exit 1
fi

INTERVAL="$1"

# Disable any existing vgg-login@*.timer instances
while read -r t; do
  [[ -z "$t" ]] && continue
  systemctl --user disable --now "$t" || true
done < <(systemctl --user list-unit-files | awk '/vgg-login@.*\.timer/ {print $1}')

# Enable the requested interval
systemctl --user enable --now "vgg-login@${INTERVAL}.timer"

echo "Set vgg-login interval to ${INTERVAL} (enabled and started)."
