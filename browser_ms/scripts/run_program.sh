#!/usr/bin/env bash
set -euo pipefail

# Example usage:
# ./run_program.sh \
#   --url "https://example.com" \
#   [--proxies "./scripts/example_proxies.txt"] \
#   [--emails "./scripts/example_emails.csv"] \
#   [--concurrency 5] \
#   [--headless "false"] \
#   [--humanize "true"] \
#   [--disable-coop "false"] \
#   [--block-images "false"] \
#   [--nav-timeout-ms 60000] \
#   [--retries 1]

# Move from the script's directory to project root
cd "$(dirname "$0")/.."

# Required arg
URL=""

# Defaults for these two
PROXIES="./accounts/proxies.txt"
EMAILS="./accounts/emails.txt"

# Args to forward to Python
PY_ARGS=()

# Parse script arguments
while [[ $# -gt 0 ]]; do
  case "$1" in
    --url) URL="$2"; PY_ARGS+=("$1" "$2"); shift 2 ;;
    --proxies) PROXIES="$2"; shift 2 ;;  # don't forward yet, we add later
    --emails) EMAILS="$2"; shift 2 ;;   # don't forward yet, we add later
    *) PY_ARGS+=("$1" "$2"); shift 2 ;;
  esac
done

# Ensure required arg is set
if [[ -z "$URL" ]]; then
  echo "Error: --url is required"
  exit 1
fi

# Always forward proxies and emails (default or overridden)
PY_ARGS+=(--proxies "$PROXIES" --emails "$EMAILS")

# Export PYTHONPATH to `./src`
export PYTHONPATH="$PWD/src:${PYTHONPATH:-}"

# Run camoform CLI
python3 ./src/main.py run "${PY_ARGS[@]}"
