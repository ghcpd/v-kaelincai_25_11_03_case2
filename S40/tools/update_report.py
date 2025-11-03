"""Generate comparison report and summary JSON for the enhancement projects."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Tuple

ROOT = Path(__file__).resolve().parents[1]

PROJECTS = {
    "project_a": {
        "log": ROOT / "project_a" / "logs" / "log_original.txt",
        "perf": ROOT / "project_a" / "performance" / "time_original.txt",
        "label": "Project A",
    },
    "project_b": {
        "log": ROOT / "project_b" / "logs" / "log_optimized.txt",
        "perf": ROOT / "project_b" / "performance" / "time_optimized.txt",
        "label": "Project B",
    },
}


def _parse_log(log_path: Path) -> Dict[str, float]:
    metrics: Dict[str, float] = {
        "total_cases": 0.0,
        "successes": 0.0,
        "accuracy": 0.0,
        "edge_rate": 0.0,
        "invalid_rate": 0.0,
    }
    if not log_path.exists():
        return metrics

    for line in log_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("Total cases:"):
            metrics["total_cases"] = float(line.split(":", 1)[1].strip())
        elif line.startswith("Successful cases:"):
            metrics["successes"] = float(line.split(":", 1)[1].strip())
        elif line.startswith("Accuracy:"):
            metrics["accuracy"] = float(line.split(":", 1)[1].strip())
        elif line.startswith("Edge-case success rate:"):
            metrics["edge_rate"] = float(line.split(":", 1)[1].strip())
        elif line.startswith("Invalid-input success rate:"):
            metrics["invalid_rate"] = float(line.split(":", 1)[1].strip())
    return metrics


def _parse_perf(perf_path: Path) -> float:
    if not perf_path.exists():
        return 0.0
    match = re.search(r"([0-9]+\.?[0-9]*)", perf_path.read_text(encoding="utf-8"))
    if not match:
        return 0.0
    return float(match.group(1))


def gather_metrics() -> Dict[str, Dict[str, float]]:
    collected: Dict[str, Dict[str, float]] = {}
    for key, meta in PROJECTS.items():
        data = _parse_log(meta["log"])
        data["total_time_ms"] = _parse_perf(meta["perf"])
        collected[key] = data
    return collected


def write_summary(collected: Dict[str, Dict[str, float]]) -> None:
    summary_path = ROOT / "comparison_summary.json"
    project_a = collected.get("project_a", {})
    project_b = collected.get("project_b", {})

    delta = {
        "accuracy_delta": project_b.get("accuracy", 0.0) - project_a.get("accuracy", 0.0),
        "edge_rate_delta": project_b.get("edge_rate", 0.0) - project_a.get("edge_rate", 0.0),
        "invalid_rate_delta": project_b.get("invalid_rate", 0.0) - project_a.get("invalid_rate", 0.0),
        "time_savings_ms": project_a.get("total_time_ms", 0.0) - project_b.get("total_time_ms", 0.0),
    }

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "project_a": project_a,
        "project_b": project_b,
        "delta": delta,
    }

    summary_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def render_report(collected: Dict[str, Dict[str, float]]) -> None:
    project_a = collected.get("project_a", {})
    project_b = collected.get("project_b", {})

    def fmt(value: float) -> str:
        return f"{value:.3f}"

    compare_path = ROOT / "compare_report.md"
    content = f"""# Enhancement Evaluation Report

This report compares the baseline (Project A) and optimized (Project B) implementations of the message enhancement pipeline.

## 📊 Summary Metrics

- **Project A Accuracy:** {fmt(project_a.get('accuracy', 0.0))}
- **Project B Accuracy:** {fmt(project_b.get('accuracy', 0.0))}
- **Edge-Case Success (A/B):** {fmt(project_a.get('edge_rate', 0.0))} / {fmt(project_b.get('edge_rate', 0.0))}
- **Invalid-Input Success (A/B):** {fmt(project_a.get('invalid_rate', 0.0))} / {fmt(project_b.get('invalid_rate', 0.0))}
- **Total Execution Time (A/B):** {fmt(project_a.get('total_time_ms', 0.0))} ms / {fmt(project_b.get('total_time_ms', 0.0))} ms
- **Time Savings:** {fmt(project_a.get('total_time_ms', 0.0) - project_b.get('total_time_ms', 0.0))} ms faster

## ✅ Functional Observations

- **Input Format:** Dictionary payload containing `messages` (list/tuple) and optional `rules` overrides.
- **Output Format:** Dictionary with `transformed` messages list plus `stats` metadata and optional `error` code.
- **Enhancement Goals:**
  - Normalise whitespace and casing.
  - Remove configurable punctuation.
  - Expand macro placeholders.
  - Deduplicate transformed messages while preserving order.
  - Track warnings, invalid entries, and deduplication counts.

## ⚙️ Test Scenario Coverage

| Case | Type | Description |
| --- | --- | --- |
| basic_normalization | normal | trims whitespace, expands macros, deduplicates duplicates |
| mixed_types | normal | handles dicts/lists/ints via coercion rules |
| missing_messages | invalid | missing `messages` key triggers graceful error |
| large_dataset | edge | stress-test deduplication and macro expansion |
| invalid_payload_type | invalid | validates payload type checking |

## 🆚 Key Optimizations in Project B

1. **Rule Preparation:** Pre-computed regex patterns, translation tables, and collapse patterns avoid repeated work.
2. **Deduplication:** Uses a hash set to deliver O(1) duplicate checks (vs. O(n) per check in Project A).
3. **Macro Expansion:** Compiles replacement patterns once per run instead of per entry.
4. **Whitespace Handling:** Reuses compiled regex for whitespace collapsing.

## 🪲 Observed Pitfalls & Mitigations

- **Non-string entries:** Converted to JSON or string while recording warnings; `None` entries skipped.
- **Malformed payloads:** Functions return structured error responses instead of raising exceptions.
- **Macro collisions:** Replacements occur sequentially; ensure macros do not nest or overlap unexpectedly.
- **Large inputs:** Optimized deduplication prevents quadratic behaviour in Project B; remain cautious with extremely large macros dictionaries.

## 🚧 Limitations

- Macro expansion is simple string replacement; downstream context-aware substitutions are out of scope.
- Translation removes individual characters globally; advanced punctuation semantics aren't handled.
- Performance metrics rely on in-process timing and may vary slightly per environment.

---

_Report refreshed automatically on {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S %Z')}._
"""

    compare_path.write_text(content, encoding="utf-8")


def main() -> None:
    collected = gather_metrics()
    write_summary(collected)
    render_report(collected)


if __name__ == "__main__":
    main()
