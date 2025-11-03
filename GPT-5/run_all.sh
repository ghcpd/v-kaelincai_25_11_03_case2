#!/usr/bin/env bash
set -e
( cd project_a && bash run_tests.sh )
( cd project_b && bash run_tests.sh )
python compare.py
echo "Done. See compare_report.md"