from collections import Counter
from pathlib import Path

# Waypoint colors repeat in this fixed order; position p has color PATTERN[p % 6].
PATTERN = "roygbv"
INDEX = {c: i for i, c in enumerate(PATTERN)}


def parse_program(text: str) -> str:
    """Parse the robot program: a string of waypoint colors (r,o,y,g,b,v).

    Whitespace is stripped so the input works whether it is one line or wrapped.
    """
    return "".join(text.split())


def distance(pos: int, color: str) -> int:
    """Distance to the very next ``color`` waypoint strictly ahead of ``pos``.

    The next waypoint of that color is ``(INDEX[color] - pos) % 6`` steps ahead;
    when that is 0 the robot must go a full cycle, i.e. 6 steps.
    """
    d = (INDEX[color] - pos) % 6
    return 6 if d == 0 else d


def solve_part1(program: str) -> int:
    """Total distance traveled following the program in order from position 0.

    The robot starts at a red waypoint and only moves forward, so the total
    distance equals the final position.
    """
    pos = 0
    for c in program:
        pos += distance(pos, c)
    return pos


def solve_part2(program: str) -> int:
    """Total distance after rearranging the program with the Elves' trick.

    The colors may be reordered. Greedily, each step uses the still-available
    color that moves the robot furthest. At any position the six colors yield
    six distinct distances (1..6), so the best choice is always unambiguous.
    """
    counts = Counter(program)
    pos = 0
    total = 0
    remaining = len(program)
    while remaining:
        best = max(
            (c for c in counts if counts[c] > 0),
            key=lambda c: distance(pos, c),
        )
        d = distance(pos, best)
        counts[best] -= 1
        pos += d
        total += d
        remaining -= 1
    return total


def run_examples() -> None:
    part1_cases = [
        ("obbvb", 16),
        ("roygbv", 11),
        ("vbgyor", 30),
        ("vvvvvv", 35),
    ]
    for idx, (program, expected) in enumerate(part1_cases, start=1):
        got = solve_part1(program)
        assert got == expected, f"Part 1 example {idx} ({program!r}) failed: expected {expected}, got {got}"

    part2_cases = [
        ("rybryb", 32),
        ("vrvbvg", 33),
        ("groovyyoyo", 55),
        ("roygbvroygbvroygbv", 103),
    ]
    for idx, (program, expected) in enumerate(part2_cases, start=1):
        got = solve_part2(program)
        assert got == expected, f"Part 2 example {idx} ({program!r}) failed: expected {expected}, got {got}"


if __name__ == "__main__":
    run_examples()

    input_path = Path(__file__).parent.parent.parent / "data/2026/day_02.txt"
    program = parse_program(input_path.read_text())

    print(f"Part 1: {solve_part1(program)}")
    print(f"Part 2: {solve_part2(program)}")
