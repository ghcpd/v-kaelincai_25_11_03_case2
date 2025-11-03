#!/usr/bin/env python
"""Test harness for Project A (pre-optimization).
Reads test_data.json and executes compute_fastest_route, capturing metrics.
Writes structured JSON results for comparison.
"""
import json, time, os, sys
from pathlib import Path
import psutil

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))
try:
    from src.original_code import compute_fastest_route, RouteValidationError, RouteComputationError
except ModuleNotFoundError:
    # fallback if running with modified sys.path
    from original_code import compute_fastest_route, RouteValidationError, RouteComputationError

DATA = ROOT / "data" / "test_data.json"
LOG_DIR = ROOT / "logs"
LOG_DIR.mkdir(exist_ok=True, parents=True)
RESULTS_FILE = LOG_DIR / "results_original.json"

process = psutil.Process(os.getpid())

with DATA.open("r", encoding="utf-8") as f:
    cases = json.load(f)

summary = {"total": 0, "successes": 0, "failures": 0, "edge_successes": 0, "edge_total": 0, "invalid_correct": 0, "invalid_total": 0}
case_results = []

for case in cases:
    cid = case["id"]
    summary["total"] += 1
    payload = case["input"]
    # generator-based performance case builds its graph dynamically when benchmarking, skip structural generation here
    if "generator" in case:
        # minimal nodes to exercise function quickly; real benchmark in benchmark.py
        gen = case["generator"]
        nodes = [f"N{i}" for i in range(min(20, gen["nodes"]))]
        edges = []
        for i in range(len(nodes)-1):
            edges.append({"from": nodes[i], "to": nodes[i+1], "weight": 1})
        payload = {
            "nodes": nodes,
            "edges": edges,
            "source": payload["source"],
            "target": nodes[-1],
            "blocked_nodes": payload.get("blocked_nodes", []),
            "blocked_edges": payload.get("blocked_edges", []),
        }
    expected_path = case.get("expected", {}).get("path")
    expected_cost = case.get("expected", {}).get("cost")
    expected_err = case.get("expected_error")

    t0 = time.perf_counter()
    mem_before = process.memory_info().rss
    status = "unknown"
    error_type = None
    result_obj = None
    try:
        result_obj = compute_fastest_route(payload)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        mem_after = process.memory_info().rss
        status = "success"
        if expected_err:
            status = "unexpected-success"
        else:
            summary["successes"] += 1
            if case["type"] == "edge":
                summary["edge_successes"] += 1
    except (RouteValidationError, RouteComputationError) as e:
        elapsed_ms = (time.perf_counter() - t0) * 1000
        mem_after = process.memory_info().rss
        error_type = e.__class__.__name__
        status = "error"
        summary["failures"] += 1
        if case["type"] == "invalid":
            summary["invalid_total"] += 1
            if expected_err == error_type:
                summary["invalid_correct"] += 1
        if expected_err and expected_err == error_type:
            status = "expected-error"
    finally:
        if case["type"] == "edge":
            summary["edge_total"] += 1
        if case["type"] == "invalid" and expected_err:
            if error_type == expected_err:
                # don't count as general failure in accuracy metrics
                pass

    correctness = None
    if status == "success" and expected_path is not None:
        correctness = (result_obj["path"] == expected_path) and (abs(result_obj["cost"] - expected_cost) < 1e-6)
    elif status == "expected-error":
        correctness = True

    case_results.append({
        "id": cid,
        "status": status,
        "error_type": error_type,
        "elapsed_ms": round(elapsed_ms, 3),
        "memory_diff_kb": round((mem_after - mem_before)/1024, 3),
        "correctness": correctness,
    })

# accuracy excludes invalid cases that are correctly rejected
valid_successes = sum(1 for c in case_results if c["status"] == "success" and c["correctness"])
valid_total = sum(1 for c in case_results if c["status"] in ("success", "unexpected-success"))
accuracy = valid_successes / valid_total if valid_total else 0.0
edge_rate = summary["edge_successes"] / summary["edge_total"] if summary["edge_total"] else 0.0
invalid_handling = summary["invalid_correct"] / summary["invalid_total"] if summary["invalid_total"] else 0.0

output = {
    "summary": {
        "total": summary["total"],
        "accuracy": round(accuracy, 4),
        "edge_success_rate": round(edge_rate, 4),
        "invalid_handling_rate": round(invalid_handling, 4),
        "successes": summary["successes"],
        "failures": summary["failures"],
    },
    "cases": case_results,
}

with RESULTS_FILE.open("w", encoding="utf-8") as f:
    json.dump(output, f, indent=2)

print(json.dumps(output["summary"]))
