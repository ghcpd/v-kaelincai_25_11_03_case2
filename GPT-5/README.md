# Enhancement Evaluation: Route Computation Optimization

## Overview
This workspace evaluates an Enhancement task: improving a naive Dijkstra-based fastest route calculator (Project A) into an optimized heap-based implementation (Project B). Both projects process a payload describing a directed graph with optional blocked nodes/edges and compute the shortest path (if reachable).

## Projects
- **Project A (Pre-Optimization)**: `project_a/src/original_code.py` uses table-based Dijkstra with O(V^2) node selection.
- **Project B (Post-Optimization)**: `project_b/src/optimized_code.py` uses a priority queue (heap) for O((E+V) log V) performance, early exit, and additional validation.

## Input Format (Payload JSON / Python dict)
```
{
  "nodes": ["A", "B", ...],
  "edges": [{"from": "A", "to": "B", "weight": 2.5}, ...],
  "source": "A",
  "target": "Z",
  "blocked_nodes": ["X", ...],
  "blocked_edges": [{"from": "A", "to": "C"}, ...]
}
```

## Output Format
Successful computation:
```
{
  "path": ["A", "B", "Z"],
  "cost": 4.75,
  "visited_nodes": 7,
  "warnings": ["..."],
  "metadata": {
    "algorithm": "dijkstra_table" | "dijkstra_heap",
    "explored": ["A", ...],
    "blocked": ["X", ...]
  }
}
```
Errors raise `RouteValidationError` or `RouteComputationError`.

## Test Data
Shared file `test_data.json` defines 5 scenarios:
1. T1 Normal shortest path with alternative direct but higher-cost edge.
2. T2 Edge case source == target (zero-cost, length 1 path).
3. T3 Edge case unreachable due to blocked node (expect RouteComputationError).
4. T4 Invalid malformed payload missing `nodes` (expect RouteValidationError).
5. T5 Performance large generated graph (200 nodes, 400 edges) used for benchmarking.

Projects duplicate this file under their `data/` directory for isolation.

## Running Tests
### One-click (both projects + comparison)
Use Bash (Git Bash / WSL on Windows):
```
bash run_all.sh
```
Artifacts produced:
- `project_a/logs/results_original.json`
- `project_b/logs/results_optimized.json`
- `project_a/performance/time_original.txt`
- `project_b/performance/time_optimized.txt`
- `compare_report.md`

### Individual Project
```
cd project_a
bash run_tests.sh
cd ../project_b
bash run_tests.sh
```

## Environment Setup
Each project provides a setup script:
- `project_a/setup.sh`
- `project_b/setup_optimized.sh`
Installs minimal dependency: `psutil` for performance and memory metrics.

## Evaluation Metrics
From results JSON:
- `accuracy`: Correct path & cost for valid success cases.
- `edge_success_rate`: Success fraction for edge-category tests.
- `invalid_handling_rate`: Fraction of invalid tests correctly rejected.
Performance files record:
- `avg_time_ms` average iteration runtime over 20 runs for large graph.
- `peak_memory_mb` memory peak during benchmark.

`compare.py` generates comparative speedup and memory delta.

## Potential Pitfalls & Edge Handling
- Malformed edges (non-dict, negative weight) trigger validation error.
- Extreme fan-out mitigated by `_DEF_MAX_EDGES_PER_NODE` in optimized version.
- Blocked nodes/edges removed prior to path computation.
- Unreachable target raises `RouteComputationError`.
- Source == target returns trivial path (warning only).

## Limitations
- No concurrency; algorithms run single-threaded.
- Memory tracking is coarse (RSS only) and may fluctuate due to interpreter internals.
- Large performance test edges are randomly generated; results stable with fixed seed.

## Extending
- Add heuristic (A*) with admissible estimates for further optimization.
- Add optional bi-directional search for sparse graphs.
- Introduce coverage measurement via `coverage.py` in requirements.

## License
Generated experimental evaluation code; adapt freely.
