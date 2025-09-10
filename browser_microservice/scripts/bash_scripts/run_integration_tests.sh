#!/bin/bash
# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Set the venv path to the parent directory's parent (adjust as needed)
ROOT_DIR="${SCRIPT_DIR}/../.."
echo "ROOT path: $ROOT_DIR"

# Move to the venv directory
cd "$ROOT_DIR" || { echo "Error: Cannot cd to $ROOT_DIR"; exit 1; }

# Check if the test directory exists
TEST_DIR="tests/integration_tests"
if [ ! -d "$TEST_DIR" ]; then
    echo "Error: Test directory \"$TEST_DIR\" not found in \"$ROOT_DIR\""
    exit 1
fi

# Run unit tests with verbose output
echo "Running integration tests from \"$TEST_DIR\"..."
python3 -m unittest discover -v "$TEST_DIR"

echo "Tests completed."