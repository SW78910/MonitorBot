# file: systemd/scripts/logs/tail.sh
#!/usr/bin/env bash
set -euo pipefail
journalctl --user -t browser-ms -t rust-monitor -t vgg-login -f -o cat
