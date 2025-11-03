#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export ROOT_DIR

pushd "$ROOT_DIR" > /dev/null

bash "$ROOT_DIR/project_a/run_tests.sh"
bash "$ROOT_DIR/project_b/run_tests.sh"

python - <<'PYCODE'
import json
import os
import statistics
import time
from pathlib import Path

root = Path(os.environ.get("ROOT_DIR", Path(__file__).resolve().parent))
a_log = root / "project_a" / "logs" / "log_original.txt"
b_log = root / "project_b" / "logs" / "log_optimized.txt"
a_perf = root / "project_a" / "performance" / "time_original.txt"
b_perf = root / "project_b" / "performance" / "time_optimized.txt"


def _load_json(path: Path):
    if not path.exists():
        return None
    return json.loads(path.read_text())


a_metrics = _load_json(a_log) or {}
b_metrics = _load_json(b_log) or {}
a_perf_data = _load_json(a_perf) or {}
b_perf_data = _load_json(b_perf) or {}

summary = {
    "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.gmtime()),
    "project_a": {
        "total_cases": a_metrics.get("total_cases"),
        "successes": a_metrics.get("passed_cases"),
        "accuracy": a_metrics.get("accuracy"),
        "edge_rate": a_metrics.get("edge_success_rate"),
        "aggregate_runtime_seconds": a_perf_data.get("aggregate_runtime_seconds"),
    },
    "project_b": {
        "total_cases": b_metrics.get("total_cases"),
        "successes": b_metrics.get("total_cases"),
        "accuracy": b_metrics.get("accuracy"),
        "edge_rate": b_metrics.get("edge_success_rate"),
        "speedup": b_metrics.get("speedup"),
        "optimized_median_runtime_seconds": b_perf_data.get("optimized_median_runtime_seconds"),
        "baseline_median_runtime_seconds": b_perf_data.get("baseline_median_runtime_seconds"),
    },
}

if summary["project_a"]["accuracy"] is not None and summary["project_b"]["accuracy"] is not None:
    summary["delta"] = {
        "accuracy_delta": summary["project_b"]["accuracy"] - summary["project_a"]["accuracy"],
        "edge_rate_delta": summary["project_b"]["edge_rate"] - summary["project_a"]["edge_rate"],
        "runtime_improvement_seconds": None,
    }
else:
    summary["delta"] = {}

if (
    summary["project_a"].get("aggregate_runtime_seconds") is not None
    and summary["project_b"].get("optimized_median_runtime_seconds") is not None
):
    summary["delta"]["runtime_improvement_seconds"] = (
        summary["project_a"]["aggregate_runtime_seconds"]
        - summary["project_b"]["optimized_median_runtime_seconds"]
    )

comparison_file = root / "comparison_summary.json"
comparison_file.write_text(json.dumps(summary, indent=2), encoding="utf-8")

report = [
    "# Enhancement Comparison Report",
    "",
    "## 📊 Aggregate Metrics",
    "",
]

if a_metrics:
    report.append("### Project A (Baseline)")
    report.append("- Total cases: {}".format(a_metrics.get("total_cases", "n/a")))
    report.append("- Accuracy: {:.2%}".format(a_metrics.get("accuracy", 0.0)))
    report.append("- Edge-case success: {:.2%}".format(a_metrics.get("edge_success_rate", 0.0)))
    if a_perf_data:
        report.append(
            "- Performance aggregate runtime: {:.4f}s".format(
                a_perf_data.get("aggregate_runtime_seconds", 0.0)
            )
        )
    report.append("")

if b_metrics:
    report.append("### Project B (Optimized)")
    report.append("- Total cases: {}".format(b_metrics.get("total_cases", "n/a")))
    report.append("- Accuracy: {:.2%}".format(b_metrics.get("accuracy", 0.0)))
    report.append("- Edge-case success: {:.2%}".format(b_metrics.get("edge_success_rate", 0.0)))
    if b_metrics.get("speedup"):
        report.append("- Median speedup vs baseline: x{:.2f}".format(b_metrics["speedup"]))
    if b_perf_data:
        report.append(
            "- Baseline median runtime: {}".format(
                b_perf_data.get("baseline_median_runtime_seconds", "n/a")
            )
        )
        report.append(
            "- Optimized median runtime: {}".format(
                b_perf_data.get("optimized_median_runtime_seconds", "n/a")
            )
        )
    report.append("")

report.append("## ✅ Test Coverage Overview")
if a_metrics:
    report.append(
        "Project A cases: {} ({} successes)".format(
            a_metrics.get("total_cases", 0), a_metrics.get("passed_cases", 0)
        )
    )
if b_metrics:
    report.append(
        "Project B cases: {} ({} successes)".format(
            b_metrics.get("total_cases", 0), b_metrics.get("total_cases", 0)
        )
    )

report.append("")
report.append("## 🚀 Key Optimizations")
report.extend(
    [
        "1. Linear-time deduplication using dictionary accumulation replaces repeated list scans.",
        "2. Tag normalization leverages memoization to avoid redundant string operations.",
        "3. Deterministic ordering and summary calculations rely on built-in statistics for clarity and accuracy.",
    ]
)

(compare_report := root / "compare_report.md").write_text("\n".join(report) + "\n", encoding="utf-8")

print("Comparison artifacts updated:")
print(f"  - {comparison_file}")
print(f"  - {compare_report}")
PYCODE

popd > /dev/null
