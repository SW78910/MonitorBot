#!/usr/bin/env bash
set -euo pipefail

# one-shot run; setup runs via Requires=
systemctl --user start vgg-login.service
systemctl --user status --no-pager -n 20 vgg-login.service python-scripts-setup.service || true
