from __future__ import annotations

import importlib
import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

PROJECT_DIR = Path(__file__).resolve().parents[1]
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import pytest

optimized_module = importlib.import_module("src.optimized_code")
compute_fastest_route = optimized_module.compute_fastest_route
RouteValidationError = optimized_module.RouteValidationError
RouteComputationError = optimized_module.RouteComputationError

DATA_PATH = PROJECT_DIR / "data" / "test_data.json"
LOG_PATH = PROJECT_DIR / "logs" / "log_optimized.txt"
JSON_METRICS_PATH = PROJECT_DIR / "logs" / "metrics_optimized.json"
PERF_PATH = PROJECT_DIR / "performance" / "time_optimized.txt"
PERF_JSON_PATH = PROJECT_DIR / "performance" / "performance_optimized.json"

TEST_CASES: List[Dict[str, Any]] = json.loads(DATA_PATH.read_text(encoding="utf-8"))
CASE_RESULTS: List[Dict[str, Any]] = []

_EXCEPTION_MAP = {
    "RouteValidationError": RouteValidationError,
    "RouteComputationError": RouteComputationError,
}


def _resolve_exception(name: str) -> type[Exception]:
    try:
        return _EXCEPTION_MAP[name]
    except KeyError as exc:
        raise AssertionError(f"Unsupported expected error '{name}'.") from exc


def _assert_success(case: Dict[str, Any], output: Dict[str, Any]) -> None:
    expected = case["expected"]
    assert output["path"] == expected["path"], (
        f"Path mismatch for case {case['id']}: {output['path']} != {expected['path']}"
    )
    assert math.isclose(output["cost"], expected["cost"], rel_tol=1e-6, abs_tol=1e-6), (
        f"Cost mismatch for case {case['id']}: {output['cost']} != {expected['cost']}"
    )
    visited_bounds = expected["visited_nodes"]
    assert visited_bounds["min"] <= output["visited_nodes"], (
        "Visited node count below expected minimum for "
        f"case {case['id']}: {output['visited_nodes']} < {visited_bounds['min']}"
    )
    assert output["visited_nodes"] <= visited_bounds["max"], (
        "Visited node count above expected maximum for "
        f"case {case['id']}: {output['visited_nodes']} > {visited_bounds['max']}"
    )
    assert sorted(output.get("warnings", [])) == sorted(expected.get("warnings", [])), (
        f"Warnings mismatch for case {case['id']}: {output.get('warnings', [])}"
    )
    metadata = output.get("metadata", {})
    assert metadata.get("algorithm") == "dijkstra_heap", (
        f"Algorithm metadata unexpected for case {case['id']}: {metadata.get('algorithm')}"
    )


@pytest.mark.parametrize("case", TEST_CASES, ids=lambda x: x["id"])
def test_fastest_route(case: Dict[str, Any]) -> None:
    start = time.perf_counter()
    success = False
    failure_reason = None
    outcome: Optional[Dict[str, Any]] = None

    try:
        result = compute_fastest_route(case["payload"])
        if case.get("expect_error"):
            failure_reason = (
                f"Expected {case['expected_error']} but computation succeeded with {result}"
            )
            pytest.fail(failure_reason)
        _assert_success(case, result)
        outcome = {
            "path": result["path"],
            "cost": result["cost"],
            "visited_nodes": result["visited_nodes"],
            "warnings": result.get("warnings", []),
        }
        success = True
    except Exception as exc:  # noqa: BLE001
        if case.get("expect_error"):
            expected_exc = _resolve_exception(case["expected_error"])
            if isinstance(exc, expected_exc):
                success = True
            else:
                failure_reason = (
                    f"Expected {expected_exc.__name__} but observed {type(exc).__name__}: {exc}"
                )
                pytest.fail(failure_reason)
        else:
            failure_reason = f"Unexpected exception: {type(exc).__name__}: {exc}"
            pytest.fail(failure_reason)
    finally:
        duration_ms = (time.perf_counter() - start) * 1000
        CASE_RESULTS.append(
            {
                "id": case["id"],
                "category": case["category"],
                "success": success,
                "duration_ms": duration_ms,
                "details": outcome,
                "failure_reason": failure_reason,
            }
        )


def teardown_module(module: Any) -> None:
    if not CASE_RESULTS:
        return

    PROJECT_DIR.mkdir(parents=True, exist_ok=True)
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    PERF_PATH.parent.mkdir(parents=True, exist_ok=True)

    total_cases = len(CASE_RESULTS)
    successful_cases = sum(1 for result in CASE_RESULTS if result["success"])
    accuracy = successful_cases / total_cases

    category_totals: Dict[str, Dict[str, float]] = {}
    for result in CASE_RESULTS:
        bucket = category_totals.setdefault(result["category"], {"total": 0, "success": 0})
        bucket["total"] += 1
        if result["success"]:
            bucket["success"] += 1

    avg_duration = sum(item["duration_ms"] for item in CASE_RESULTS) / total_cases

    log_lines = [
        "Test Execution Summary (Project B)",
        "==================================",
        f"Total cases: {total_cases}",
        f"Successful: {successful_cases}",
        f"Accuracy: {accuracy:.2%}",
        f"Average duration (ms): {avg_duration:.3f}",
        "",
        "Per-category success rates:",
    ]

    for category, stats in sorted(category_totals.items()):
        success_rate = stats["success"] / stats["total"]
        log_lines.append(
            f"  - {category}: {stats['success']} / {stats['total']} ({success_rate:.2%})"
        )

    log_lines.append("")
    log_lines.append("Detailed case outcomes:")
    for result in CASE_RESULTS:
        line = f"  * {result['id']}: {'PASS' if result['success'] else 'FAIL'}"
        if result["failure_reason"]:
            line += f" | {result['failure_reason']}"
        else:
            line += f" | duration_ms={result['duration_ms']:.3f}"
        log_lines.append(line)

    LOG_PATH.write_text("\n".join(log_lines), encoding="utf-8")

    summary_payload: Dict[str, Any] = {
        "project": "project_b",
        "accuracy": accuracy,
        "total_cases": total_cases,
        "successful_cases": successful_cases,
        "average_duration_ms": avg_duration,
        "category_breakdown": {
            key: {
                "total": value["total"],
                "success": value["success"],
                "success_rate": value["success"] / value["total"],
            }
            for key, value in category_totals.items()
        },
        "cases": CASE_RESULTS,
    }
    JSON_METRICS_PATH.write_text(json.dumps(summary_payload, indent=2), encoding="utf-8")

    performance_payload: Dict[str, Any] = {
        "project": "project_b",
        "total_runtime_ms": sum(item["duration_ms"] for item in CASE_RESULTS),
        "average_runtime_ms": avg_duration,
        "max_runtime_ms": max(item["duration_ms"] for item in CASE_RESULTS),
        "min_runtime_ms": min(item["duration_ms"] for item in CASE_RESULTS),
    }
    serialized_performance = json.dumps(performance_payload, indent=2)
    PERF_PATH.write_text(serialized_performance, encoding="utf-8")
    PERF_JSON_PATH.write_text(serialized_performance, encoding="utf-8")
