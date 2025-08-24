#!/usr/bin/env bash
set -euo pipefail

echo "Uninstalling Camoufox browser binary..."
OS="$(uname -s)"
echo "Detected OS: $OS"

if [[ "$OS" == "Darwin" || "$OS" == "Linux" ]]; then
  # macOS / Linux: use the module entrypoint
  python3 -m camoufox remove
else
  # Windows (Git Bash, etc.): call the CLI directly
  camoufox remove
fi

echo "Camoufox browser binary removed."

# Optional: show install path (if you want to verify cleanup)
if [[ "$OS" == "Darwin" || "$OS" == "Linux" ]]; then
  echo "Current camoufox path (should be empty/clean after remove):"
  python3 -m camoufox path || true
else
  echo "Current camoufox path (should be empty/clean after remove):"
  camoufox path || true
fi

echo "Done!"
