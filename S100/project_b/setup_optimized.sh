#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"
PYTHON_CMD="${PYTHON:-python}"

if [ ! -d "$VENV_DIR" ]; then
  "$PYTHON_CMD" -m venv "$VENV_DIR"
fi

if [ -f "$VENV_DIR/Scripts/activate" ]; then
  # shellcheck source=/dev/null
  source "$VENV_DIR/Scripts/activate"
else
  # shellcheck source=/dev/null
  source "$VENV_DIR/bin/activate"
fi

pip install --upgrade pip
pip install -r "$SCRIPT_DIR/requirements_optimized.txt"
