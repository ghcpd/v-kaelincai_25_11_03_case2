"""Automated tests for the optimized enhancement implementation."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, Generator, List

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
LOG_DIR = PROJECT_ROOT / "logs"
PERF_DIR = PROJECT_ROOT / "performance"
DATA_PATH = Path(__file__).resolve().parents[2] / "test_data.json"

if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from optimized_code import enhance_messages  # type: ignore  # noqa: E402  pylint: disable=wrong-import-position


@pytest.fixture(scope="module")
def test_cases() -> List[Dict[str, Any]]:
    with DATA_PATH.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    return data


metrics_state: Dict[str, Any] = {
    "cases": [],
    "started_at": time.perf_counter(),
}


def _compare_outputs(result: Dict[str, Any], expected: Dict[str, Any]) -> None:
    result_stats = dict(result.get("stats", {}))
    processing_time = result_stats.pop("processing_time_ms", None)
    expected_stats = dict(expected.get("stats", {}))

    assert result.get("transformed") == expected.get("transformed"), "Transformed output mismatch"
    assert result_stats == expected_stats, "Statistics mismatch"

    if "error" in expected:
        assert result.get("error") == expected["error"], "Error code mismatch"
    else:
        assert "error" not in result or result.get("error") is None

    # Guardrail: optimized path should return timing metadata.
    assert processing_time is not None and processing_time >= 0.0


TEST_CASES = []
if DATA_PATH.exists():
    with DATA_PATH.open("r", encoding="utf-8") as data_file:
        TEST_CASES = json.load(data_file)


@pytest.mark.parametrize("case", TEST_CASES, ids=[c["name"] for c in TEST_CASES])
def test_enhancement_cases(case: Dict[str, Any]) -> None:
    payload = case.get("input_payload")
    rules_override = case.get("rules_override")
    expected = case.get("expected_output")
    case_type = case.get("case_type", "normal")

    start = time.perf_counter()
    result = enhance_messages(payload, rules_override)
    duration = time.perf_counter() - start

    status = "success"
    message = None

    try:
        _compare_outputs(result, expected)
    except AssertionError as exc:
        status = "failure"
        message = str(exc)
        raise
    finally:
        metrics_state["cases"].append(
            {
                "name": case["name"],
                "case_type": case_type,
                "status": status,
                "duration_s": duration,
                "details": message,
            }
        )


@pytest.fixture(scope="session", autouse=True)
def write_metrics_summary() -> Generator[None, None, None]:
    yield
    total_duration = time.perf_counter() - metrics_state["started_at"]
    cases = metrics_state["cases"]
    total_cases = len(cases)
    successes = sum(1 for entry in cases if entry["status"] == "success")
    edge_cases = sum(1 for entry in cases if entry["case_type"] == "edge")
    edge_successes = sum(
        1 for entry in cases if entry["case_type"] == "edge" and entry["status"] == "success"
    )
    invalid_cases = sum(1 for entry in cases if entry["case_type"] == "invalid")
    invalid_successes = sum(
        1 for entry in cases if entry["case_type"] == "invalid" and entry["status"] == "success"
    )

    accuracy = successes / total_cases if total_cases else 0.0
    edge_rate = edge_successes / edge_cases if edge_cases else 0.0
    invalid_rate = invalid_successes / invalid_cases if invalid_cases else 0.0

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    PERF_DIR.mkdir(parents=True, exist_ok=True)

    log_lines = [
        "Optimized Enhancement Test Report",
        f"Total cases: {total_cases}",
        f"Successful cases: {successes}",
        f"Accuracy: {accuracy:.3f}",
        f"Edge-case success rate: {edge_rate:.3f}",
        f"Invalid-input success rate: {invalid_rate:.3f}",
        "",
    ]

    for entry in cases:
        line = (
            f"[{entry['status'].upper()}] {entry['name']} "
            f"({entry['case_type']}) - {entry['duration_s'] * 1000:.2f} ms"
        )
        if entry["details"]:
            line += f" :: {entry['details']}"
        log_lines.append(line)

    (LOG_DIR / "log_optimized.txt").write_text("\n".join(log_lines), encoding="utf-8")
    (PERF_DIR / "time_optimized.txt").write_text(
        f"Total execution time: {total_duration * 1000:.2f} ms", encoding="utf-8"
    )
