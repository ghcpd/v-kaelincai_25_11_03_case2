import json
import math
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List

import pytest

from project_a.src.original_code import enhance_records


PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = PROJECT_ROOT.parent
TEST_DATA_FILE = WORKSPACE_ROOT / "test_data.json"
LOG_FILE = PROJECT_ROOT / "logs" / "log_original.txt"
PERF_FILE = PROJECT_ROOT / "performance" / "time_original.txt"


def _load_cases() -> List[Dict[str, Any]]:
    with TEST_DATA_FILE.open("r", encoding="utf-8") as fh:
        payload = json.load(fh)
    return payload["cases"]


def _materialize_input(case: Dict[str, Any]) -> Any:
    input_type = case["input_type"]
    payload = case["input"]

    if input_type == "records":
        return payload["records"]
    if input_type == "raw":
        return payload
    if input_type == "generated":
        generated: List[Dict[str, Any]] = []
        unique_ids = int(payload["unique_ids"])
        duplicates_per_id = int(payload["duplicates_per_id"])
        base_score = float(payload.get("base_score", 0.0))
        for idx in range(unique_ids):
            for dup in range(duplicates_per_id):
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

    raise ValueError(f"Unsupported input_type: {input_type}")


def _compare_tag_frequencies(result_freq: Dict[str, int], expected_freq: Dict[str, int]) -> bool:
    return result_freq == expected_freq


def _normalize_errors(errors: Iterable[Dict[str, Any]]) -> List[Dict[str, Any]]:
    normalized = []
    for err in errors:
        normalized.append({"index": err.get("index"), "error": err.get("error")})
    return sorted(normalized, key=lambda item: (item["index"], item["error"]))


METRICS: List[Dict[str, Any]] = []


@pytest.mark.parametrize("case", _load_cases(), ids=lambda c: c["name"])
def test_enhance_records(case: Dict[str, Any]) -> None:
    test_input = _materialize_input(case)

    start = time.perf_counter()
    result = enhance_records(test_input)
    elapsed = time.perf_counter() - start

    expected = case["expected"]

    sanitized_records = result["sanitized_records"]
    sanitized_count = len(sanitized_records)
    expected_count = expected["sanitized_count"]

    summary = result["summary"]
    expected_summary = expected["summary"]

    errors = _normalize_errors(result["errors"])

    # Core assertions for correctness.
    assert sanitized_count == expected_count
    assert summary["total_records"] == expected_summary["total_records"]
    assert summary["unique_ids"] == expected_summary["unique_ids"]

    expected_mean = expected_summary["mean_score"]
    if isinstance(expected_mean, str) and expected_mean.lower() == "nan":
        assert math.isnan(summary["mean_score"])
    else:
        assert summary["mean_score"] == pytest.approx(expected_mean)

    assert _compare_tag_frequencies(summary["tag_frequencies"], expected_summary["tag_frequencies"])
    assert set(summary["duplicate_ids"]) == set(expected_summary["duplicate_ids"])

    if "errors" in expected:
        assert _normalize_errors(result["errors"]) == _normalize_errors(expected["errors"])
    if "errors_count" in expected:
        assert len(errors) == expected["errors_count"]

    METRICS.append(
        {
            "name": case["name"],
            "category": case["category"],
            "elapsed": elapsed,
            "passed": True,
            "error_count": len(errors),
        }
    )


@pytest.fixture(scope="module", autouse=True)
def _write_metrics_fixture():
    yield

    PROJECT_ROOT.mkdir(parents=True, exist_ok=True)
    (PROJECT_ROOT / "logs").mkdir(exist_ok=True)
    (PROJECT_ROOT / "performance").mkdir(exist_ok=True)

    total_cases = len(METRICS)
    passed_cases = sum(1 for metric in METRICS if metric["passed"])
    normal_cases = [m for m in METRICS if m["category"] == "normal"]
    edge_cases = [m for m in METRICS if m["category"] in {"edge", "performance", "invalid"}]
    performance_cases = [m for m in METRICS if m["category"] == "performance"]

    accuracy = passed_cases / total_cases if total_cases else 0.0
    edge_success = (
        sum(1 for metric in edge_cases if metric["passed"]) / len(edge_cases)
        if edge_cases
        else 0.0
    )
    perf_time = sum(metric["elapsed"] for metric in performance_cases)

    log_payload = {
        "total_cases": total_cases,
        "passed_cases": passed_cases,
        "accuracy": accuracy,
        "edge_success_rate": edge_success,
        "metrics": METRICS,
    }

    LOG_FILE.parent.mkdir(exist_ok=True)
    with LOG_FILE.open("w", encoding="utf-8") as fh:
        fh.write(json.dumps(log_payload, indent=2))

    PERF_FILE.parent.mkdir(exist_ok=True)
    with PERF_FILE.open("w", encoding="utf-8") as fh:
        fh.write(
            json.dumps(
                {
                    "performance_cases": len(performance_cases),
                    "aggregate_runtime_seconds": perf_time,
                    "timestamp": time.time(),
                },
                indent=2,
            )
        )
