"""Day 11: Sprawling Warehouse.

Part one: feed item number 2026 into the warehouse logistics software and
report the resulting location ID.

Part two: the software actually runs the other way (location ID in, item
number out). Count every location ID that produces item number 2026.
Every instruction is affine with slope +-1 (shift or reflection) and every
gate is a half-line, so the preimage of an interval under an instruction is
at most two intervals.  Working backward from {2026}, the solution set
stays a small union of integer intervals that we can count without
enumerating it.

The software is a straight-line program over a single accumulator with two
instructions:

    acc = acc + X   ->  acc += X
    acc = X - acc   ->  acc = X - acc

Any instruction can be gated by a condition checked on the accumulator
*before* the instruction runs: ``if acc < Y`` or ``if acc > Y``.
"""

import re
from pathlib import Path

# One instruction: `acc = acc + X` or `acc = X - acc`, optionally followed
# by ` if acc < Y` / ` if acc > Y`.
INSTRUCTION_RE = re.compile(
    r"^acc = (?:(acc) \+ (-?\d+)|(-?\d+) - acc)(?: if acc (<|>) (-?\d+))?$"
)


def parse_instructions(text: str) -> list[tuple]:
    """Parse the program text into a list of instructions.

    Each instruction is ``(kind, x, gate)`` where ``kind`` is ``"add"`` or
    ``"sub"``, ``x`` the operand, and ``gate`` is ``None`` or ``(op, y)``.
    """
    instructions = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = INSTRUCTION_RE.match(line)
        assert m, f"Unparseable instruction: {line!r}"
        _, add_x, sub_x, op, y = m.groups()
        ins = ("add", int(add_x)) if add_x is not None else ("sub", int(sub_x))
        gate = (op, int(y)) if op is not None else None
        instructions.append((*ins, gate))
    return instructions


def execute(instructions: list[tuple], acc: int) -> int:
    """Run the straight-line program starting from accumulator value ``acc``."""
    for kind, x, gate in instructions:
        if gate is not None:
            op, y = gate
            if (op == "<" and not acc < y) or (op == ">" and not acc > y):
                continue
        acc = acc + x if kind == "add" else x - acc
    return acc


def solve_part1(text: str) -> int:
    """Location ID reported for item number 2026."""
    return execute(parse_instructions(text), 2026)


def _clip(a: int, b: int, lo: int | None, hi: int | None):
    """Clip closed interval ``[a, b]`` to ``[lo, hi]``; ``None`` if empty."""
    na = a if lo is None else max(a, lo)
    nb = b if hi is None else min(b, hi)
    return None if na > nb else (na, nb)


def _merge(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Sort disjoint intervals and merge overlaps / adjacent touches."""
    out: list[tuple[int, int]] = []
    for a, b in sorted(intervals):
        if out and a <= out[-1][1] + 1:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def _inverse(kind: str, x: int, a: int, b: int) -> tuple[int, int]:
    """Interval of values mapped onto ``[a, b]`` by the given instruction."""
    return (a - x, b - x) if kind == "add" else (x - b, x - a)


def preimage_intervals(instructions: list[tuple], target: int) -> list[tuple[int, int]]:
    """Starting values ending on ``target``, as disjoint closed intervals.

    Backward interval simulation: after processing instructions ``i..n``,
    we keep the set of accumulator values at point ``i`` that still reach
    ``target``, as a union of disjoint integer intervals.  Going one step
    further back, the preimage of an interval under an instruction is the
    union of at most two intervals: where the gate fails the value passes
    through unchanged, where it holds the value is the affine preimage
    (slope +-1, so an interval).  The union therefore always stays a small
    list of intervals, whatever the program length.
    """
    intervals: list[tuple[int, int]] = [(target, target)]
    for kind, x, gate in reversed(instructions):
        if gate is None:
            intervals = [_inverse(kind, x, a, b) for a, b in intervals]
            continue
        op, y = gate
        # (lo, hi) bounds of the regions where the gate fails / holds.
        if op == "<":  # holds for acc <= y-1, fails for acc >= y
            false_bounds, true_bounds = (y, None), (None, y - 1)
        else:  # holds for acc >= y+1, fails for acc <= y
            false_bounds, true_bounds = (None, y), (y + 1, None)
        new: list[tuple[int, int]] = []
        for a, b in intervals:
            ident = _clip(a, b, *false_bounds)
            if ident is not None:
                new.append(ident)
            refl = _clip(*_inverse(kind, x, a, b), *true_bounds)
            if refl is not None:
                new.append(refl)
        intervals = _merge(new)
    return intervals


def preimage_count(instructions: list[tuple], target: int) -> int:
    """Number of starting values that end on ``target``."""
    return sum(b - a + 1 for a, b in preimage_intervals(instructions, target))


def solve_part2(text: str) -> int:
    """Number of location IDs whose software output is item number 2026."""
    return preimage_count(parse_instructions(text), 2026)


def run_examples() -> None:
    example = """acc = acc + 48 if acc < 460
acc = 1538 - acc
acc = 2109 - acc if acc > 1055
acc = acc + 513
acc = acc + -8 if acc > 1554
acc = 3937 - acc
acc = 4773 - acc if acc > 2385
acc = acc + 1 if acc > 2380
acc = 4765 - acc if acc < 2382
acc = acc + -1 if acc < 2384
acc = 4769 - acc if acc < 2385
acc = acc + -359"""
    got = execute(parse_instructions(example), 2026)
    assert got == 3545, f"Example failed: expected 3545, got {got}"

    part2_expected = {
        412, 415, 416, 421, 422, 423, 424, 429, 430, 433, 438, 441, 442, 447,
        448, 449, 450, 455, 456, 459, 460, 463, 464, 469, 470, 471, 472, 477,
        478, 481, 486, 489, 490, 495, 496, 497, 498, 503, 504, 507,
    }
    got2 = {
        v
        for a, b in preimage_intervals(parse_instructions(example), 2026)
        for v in range(a, b + 1)
    }
    assert got2 == part2_expected, (
        f"Part 2 example failed: expected {len(part2_expected)} IDs, "
        f"got {len(got2)}: {sorted(got2)}"
    )


if __name__ == "__main__":
    run_examples()

    input_path = Path(__file__).parent.parent.parent / "data/2026/day_11.txt"
    text = input_path.read_text()
    print(f"Part 1: {solve_part1(text)}")
    print(f"Part 2: {solve_part2(text)}")
