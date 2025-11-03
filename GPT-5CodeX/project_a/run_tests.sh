#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="${PROJECT_ROOT}/.venv"

"${PROJECT_ROOT}/setup.sh"

if [ -d "${VENV_DIR}/Scripts" ]; then
  source "${VENV_DIR}/Scripts/activate"
else
  source "${VENV_DIR}/bin/activate"
fi

pytest "${PROJECT_ROOT}/tests/test_original.py" --disable-warnings -q

echo "\nDetailed log stored at ${PROJECT_ROOT}/logs/log_original.txt"
cat "${PROJECT_ROOT}/logs/log_original.txt"

echo "\nPerformance metrics stored at ${PROJECT_ROOT}/performance/time_original.txt"
cat "${PROJECT_ROOT}/performance/time_original.txt"
