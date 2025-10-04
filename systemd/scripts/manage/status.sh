# file: systemd/scripts/manage/status.sh
#!/usr/bin/env bash
set -euo pipefail
systemctl --user status browser-ms.service rust-monitor.service vgg-login.service || true
echo
systemctl --user list-timers --all | awk 'NR==1 || /vgg-login@|NEXT/'
echo
echo "Active units (filtered):"
systemctl --user list-units --type=service --type=timer --all | awk 'NR==1 || /browser-ms|rust-monitor|vgg-login/'
