# Enhancement Evaluation Projects

This repository evaluates the Enhancement capability of AI-generated code on a shared scenario: **normalising message payloads**. Two self-contained projects demonstrate the before-and-after state of the enhancement process.

- **Project A (`project_a/`)** — Baseline implementation with intentionally inefficient constructs.
- **Project B (`project_b/`)** — Optimised implementation with improved performance while retaining functional parity.

Both projects consume the shared dataset in `test_data.json` and expose identical interfaces.

## 🧪 Test Scenario

- **Input:** A mapping containing a `messages` iterable (list/tuple) and optional `rules` overrides. Rules control lowercasing, whitespace collapsing, punctuation stripping, macro expansion, length limiting, and deduplication.
- **Output:** A mapping with `transformed` messages, `stats` metadata, and optional `error` describing validation failures.
- **Enhancement Goals:** Improve readability and consistency, remove duplicates, and report diagnostics.

## 📁 Repository Layout

```
project_a/
  src/original_code.py        # Baseline implementation
  tests/test_original.py      # Automated test suite + metrics writer
  data/input_data.json        # Case overview (delegates to ../test_data.json)
  logs/log_original.txt       # Populated by run_tests.sh
  performance/time_original.txt
  requirements.txt
  setup.sh
  run_tests.sh
project_b/
  src/optimized_code.py       # Optimised implementation
  tests/test_optimized.py
  data/test_data.json
  logs/log_optimized.txt
  performance/time_optimized.txt
  requirements_optimized.txt
  setup_optimized.sh
  run_tests.sh
compare_report.md             # Generated summary after running run_all.sh
run_all.sh                    # Master script to execute both projects and refresh the report
README.md                     # This file
requirements.lock(optional)   # n/a
```

## 🔁 Reproducible Environment

1. Create a Python 3.10+ virtual environment.
2. Install `pytest` (or use project-specific setup scripts):
   ```bash
   cd project_a && ./setup.sh
   cd ../project_b && ./setup_optimized.sh
   ```

> On Windows, run the scripts via Git Bash or invoke the commands manually in PowerShell:
> ```powershell
> cd project_a
> python -m venv .venv
> .\.venv\Scripts\Activate.ps1
> pip install -r requirements.txt
> ```

## ▶️ Running Tests

Run both projects (Unix shell):
```bash
./run_all.sh
```
This script executes both `run_tests.sh` files, captures metrics, and regenerates `compare_report.md` and `comparison_summary.json` with fresh numbers.

Manual execution (PowerShell):
```powershell
cd project_a
$env:PYTHONPATH = "src"
python -m pytest tests
cd ..\project_b
$env:PYTHONPATH = "src"
python -m pytest tests
```

## 📈 Metrics & Logs

- Logs live under each project's `logs/` folder with per-case results, accuracy, and coverage.
- Performance timing resides in each project's `performance/` folder.
- Global comparison is summarised in `compare_report.md` (markdown) and `comparison_summary.json` (JSON).

## 🛡️ Edge Cases Covered

- Null or missing messages list.
- Payloads that are not mappings.
- Mixed-type messages (dicts, lists, primitives, and strings).
- Repeated data ensuring deduplication and macro expansion under stress.

## ⚠️ Known Limitations

- Macro expansion is literal string replacement (no nested placeholder resolution).
- Character stripping applies globally; locale-aware behaviour is out of scope.
- Timings are approximate and intended for relative comparisons only.

## 📚 References

No external datasets are distributed. All inputs reside in `test_data.json` and are generated specifically for this evaluation.
