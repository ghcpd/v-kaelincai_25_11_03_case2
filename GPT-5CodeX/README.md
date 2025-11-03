# Enhancement Evaluation Harness

This workspace compares two implementations of a constrained shortest-path enhancement task:

- **Project A** contains the baseline table-scanning Dijkstra routine (`project_a/src/original_code.py`).
- **Project B** contains the optimized heap-driven algorithm (`project_b/src/optimized_code.py`).

Both projects ingest the same payload schema (graph nodes, weighted edges, and block lists) and return a structured dictionary describing the chosen route. The shared goal is to compute the fastest route while handling malformed inputs, blocked infrastructure, and degenerate source/target requests.

## Test Scenario

- **Ability under test:** Enhancing a path-finding feature by improving performance and hardening validation.
- **Input format:** JSON object with `nodes`, `edges`, `source`, `target`, `blocked_nodes`, and `blocked_edges` fields (see `test_data.json`).
- **Output format:** Dictionary with `path`, `cost`, `visited_nodes`, `warnings`, and `metadata` (algorithm identifier plus trace data).

## Test Data

Structured cases live in `test_data.json` and are copied into each project's `data/` directory. Coverage includes:

- Normal route calculation on modest graphs.
- Edge cases with identical source/target and blocked infrastructure.
- Stress scenario on a dense cyclic graph.
- Invalid payloads (bad edge types, unreachable targets) to assert validation and computation errors.

Expected outputs and error types are encoded alongside each case for automation.

## Environment Setup

Each project ships a `setup*.sh` script that provisions a virtual environment and installs dependencies from `requirements*.txt` (currently `pytest`). The scripts auto-detect Windows virtual-environment layouts (`Scripts` vs. `bin`).

1. Ensure Bash is available (Git Bash on Windows or any POSIX shell).
2. Run `project_a/setup.sh` or `project_b/setup_optimized.sh` before executing tests, or let the test runners call them automatically.

## Running Tests

- Baseline: `bash project_a/run_tests.sh`
- Optimized: `bash project_b/run_tests.sh`
- Full comparison (both projects + report): `bash run_all.sh`

Each runner executes pytest, writes human-readable logs under `logs/`, performance summaries under `performance/`, and prints the latest summary to the console. The master script generates/refreshes `compare_report.md` via `scripts/generate_report.py`.

## Outputs and Metrics

- `logs/` contain textual run summaries and JSON metrics (`metrics_*.json`).
- `performance/` store JSON-formatted runtime aggregates (`time_*.txt`).
- `compare_report.md` consolidates accuracy, runtime, and optimization insights across projects.
- `README.md` (this file) and in-code comments document edge cases and design rationale.

## Limitations & Notes

- Performance figures derive from in-process timing (`time.perf_counter`); they track relative changes but are susceptible to environmental noise.
- The payload validator assumes all node identifiers are case-sensitive strings and does not coerce other types.
- The optimized implementation stops once the target is dequeued, which yields faster exits on dense graphs but still explores necessary nodes to guarantee correctness.
- The harness relies on pytest; additional test frameworks can be layered by extending the existing scripts.
