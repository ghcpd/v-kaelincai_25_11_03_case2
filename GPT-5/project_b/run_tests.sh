#!/usr/bin/env bash
set -e
bash setup_optimized.sh
python tests/test_optimized.py | tee logs/log_optimized.txt
python src/benchmark.py
echo "Artifacts: logs/results_optimized.json performance/time_optimized.txt"