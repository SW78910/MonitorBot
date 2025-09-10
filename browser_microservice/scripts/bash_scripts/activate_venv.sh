#!/bin/bash
# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Set the venv path to the parent directory's parent (adjust as needed)
VENV="${SCRIPT_DIR}/../.."
echo "VENV path: $VENV"

# Move to the venv directory
cd "$VENV" || { echo "Error: Cannot cd to $VENV"; exit 1; }

# Activate venv (assuming it's named 'venv'—change if different)
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
    echo "Virtual environment activated."
else
    echo "Error: venv/bin/activate not found in $VENV"
    exit 1
fi