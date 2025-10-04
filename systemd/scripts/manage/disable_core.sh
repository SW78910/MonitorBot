# file: systemd/scripts/manage/disable_core.sh
#!/usr/bin/env bash
set -euo pipefail
systemctl --user disable --now python-scripts-setup.service || true
systemctl --user disable --now vgg-login.service || true
systemctl --user disable --now rust-monitor.service || true
