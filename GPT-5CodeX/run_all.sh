#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

bash "${ROOT_DIR}/project_a/run_tests.sh"
bash "${ROOT_DIR}/project_b/run_tests.sh"

if command -v python >/dev/null 2>&1; then
  python "${ROOT_DIR}/scripts/generate_report.py"
else
  echo "Python interpreter not found; skipping comparison report generation." >&2
  exit 1
fi

echo "\nCombined comparison written to ${ROOT_DIR}/compare_report.md"
