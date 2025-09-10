#!/bin/bash
# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Set the project root to two levels above the script directory
PROJECT_ROOT="${SCRIPT_DIR}/../.."

# Echo for debugging
echo "Project root: $PROJECT_ROOT"

# Change to the project root
cd "$PROJECT_ROOT" || { echo "Error: Cannot cd to $PROJECT_ROOT"; exit 1; }

# Check if venv exists and delete it if present
VENV_DIR="venv"
if [ -d "$VENV_DIR" ]; then
    echo "Existing venv found. Deleting..."
    rm -rf "$VENV_DIR"
    if [ $? -ne 0 ]; then
        echo "Error: Failed to delete existing venv"
        exit 1
    fi
    echo "Existing venv deleted."
else
    echo "No existing venv found."
fi

# Create a new venv
echo "Creating new venv..."
python3 -m venv "$VENV_DIR"
if [ $? -ne 0 ]; then
    echo "Error: Failed to create new venv"
    exit 1
fi
echo "New venv created."

# Activate the venv
echo "Activating venv..."
source "$VENV_DIR/bin/activate"
if [ $? -ne 0 ]; then
    echo "Error: Failed to activate venv"
    exit 1
fi
echo "Venv activated."

# Install pip-tools
echo "Installing pip-tools..."
pip install pip-tools
if [ $? -ne 0 ]; then
    echo "Error: Failed to install pip-tools"
    exit 1
fi
echo "pip-tools installed."

# Run pip-compile on src/requirements.in (outputs to src/requirements.txt by default)
echo "Running pip-compile on src/requirements.in..."
pip-compile src/requirements.in
if [ $? -ne 0 ]; then
    echo "Error: pip-compile failed"
    exit 1
fi
echo "pip-compile completed. Generated src/requirements.txt."

# Install requirements from src/requirements.txt
echo "Installing requirements from src/requirements.txt..."
pip install -r src/requirements.txt
if [ $? -ne 0 ]; then
    echo "Error: Failed to install requirements"
    exit 1
fi
echo "Requirements installed successfully."