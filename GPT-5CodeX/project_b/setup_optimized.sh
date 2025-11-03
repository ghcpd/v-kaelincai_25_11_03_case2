#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="${PROJECT_ROOT}/.venv"

if [ ! -d "${VENV_DIR}" ]; then
  python -m venv "${VENV_DIR}"
fi

if [ -d "${VENV_DIR}/Scripts" ]; then
  # Windows virtual environments expose the activation script under Scripts
  source "${VENV_DIR}/Scripts/activate"
else
  source "${VENV_DIR}/bin/activate"
fi

python -m pip install --upgrade pip
pip install -r "${PROJECT_ROOT}/requirements_optimized.txt"
