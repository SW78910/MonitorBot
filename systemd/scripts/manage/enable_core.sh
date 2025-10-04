# file: systemd/scripts/manage/enable_core.sh
#!/usr/bin/env bash
set -euo pipefail
systemctl --user enable --now browser-ms.service
systemctl --user enable --now rust-monitor.service
