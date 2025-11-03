#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="$SCRIPT_DIR/logs"
export SCRIPT_DIR

bash "$SCRIPT_DIR/setup_optimized.sh"

if [ -f "$SCRIPT_DIR/.venv/Scripts/activate" ]; then
  # shellcheck source=/dev/null
  source "$SCRIPT_DIR/.venv/Scripts/activate"
else
  # shellcheck source=/dev/null
  source "$SCRIPT_DIR/.venv/bin/activate"
fi

mkdir -p "$LOG_DIR" "$SCRIPT_DIR/performance"
pytest --disable-warnings -q "$SCRIPT_DIR/tests" | tee "$LOG_DIR/test_run.txt"

python - <<'PYCODE'
import json
import os
from pathlib import Path

project_root = Path(os.environ["SCRIPT_DIR"])
log_file = project_root / "logs" / "log_optimized.txt"
if log_file.exists():
    payload = json.loads(log_file.read_text())
    speedup = payload.get("speedup")
    speedup_msg = f"; Speedup x{speedup:.2f}" if speedup else ""
    summary_line = (
        f"Accuracy: {payload['accuracy']:.2%}; "
        f"Edge success: {payload['edge_success_rate']:.2%}" + speedup_msg
    )
    print(summary_line)
else:
    print("log_optimized.txt missing; ensure tests executed correctly.")
PYCODE
