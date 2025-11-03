#!/usr/bin/env python
"""Comparison script generating compare_report.md from project artifacts."""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPORT = ROOT / "compare_report.md"
A_RESULTS = ROOT / "project_a" / "logs" / "results_original.json"
B_RESULTS = ROOT / "project_b" / "logs" / "results_optimized.json"
A_PERF = ROOT / "project_a" / "performance" / "time_original.txt"
B_PERF = ROOT / "project_b" / "performance" / "time_optimized.txt"

missing = [p for p in [A_RESULTS, B_RESULTS, A_PERF, B_PERF] if not p.exists()]
if missing:
    REPORT.write_text(f"Missing artifacts: {', '.join(str(m) for m in missing)}\n", encoding="utf-8")
    raise SystemExit(1)

with A_RESULTS.open("r", encoding="utf-8") as f:
    a_json = json.load(f)
with B_RESULTS.open("r", encoding="utf-8") as f:
    b_json = json.load(f)

key_val_pattern = re.compile(r"^(\w+):\s*([0-9.]+)")

def parse_perf(path):
    data = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = key_val_pattern.match(line)
        if m:
            data[m.group(1)] = float(m.group(2))
    return data

a_perf = parse_perf(A_PERF)
b_perf = parse_perf(B_PERF)

speedup = None
if "avg_time_ms" in a_perf and "avg_time_ms" in b_perf and b_perf["avg_time_ms"] > 0:
    speedup = a_perf["avg_time_ms"] / b_perf["avg_time_ms"]

mem_improvement = None
if "peak_memory_mb" in a_perf and "peak_memory_mb" in b_perf and a_perf["peak_memory_mb"] > 0:
    mem_improvement = a_perf["peak_memory_mb"] - b_perf["peak_memory_mb"]

report_lines = [
    "# Enhancement Comparison Report",
    "",
    "## Summary",
    f"Project A Accuracy: {a_json['summary']['accuracy']}",
    f"Project B Accuracy: {b_json['summary']['accuracy']}",
    f"Edge Success Rate A: {a_json['summary']['edge_success_rate']} | B: {b_json['summary']['edge_success_rate']}",
    f"Invalid Handling Rate A: {a_json['summary']['invalid_handling_rate']} | B: {b_json['summary']['invalid_handling_rate']}",
    "",
    "## Performance",
    f"Project A avg_time_ms: {a_perf.get('avg_time_ms')} | Project B avg_time_ms: {b_perf.get('avg_time_ms')}",
    f"Project A peak_memory_mb: {a_perf.get('peak_memory_mb')} | Project B peak_memory_mb: {b_perf.get('peak_memory_mb')}",
]
if speedup:
    report_lines.append(f"Estimated speedup (A/B): {speedup:.2f}x")
if mem_improvement is not None:
    report_lines.append(f"Memory difference (A - B peak MB): {mem_improvement:.2f}")

report_lines.extend([
    "",
    "## Notes",
    "Optimization uses heap-based Dijkstra with early exit reducing iteration count and improving asymptotic complexity.",
    "Validation adds edge cap to mitigate malformed payloads with extreme fan-out.",
])

REPORT.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
print("compare_report.md generated")
