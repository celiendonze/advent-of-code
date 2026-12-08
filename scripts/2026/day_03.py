from pathlib import Path

import numpy as np


def parse_grid(lines: list[str]) -> np.ndarray:
    """Parse grid lines into a 2D boolean array where True represents a tree ('#')."""
    return np.array([[ch == "#" for ch in line.strip()] for line in lines if line.strip()], dtype=bool)


def count_squares(grid: np.ndarray) -> int:
    """Count grid-aligned squares with trees at all four corners.

    Equivalent to a dilated 2x2 convolution with a 4-corner kernel for each side length d.
    """
    rows, cols = grid.shape
    max_d = min(rows, cols) - 1
    total = 0

    for d in range(1, max_d + 1):
        corners = (
            grid[:-d, :-d]
            & grid[:-d, d:]
            & grid[d:, :-d]
            & grid[d:, d:]
        )
        total += int(corners.sum())

    return total


def count_all_squares(grid: np.ndarray) -> int:
    """Count all squares (grid-aligned and rotated) with trees at all four corners.

    Every lattice square fits tightly inside an (S+1)x(S+1) bounding box (S = a + b,
    with a >= 1 and b >= 0) with corners at offsets:
        top=(0, b), right=(b, S), bottom=(S, a), left=(a, 0).
    """
    rows, cols = grid.shape
    max_s = min(rows, cols) - 1
    total = 0

    for s in range(1, max_s + 1):
        h = rows - s
        w = cols - s
        for b in range(s):
            a = s - b
            corners = (
                grid[:h, b : b + w]
                & grid[b : b + h, s : s + w]
                & grid[s : s + h, a : a + w]
                & grid[a : a + h, :w]
            )
            total += int(corners.sum())

    return total


def run_examples() -> None:
    part1_examples = [
        (["#...#", ".....", ".....", ".....", "#...#"], 1),
        ([".#..#", ".....", ".....", ".#..#", "....."], 1),
        ([".....", ".....", ".##..", ".##..", "....."], 1),
        (["#.###", ".##.#", "##.##", ".#.#.", ".##.#"], 1),
        (["#..#", ".##.", ".##.", "#..#"], 2),
        (["#...#", ".....", "..#.#", ".....", "#.#.#"], 2),
        (["#...#..", ".......", "..#...#", ".......", "#...#..", ".......", "..#...#"], 2),
        ([".##..", ".##.#", ".....", "#.##.", "..##."], 2),
        (["#.#.#", ".....", "#.#.#", ".....", "#.#.#"], 5),
        (["#####"] * 5, 30),
    ]

    for idx, (lines, expected) in enumerate(part1_examples, start=1):
        got = count_squares(parse_grid(lines))
        assert got == expected, f"Part 1 example {idx} failed: expected {expected}, got {got}"

    part2_examples = [
        (["#...#", ".....", ".....", ".....", "#...#"], 1),
        ([".#...", "....#", ".....", "#....", "...#."], 1),
        (["..#..", ".....", "#...#", ".....", "..#.."], 1),
        (["....#..", ".......", "#......", ".......", "......#", ".......", "..#...."], 1),
        (["#..#..#", ".......", ".......", "#..#..#", ".......", ".......", "#..#..#"], 6),
        (["..#....", "....#..", ".#....#", "...#...", "#....#.", "..#....", "....#.."], 6),
        (["#.###", ".##.#", "##.##", ".#.#.", ".##.#"], 5),
        (["#######"] * 7, 196),
    ]

    for idx, (lines, expected) in enumerate(part2_examples, start=1):
        got = count_all_squares(parse_grid(lines))
        assert got == expected, f"Part 2 example {idx} failed: expected {expected}, got {got}"


if __name__ == "__main__":
    run_examples()

    input_path = Path(__file__).parent.parent.parent / "data/2026/day_03.txt"
    with open(input_path) as file:
        grid = parse_grid(file.readlines())

    part1 = count_squares(grid)
    print(f"Part 1: {part1}")

    part2 = count_all_squares(grid)
    print(f"Part 2: {part2}")
