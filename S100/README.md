# Enhancement Evaluation Workspace

This workspace benchmarks two implementations of a dataset enhancement routine. **Project A** houses the pre-optimization baseline, while **Project B** contains the optimized variant. Both projects process collections of user record dictionaries and emit enriched analytics tailored for downstream reporting and anomaly detection.

## 🧪 Scenario Overview

**Objective.** Improve an existing feature that cleans, deduplicates, and summarizes user records. The enhancement ensures higher runtime efficiency, consistent normalization, and resilient handling of malformed payloads.

**Expected input.**

```json
{
	"records": [
		{"id": "001", "name": "Ada Lovelace", "score": 91.5, "tags": ["engineering", "analysis"]},
		...
	]
}
```

**Expected output.**

```json
{
	"sanitized_records": [...],
	"summary": {
		"total_records": 4,
		"unique_ids": 3,
		"mean_score": 52.83,
		"tag_frequencies": {"engineering": 1, "remote": 2},
		"duplicate_ids": ["001"]
	},
	"errors": [{"index": 1, "error": "name is null"}]
}
```

## 📂 Repository Layout

```
project_a/                 # Baseline implementation
project_b/                 # Optimized implementation
test_data.json             # Shared structured test scenarios (normal, edge, invalid, performance)
run_all.sh                 # Master automation for setup, testing, and comparison
compare_report.md          # Generated side-by-side analysis (populated after tests run)
comparison_summary.json    # Machine-readable comparison summary (overwritten by run_all.sh)
```

Each project exposes the following structure:

```
src/             Core feature implementation
tests/           Automated test harness (pytest)
data/            Copy of shared test vectors
logs/            JSON logs that capture pass/fail metrics
performance/     Timing summaries for baseline vs optimized runs
requirements*.txt
setup*.sh        Environment bootstrapper (creates .venv, installs deps)
run_tests.sh     One-click execution of the entire suite and reporting
```

## 🚀 Quickstart

1. Ensure Python 3.10+ is available. On Windows, run the shell scripts via Git Bash or WSL for POSIX compatibility.
2. Execute the baseline suite:

	 ```bash
	 bash project_a/run_tests.sh
	 ```

3. Execute the optimized suite:

	 ```bash
	 bash project_b/run_tests.sh
	 ```

4. Run the full comparison (this bootstraps both environments, runs tests, and refreshes `compare_report.md` + `comparison_summary.json`):

	 ```bash
	 bash run_all.sh
	 ```

Generated artifacts are written under each project's `logs/` and `performance/` folders, plus repository-level reports.

## ✅ Test Coverage & Metrics

The shared dataset (`test_data.json`) contains five structured scenarios:

| Case | Category | Purpose |
| --- | --- | --- |
| `normal_case` | normal | Confirms canonical enhancements, duplicate resolution, and statistical summaries. |
| `missing_and_invalid` | invalid | Ensures resilient handling of `None`, missing fields, and non-mapping payloads. |
| `non_list_input` | invalid | Verifies graceful failure on type mismatches while preserving batch stability. |
| `malformed_tags` | edge | Validates nested/incorrect tag handling with partial success semantics. |
| `performance_case` | performance | Exercises scalability with deterministic duplicates to contrast algorithmic efficiency. |

Each pytest run logs:

- Accuracy and success rate per category.
- Edge-case pass ratios.
- Runtime aggregates (baseline) and median runtimes + speedup estimates (optimized).
- Detailed per-case traces to aid regression analysis.

### Latest Results (2025-11-03)

| Metric | Project A | Project B | Delta |
| --- | --- | --- | --- |
| Accuracy | 100% | 100% | ±0% |
| Edge-case success | 100% | 100% | ±0% |
| Median runtime (performance case) | 0.000151s | 0.000137s | **↓ 14.49µs** |
| Reported speedup | — | **x1.11** | — |

Artifacts: `project_a/logs/log_original.txt`, `project_b/logs/log_optimized.txt`, and the consolidated `comparison_summary.json` retain the raw numbers for downstream consumption.

## 🛠️ Reproducible Environment

- `project_a/setup.sh` → creates `.venv`, installs `requirements.txt`.
- `project_b/setup_optimized.sh` → creates `.venv`, installs `requirements_optimized.txt`.
- Scripts are idempotent; rerunning reuses the local virtual environment.

## 📘 Next Steps

- Run `bash run_all.sh` to populate fresh metrics before reviewing `compare_report.md`.
- Inspect `comparison_summary.json` for machine-readable deltas suitable for dashboards.
- Update the report templates with experiment notes after each evaluation cycle.

> ℹ️ This documentation will be automatically enriched with live accuracy, edge coverage, and performance numbers once the automated suites are executed.

## ⚠️ Limitations & Pitfalls

- **Duplicate tag semantics.** The enhancement keeps tags from the highest-scoring record when duplicate IDs appear. Downstream systems that expect unioned tags should adjust accordingly.
- **Floating-point rounding.** Statistical metrics (mean score) use double precision and may vary slightly when alternative Python versions or BLAS libraries are used. Tests rely on `pytest.approx` to stay robust.
- **Performance sampling variance.** Speedup calculations derive from repeated runs within the test harness. Extremely constrained environments might reduce the observed margin; rerun the suites in a stable shell (or increase loop counts) for tighter measurements.
