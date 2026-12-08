# Advent of Code

Personal solutions to the [Advent of Code](https://adventofcode.com) puzzles, written in Python.

Each day is a small, self-contained script that reads that day's puzzle input, solves both
parts, and prints the answers.

## Layout

```
scripts/<year>/day_NN.py   # the solution for day NN of <year>
data/<year>/day_NN.txt     # the puzzle input for day NN of <year>
```

Day numbers are zero-padded to two digits (`day_01.py` … `day_12.py`, …).

## Running a solution

The project is managed with [uv](https://docs.astral.sh/uv/) and requires Python ≥ 3.12.
From the repo root:

```bash
uv run python scripts/2026/day_08.py
```

Each script also runs standalone with a plain `python scripts/<year>/day_NN.py` as long as
the dependencies in `pyproject.toml` are installed.

Output looks like:

```
Part 1: <answer>
Part 2: <answer>
```

## Conventions

- Logic lives in pure, testable functions; I/O is kept out of them.
- A `run_examples()` function asserts the logic against the examples from the puzzle
  statement before the real input is solved.
- See [AGENTS.md](AGENTS.md) for the full set of conventions and a checklist for adding a
  new day.

## Legal

Advent of Code is free to use, not free to copy. This repository contains only personal
puzzle inputs — no puzzle statement text.
