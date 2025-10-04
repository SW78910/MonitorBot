# file: systemd/scripts/manage/enable_core.sh
#!/usr/bin/env bash
set -euo pipefail
systemctl --user start vgg-login.service           # pulls in setup via Requires
systemctl --user enable --now rust-monitor.service # only long-running gets enabled
