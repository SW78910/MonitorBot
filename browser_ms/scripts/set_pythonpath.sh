# scripts/set_pythonpath.sh

# Get this script's directory in bash OR zsh
if [ -n "$ZSH_VERSION" ]; then
  SCRIPT_PATH="${(%):-%N}"
  SCRIPT_DIR="$(cd "$(dirname "$SCRIPT_PATH")" && pwd -P)"
else
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
fi

export PYTHONPATH="${SCRIPT_DIR}/../src"
echo "PYTHONPATH is set to: $PYTHONPATH"
