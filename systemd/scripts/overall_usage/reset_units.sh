#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd -P)"

"$REPO_ROOT/systemd/scripts/symlinks/wipe.sh"
"$REPO_ROOT/systemd/scripts/symlinks/sync.sh"

echo "Units reset (wiped->relinked)."
