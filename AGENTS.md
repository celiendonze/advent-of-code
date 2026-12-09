# AGENTS.md

Guidance for AI agents (and humans) working in this Advent of Code repository.

## What this repo is

Personal solutions to [Advent of Code](https://adventofcode.com) puzzles, written in Python.
Each day is a small self-contained script that reads a puzzle input, solves both parts,
and prints the answers.

> **Legal note (from the AoC "About" page):** Advent of Code is free to use, not free to
> copy. Do **not** add puzzle statement text to this repository. The `data/` files hold
> *personal puzzle inputs only* — treat them as private and never paste puzzle prose into
> code, comments, or docs.
>
> **Data files are never committed.** `data/.gitignore` ignores everything under `data/`
> (`*`), so puzzle inputs stay local and out of version control. When committing a day,
> stage **only** the solution script (`scripts/<year>/day_NN.py`) — never `git add -f` a
> `data/` file.

## Repository layout

```
advent-of-code/
├── AGENTS.md                 # this file
├── README.md
├── pyproject.toml            # project metadata + dependencies (Python >= 3.12)
├── uv.lock                   # uv lockfile — the project is managed with uv
├── data/
│   ├── 2024/ 2025/ 2026/     # one folder per year
│   │   └── day_NN.txt        # the raw puzzle input for day NN of that year
│   └── inputs/day_NN/        # optional alternate raw-input location
└── scripts/
    ├── 2024/ 2025/ 2026/     # one folder per year
    │   └── day_NN.py         # the solution script for day NN of that year
```

- **Solutions live in `scripts/<year>/day_NN.py`.**
- **Inputs live in `data/<year>/day_NN.txt`.**
- Day numbers are **zero-padded to two digits** in filenames (`day_03.py`, `day_12.py`, …).
  Keep them zero-padded for any new day you add.

## How to run

The project is managed with [uv](https://docs.astral.sh/uv/). From the repo root:

```bash
uv run python scripts/2026/day_08.py
```

Each script is a normal standalone file — it can also be run with a plain
`python scripts/<year>/day_NN.py` as long as the dependencies in `pyproject.toml`
are installed.

## Solution script conventions

Follow the existing scripts (e.g. `scripts/2026/day_03.py`, `day_06.py`, `day_08.py`).
A well-formed day script has this shape:

1. **Pure, testable functions** for the actual logic (parsing + part 1 + part 2).
   Keep I/O out of the core functions so they can be unit-tested.

2. **A `run_examples()` function** that asserts the functions reproduce the answers
   from the examples in the puzzle statement. This is the primary correctness check —
   the AoC "About" page recommends validating against the examples before trusting the
   answer. Add an `assert` per example with a clear failure message.

3. **An `if __name__ == "__main__":` block** that:
   - calls `run_examples()` first (fail fast if the logic is wrong),
   - reads the input file,
   - computes and prints the results as `Part 1: <answer>` and `Part 2: <answer>`.

### Reading the input

Resolve the input path *relative to the script file*, not the working directory, so the
script works from any CWD:

```python
from pathlib import Path

input_path = Path(__file__).parent.parent.parent / "data/2026/day_08.txt"
text = input_path.read_text()
```

(`scripts/2026/day_08.py` → up three levels → repo root → `data/2026/day_08.txt`.)

### Output format

Print exactly:

```
Part 1: <answer>
Part 2: <answer>
```

## Dependencies

Declared in `pyproject.toml` and available to use: `numpy`, `pandas`, `scipy`,
`networkx`, `shapely`, `matplotlib`, `tqdm`, `ipykernel`. Prefer the standard library
when it's enough; reach for numpy/networkx for grid/graph-heavy days.

## Advent of Code 2026 specifics

- Puzzles still start on **December 1st** (Day 1 = Dec 1) and are released **daily**,
  ending **mid-December** (2026 does not run the full 25 days).
- Difficulty generally increases over the event, but individual days vary.
- There is **no global leaderboard**; speed is not the goal. Correct, readable,
  well-tested solutions are.

## Workflow checklist for a new day

1. Create `data/<year>/day_NN.txt` with the personal puzzle input (never the statement).
2. Create `scripts/<year>/day_NN.py` following the conventions above.
3. Implement part 1, add its example assertions, and confirm they pass.
4. Implement part 2, add its example assertions, and confirm they pass.
5. Run the script; verify `Part 1` / `Part 2` against the website.
6. Commit with a message like `Implement Day N solution for <year>`.

## General tips (from the AoC "About" page)

- If an answer is wrong, **re-test against the examples** and re-read the statement —
  most mistakes are a misread, not a bug.
- Build small hand-verifiable test cases when the examples aren't enough.
- Make sure you have the **entire** puzzle input.
- Every puzzle has a solution that runs in under 15 seconds on old hardware, so if your
  code is slow, an algorithmic improvement (not brute force) is usually the intended path.
