#!/usr/bin/env bash
set -euo pipefail

echo "Installing camoufox with geoip..."
pip install -U "camoufox[geoip]"

OS="$(uname -s)"
echo "Detected OS: $OS"

echo "Fetching the Camoufox browser binary..."
if [[ "$OS" == "Darwin" || "$OS" == "Linux" ]]; then
  # MacOS and Linux
  python3 -m camoufox fetch
else
  # Windows (Git Bash, etc.)
  camoufox fetch
fi

# Something like `/Users/sam/Library/Caches/camoufox`
echo "Retrieving installation path..."
if [[ "$OS" == "Darwin" || "$OS" == "Linux" ]]; then
  python3 -m camoufox path
else
  camoufox path
fi

echo "Done!"
