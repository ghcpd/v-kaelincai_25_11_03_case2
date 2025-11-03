#!/usr/bin/env bash
set -e
bash setup.sh
python tests/test_original.py | tee logs/log_original.txt
python src/benchmark.py
echo "Artifacts: logs/results_original.json performance/time_original.txt"