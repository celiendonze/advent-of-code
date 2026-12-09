from __future__ import annotations

import re
from fractions import Fraction
from pathlib import Path

import numpy as np

Point = tuple[Fraction, Fraction]

AT_RE = re.compile(r"^(\w+) is at (\+?-?\d+),(\+?-?\d+)$")
FROM_RE = re.compile(r"^(\w+) is (\+?-?\d+),(\+?-?\d+) from (\w+)$")
BETWEEN_RE = re.compile(r"^(\w+) is between (\w+) and (\w+)$")


def parse_instructions(lines: list[str]) -> dict[str, list[tuple]]:
    """Parse instruction lines into a mapping of location name -> definitions.

    A location may be described by several (mutually consistent) instructions,
    so every definition is kept. Kinds:
        ("at", (x, y))              absolute coordinates
        ("from", (dx, dy, ref))     offset from another location
        ("between", (a, b))         midpoint of two other locations
    """
    instructions: dict[str, list[tuple]] = {}
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if m := AT_RE.match(line):
            name, x, y = m.groups()
            instructions.setdefault(name, []).append(("at", (int(x), int(y))))
        elif m := FROM_RE.match(line):
            name, dx, dy, ref = m.groups()
            instructions.setdefault(name, []).append(("from", (int(dx), int(dy), ref)))
        elif m := BETWEEN_RE.match(line):
            name, a, b = m.groups()
            instructions.setdefault(name, []).append(("between", (a, b)))
        else:
            raise ValueError(f"Unrecognized instruction: {line!r}")
    return instructions


def resolve(
    name: str,
    instructions: dict[str, list[tuple]],
    memo: dict[str, Point] | None = None,
    stack: set[str] | None = None,
) -> Point:
    """Recursively resolve a location's coordinates, memoizing results.

    Tries each of the location's definitions in turn and keeps the first one
    whose references all resolve. Only follows the dependency chain needed
    for `name`, so unrelated (or dangling) instructions are never touched.
    """
    if memo is None:
        memo = {}
    if stack is None:
        stack = set()
    if name in memo:
        return memo[name]
    if name in stack:
        raise ValueError(f"Circular instructions: {' -> '.join([*stack, name])}")
    if name not in instructions:
        raise KeyError(f"Unknown location: {name}")

    stack.add(name)
    error: Exception | None = None
    for kind, data in instructions[name]:
        try:
            if kind == "at":
                x, y = data
                pos: Point = (Fraction(x), Fraction(y))
            elif kind == "from":
                dx, dy, ref = data
                rx, ry = resolve(ref, instructions, memo, stack)
                pos = (rx + dx, ry + dy)
            else:  # "between"
                a, b = data
                ax, ay = resolve(a, instructions, memo, stack)
                bx, by = resolve(b, instructions, memo, stack)
                pos = ((ax + bx) / 2, (ay + by) / 2)
        except (KeyError, ValueError) as exc:
            error = exc
            continue
        stack.discard(name)
        memo[name] = pos
        return pos
    stack.discard(name)
    assert error is not None
    raise error


def build_system(
    instructions: dict[str, list[tuple]],
) -> tuple[np.ndarray, np.ndarray, dict[str, int]]:
    """Build the linear system spanned by all instructions.

    Every instruction is a linear constraint on the 2D coordinates of the
    locations it mentions — including locations that are referenced but never
    defined. Returns (A, b, name_index) such that A @ x = b.
    """
    names: set[str] = set(instructions)
    for definitions in instructions.values():
        for kind, data in definitions:
            if kind == "from":
                names.add(data[2])
            elif kind == "between":
                names.update(data)
    idx = {n: i for i, n in enumerate(sorted(names))}

    total = sum(len(d) for d in instructions.values())
    A = np.zeros((2 * total, 2 * len(idx)))
    b = np.zeros(2 * total)
    r = 0
    for name in sorted(instructions):
        i = 2 * idx[name]
        for kind, data in instructions[name]:
            if kind == "at":
                A[r, i] = 1.0
                b[r] = data[0]
                A[r + 1, i + 1] = 1.0
                b[r + 1] = data[1]
            elif kind == "from":
                dx, dy, ref = data
                j = 2 * idx[ref]
                A[r, i] = 1.0
                A[r, j] = -1.0
                b[r] = dx
                A[r + 1, i + 1] = 1.0
                A[r + 1, j + 1] = -1.0
                b[r + 1] = dy
            else:  # "between"
                a, bb = data
                j, k = 2 * idx[a], 2 * idx[bb]
                A[r, i] = 2.0
                A[r, j] = -1.0
                A[r, k] = -1.0
                A[r + 1, i + 1] = 2.0
                A[r + 1, j + 1] = -1.0
                A[r + 1, k + 1] = -1.0
            r += 2
    return A, b, idx


def find_location(instructions: dict[str, list[tuple]], name: str) -> tuple[float, float]:
    """Find the coordinates of a location, even if it is never defined.

    Solves the full system of instructions (they are all mutually consistent)
    and verifies that `name`'s coordinates are uniquely determined, i.e.
    invariant across the solution's null space.
    """
    A, b, idx = build_system(instructions)
    x, _, _, _ = np.linalg.lstsq(A, b, rcond=None)
    if np.linalg.norm(A @ x - b) > 1e-6:
        raise ValueError("Instructions are inconsistent")
    _, s, Vt = np.linalg.svd(A, full_matrices=True)
    rank = int((s > 1e-8).sum())
    null = Vt[rank:].T
    i = 2 * idx[name]
    if null.size and np.abs(null[i : i + 2]).max() > 1e-8:
        raise ValueError(f"Location {name!r} is not uniquely determined")
    return (float(x[i]), float(x[i + 1]))


def format_point(point: tuple) -> str:
    """Format a point as 'x,y', using plain integers when integral."""

    def fmt(value) -> str:
        if isinstance(value, float):
            r = round(value)
            return str(r) if abs(value - r) < 1e-6 else f"{value:.6f}"
        return str(int(value)) if value.denominator == 1 else str(value)

    return f"{fmt(point[0])},{fmt(point[1])}"


def run_examples() -> None:
    example = [
        "A is at 10606,13707",
        "B is +17,-161 from A",
        "C is -91,+60 from D",
        "E is at 10379,13888",
        "G is +0,-0 from H",  # dangling reference, must be ignored
        "SHOVEL is between F and C",
        "F is at 9960,13817",
        "D is between E and B",
    ]
    instructions = parse_instructions(example)
    got = format_point(resolve("SHOVEL", instructions))
    assert got == "10185,13797", f"Example failed: expected 10185,13797, got {got}"

    # Part 2: locations Z and W are never defined, yet pinned down by the
    # constraint network: N = (A+B)/2 = (5,0) and N = Z + (5,0) => Z = (0,0);
    # M = (A+Z)/2 = (B+W)/2 => W = (-10,0).
    example2 = [
        "A is at 0,0",
        "B is +10,0 from A",
        "M is between A and Z",
        "M is between B and W",
        "N is between A and B",
        "N is +5,0 from Z",
    ]
    instructions2 = parse_instructions(example2)
    got_z = find_location(instructions2, "Z")
    assert abs(got_z[0]) < 1e-6 and abs(got_z[1]) < 1e-6, f"Example 2 failed: Z = {got_z}"
    got_w = find_location(instructions2, "W")
    assert abs(got_w[0] + 10) < 1e-6 and abs(got_w[1]) < 1e-6, f"Example 2 failed: W = {got_w}"


if __name__ == "__main__":
    run_examples()

    input_path = Path(__file__).parent.parent.parent / "data/2026/day_07.txt"
    with open(input_path) as file:
        instructions = parse_instructions(file.readlines())

    print(f"Part 1: {format_point(resolve('SHOVEL', instructions))}")
    print(f"Part 2: {format_point(find_location(instructions, 'X'))}")
