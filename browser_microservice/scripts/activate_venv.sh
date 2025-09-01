# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Set the PYTHONPATH to the parent directory of the script location
export VENV="${SCRIPT_DIR}/.."

# Move to the venv directory
cd $VENV

# Activate venv
source/bin/activate
