#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

if [ -d ".venv" ]; then
  source .venv/bin/activate
fi

export PYTHONPATH="$SCRIPT_DIR/src:${PYTHONPATH:-}"
pytest tests --maxfail=1 --disable-warnings -q

echo "Test execution complete. Detailed metrics are available in logs/log_optimized.txt and performance/time_optimized.txt."
