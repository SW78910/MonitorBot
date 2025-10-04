#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd -P)"

INTERVAL="${1:-30min}"

# ensure units are linked
"$REPO_ROOT/systemd/scripts/symlinks/sync.sh"

# set/enable the vgg-login timer instance
"$REPO_ROOT/systemd/scripts/manage/set_vgg_login_interval.sh" "$INTERVAL"

echo "VGG timer set to '${INTERVAL}'."
