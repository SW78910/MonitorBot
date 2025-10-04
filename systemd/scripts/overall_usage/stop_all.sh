#!/usr/bin/env bash
set -euo pipefail

# disable all instantiated vgg-login timers
while read -r t; do
  [[ -z "$t" ]] && continue
  systemctl --user disable --now "$t" || true
done < <(systemctl --user list-unit-files --type=timer --no-legend \
          | awk '/^vgg-login@[^.]+\.timer/ {print $1}')

# stop oneshot service if currently running
systemctl --user stop vgg-login.service || true

# stop/disable rust monitor
systemctl --user disable --now rust-monitor.service || true

echo "All timers/services stopped."
