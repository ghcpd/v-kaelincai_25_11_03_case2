# Master script to run all tests and generate comparison report (PowerShell)

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Enhancement Evaluation - Complete Test Suite" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Create results directory
New-Item -ItemType Directory -Force -Path "results" | Out-Null

Write-Host "Step 1: Running Project A (Original Implementation) Tests" -ForegroundColor Yellow
Write-Host "------------------------------------------"
Set-Location project_a
python tests/test_original.py > ../results/output_original.txt 2>&1
Set-Location ..
Write-Host "✓ Project A tests complete" -ForegroundColor Green
Write-Host ""

Write-Host "Step 2: Running Project B (Optimized Implementation) Tests" -ForegroundColor Yellow
Write-Host "------------------------------------------"
Set-Location project_b
python tests/test_optimized.py > ../results/output_optimized.txt 2>&1
Set-Location ..
Write-Host "✓ Project B tests complete" -ForegroundColor Green
Write-Host ""

Write-Host "Step 3: Generating Comparison Report" -ForegroundColor Yellow
Write-Host "------------------------------------------"
python generate_comparison.py
Write-Host "✓ Comparison report generated" -ForegroundColor Green
Write-Host ""

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "ALL TESTS COMPLETE" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Results Summary:" -ForegroundColor White
Write-Host "  - Original test output: results/output_original.txt"
Write-Host "  - Optimized test output: results/output_optimized.txt"
Write-Host "  - Original logs: project_a/logs/"
Write-Host "  - Optimized logs: project_b/logs/"
Write-Host "  - Performance data: project_a/performance/ and project_b/performance/"
Write-Host "  - Comparison report: compare_report.md (updated)"
Write-Host ""
Write-Host "View the comparison report:"
Write-Host "  Get-Content compare_report.md"
Write-Host ""
