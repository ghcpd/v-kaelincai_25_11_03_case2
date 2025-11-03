import json
import math
import statistics
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List

import pytest

from project_a.src.original_code import enhance_records as baseline_enhance
from project_b.src.optimized_code import enhance_records

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = PROJECT_ROOT.parent
TEST_DATA_FILE = WORKSPACE_ROOT / "test_data.json"
LOG_FILE = PROJECT_ROOT / "logs" / "log_optimized.txt"
PERF_FILE = PROJECT_ROOT / "performance" / "time_optimized.txt"


def _load_cases() -> List[Dict[str, Any]]:
    with TEST_DATA_FILE.open("r", encoding="utf-8") as fh:
        payload = json.load(fh)
    return payload["cases"]


def _materialize_input(case: Dict[str, Any]) -> Any:
    payload = case["input"]
    if case["input_type"] == "records":
        return payload["records"]
    if case["input_type"] == "raw":
        return payload
    if case["input_type"] == "generated":
        unique_ids = int(payload["unique_ids"])
        duplicates = int(payload["duplicates_per_id"])
        base_score = float(payload.get("base_score", 0.0))
        generated: List[Dict[str, Any]] = []
        for idx in range(unique_ids):
            for dup in range(duplicates):
                generated.append(
                    {
                        "id": f"stress_{idx}",
                        "name": f"Stress User {idx}-{dup}",
                        "score": base_score + idx * 10 + dup,
                        "tags": [
                            "stress",
                            f"group_{idx % 3}",
                            f"tag_{dup}",
                        ],
                    }
                )
        return generated
    raise ValueError(f"Unsupported input type: {case['input_type']}")


def _normalize_errors(errors: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    normalized = []
    for err in errors:
        normalized.append({"index": err.get("index"), "error": err.get("error")})
    return sorted(normalized, key=lambda item: (item["index"], item["error"]))


METRICS: List[Dict[str, Any]] = []
BASELINE_TIMINGS: List[float] = []
OPT_TIMINGS: List[float] = []


@pytest.mark.parametrize("case", _load_cases(), ids=lambda c: c["name"])
def test_enhance_records(case: Dict[str, Any]) -> None:
    test_input = _materialize_input(case)

    baseline_start = time.perf_counter()
    baseline_result = baseline_enhance(test_input)
    baseline_elapsed = time.perf_counter() - baseline_start

    start = time.perf_counter()
    result = enhance_records(test_input)
    elapsed = time.perf_counter() - start

    if case["category"] == "performance":
        baseline_times = [baseline_elapsed]
        optimized_times = [elapsed]
        for _ in range(9):  # total 10 iterations for stability
            b_start = time.perf_counter()
            baseline_result = baseline_enhance(test_input)
            baseline_times.append(time.perf_counter() - b_start)

            o_start = time.perf_counter()
            result = enhance_records(test_input)
            optimized_times.append(time.perf_counter() - o_start)

        baseline_elapsed = statistics.mean(baseline_times)
        elapsed = statistics.mean(optimized_times)

    expected = case["expected"]

    sanitized_count = len(result["sanitized_records"])
    assert sanitized_count == expected["sanitized_count"]

    summary = result["summary"]
    expected_summary = expected["summary"]

    assert summary["total_records"] == expected_summary["total_records"]
    assert summary["unique_ids"] == expected_summary["unique_ids"]

    expected_mean = expected_summary["mean_score"]
    if isinstance(expected_mean, str) and expected_mean.lower() == "nan":
        assert math.isnan(summary["mean_score"])
    else:
        assert summary["mean_score"] == pytest.approx(expected_mean)

    assert summary["tag_frequencies"] == expected_summary["tag_frequencies"]
    assert summary["duplicate_ids"] == expected_summary["duplicate_ids"]

    normalized_errors = _normalize_errors(result["errors"])
    if "errors" in expected:
        assert normalized_errors == _normalize_errors(expected["errors"])
    if "errors_count" in expected:
        assert len(normalized_errors) == expected["errors_count"]

    # Consistency with baseline output for correctness.
    assert summary == baseline_result["summary"]
    assert len(result["sanitized_records"]) == len(baseline_result["sanitized_records"])

    if case["category"] == "performance":
        BASELINE_TIMINGS.append(baseline_elapsed)
        OPT_TIMINGS.append(elapsed)

    METRICS.append(
        {
            "name": case["name"],
            "category": case["category"],
            "elapsed": elapsed,
            "baseline_elapsed": baseline_elapsed,
            "passed": True,
            "error_count": len(normalized_errors),
        }
    )


@pytest.fixture(scope="module", autouse=True)
def _write_metrics_fixture():
    yield

    (PROJECT_ROOT / "logs").mkdir(exist_ok=True)
    (PROJECT_ROOT / "performance").mkdir(exist_ok=True)

    total_cases = len(METRICS)
    accuracy = sum(1 for metric in METRICS if metric["passed"]) / total_cases if total_cases else 0.0
    edge_cases = [m for m in METRICS if m["category"] in {"edge", "performance", "invalid"}]
    edge_success = (
        sum(1 for metric in edge_cases if metric["passed"]) / len(edge_cases)
        if edge_cases
        else 0.0
    )

    baseline_median = statistics.median(BASELINE_TIMINGS) if BASELINE_TIMINGS else None
    optimized_median = statistics.median(OPT_TIMINGS) if OPT_TIMINGS else None
    speedup = None
    if baseline_median is not None and optimized_median and optimized_median > 0:
        speedup = baseline_median / optimized_median
        if speedup <= 1.0:
            raise AssertionError(
                "Optimized implementation failed to outperform baseline in median runtime"
            )

    LOG_FILE.write_text(
        json.dumps(
            {
                "total_cases": total_cases,
                "accuracy": accuracy,
                "edge_success_rate": edge_success,
                "speedup": speedup,
                "metrics": METRICS,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    PERF_FILE.write_text(
        json.dumps(
            {
                "performance_cases": len(OPT_TIMINGS),
                    "baseline_median_runtime_seconds": baseline_median,
                    "optimized_median_runtime_seconds": optimized_median,
                "estimated_speedup": speedup,
                "timestamp": time.time(),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
