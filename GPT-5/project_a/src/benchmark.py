#!/usr/bin/env python
"""Benchmark script for the pre-optimization implementation.
Generates the large performance test graph and runs multiple iterations
of compute_fastest_route to record timing and memory usage.
"""
import json, os, random, time
import psutil
from pathlib import Path
from original_code import compute_fastest_route, RouteValidationError, RouteComputationError

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "test_data.json"
OUTPUT = ROOT / "performance" / "time_original.txt"
OUTPUT.parent.mkdir(exist_ok=True, parents=True)

def build_large_case(spec):
    nodes = spec["generator"]["nodes"]
    edge_target = spec["generator"]["edges"]
    seed = spec["generator"]["seed"]
    random.seed(seed)
    node_names = [f"N{i}" for i in range(nodes)]
    edges = []
    # ensure connectivity by chain
    for i in range(nodes - 1):
        edges.append({"from": node_names[i], "to": node_names[i+1], "weight": random.randint(1, 10)})
    # add random extra edges
    while len(edges) < edge_target:
        a, b = random.sample(node_names, 2)
        edges.append({"from": a, "to": b, "weight": random.uniform(1, 10)})
    payload = {
        "nodes": node_names,
        "edges": edges,
        "source": spec["input"]["source"],
        "target": spec["input"]["target"],
        "blocked_nodes": spec["input"]["blocked_nodes"],
        "blocked_edges": spec["input"]["blocked_edges"],
    }
    return payload

with DATA.open("r", encoding="utf-8") as f:
    cases = json.load(f)
perf_case = next(c for c in cases if c["id"] == "T5")
large_payload = build_large_case(perf_case)

iterations = 20
process = psutil.Process(os.getpid())
start_mem = process.memory_info().rss
max_mem = start_mem
start_time = time.perf_counter()
failures = 0
for _ in range(iterations):
    try:
        result = compute_fastest_route(large_payload)
    except (RouteValidationError, RouteComputationError):
        failures += 1
    current_mem = process.memory_info().rss
    if current_mem > max_mem:
        max_mem = current_mem
end_time = time.perf_counter()

total_time = end_time - start_time
avg_ms = (total_time / iterations) * 1000

with OUTPUT.open("w", encoding="utf-8") as out:
    out.write(f"iterations: {iterations}\n")
    out.write(f"total_time_seconds: {total_time:.6f}\n")
    out.write(f"avg_time_ms: {avg_ms:.3f}\n")
    out.write(f"start_memory_mb: {start_mem / (1024*1024):.2f}\n")
    out.write(f"peak_memory_mb: {max_mem / (1024*1024):.2f}\n")
    out.write(f"failures: {failures}\n")
