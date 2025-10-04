#!/usr/bin/env bash
set -euo pipefail

echo "== Services =="
systemctl --user status --no-pager -n 20 rust-monitor.service vgg-login.service python-scripts-setup.service || true
echo
echo "== Timers =="
systemctl --user list-timers --all --no-pager 'vgg-login@*.timer' || true
