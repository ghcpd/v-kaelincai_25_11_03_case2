#!/bin/bash
# Master script to run all tests and generate comparison report

echo "=========================================="
echo "Enhancement Evaluation - Complete Test Suite"
echo "=========================================="
echo ""

# Create results directory
mkdir -p results

echo "Step 1: Running Project A (Original Implementation) Tests"
echo "------------------------------------------"
cd project_a
python tests/test_original.py > ../results/output_original.txt 2>&1
cd ..
echo "✓ Project A tests complete"
echo ""

echo "Step 2: Running Project B (Optimized Implementation) Tests"
echo "------------------------------------------"
cd project_b
python tests/test_optimized.py > ../results/output_optimized.txt 2>&1
cd ..
echo "✓ Project B tests complete"
echo ""

echo "Step 3: Generating Comparison Report"
echo "------------------------------------------"
python generate_comparison.py
echo "✓ Comparison report generated"
echo ""

echo "=========================================="
echo "ALL TESTS COMPLETE"
echo "=========================================="
echo ""
echo "Results Summary:"
echo "  - Original test output: results/output_original.txt"
echo "  - Optimized test output: results/output_optimized.txt"
echo "  - Original logs: project_a/logs/"
echo "  - Optimized logs: project_b/logs/"
echo "  - Performance data: project_a/performance/ and project_b/performance/"
echo "  - Comparison report: compare_report.md (updated)"
echo ""
echo "View the comparison report:"
echo "  cat compare_report.md"
echo ""
