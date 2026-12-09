from collections import Counter
from pathlib import Path


def parse_ids(text: str) -> list[int]:
    """Parse the container ID list into a list of integers (one per line)."""
    return [int(line) for line in text.splitlines() if line.strip()]


def solve_part1(ids: list[int]) -> int:
    """Multiply together the three most common IDs in the list.

    The three most frequent IDs are unambiguous when the 3rd-highest count is
    strictly greater than the 4th-highest; the product is order-independent.
    """
    top3 = Counter(ids).most_common(3)
    result = 1
    for id_, _ in top3:
        result *= id_
    return result


def solve_part2(ids: list[int]) -> int:
    """Multiply together the three least common IDs in the list."""
    counts = Counter(ids)
    least3 = sorted(counts.items(), key=lambda kv: kv[1])[:3]
    result = 1
    for id_, _ in least3:
        result *= id_
    return result


def run_examples() -> None:
    example_input = """57
57
55
57
76
78
57
45
43
78
43
76
43
78
57
45
57
76
43
43
76"""
    ids = parse_ids(example_input)

    expected1 = 186276
    got1 = solve_part1(ids)
    assert got1 == expected1, f"Part 1 example failed: expected {expected1}, got {got1}"

    expected2 = 193050
    got2 = solve_part2(ids)
    assert got2 == expected2, f"Part 2 example failed: expected {expected2}, got {got2}"


if __name__ == "__main__":
    run_examples()

    input_path = Path(__file__).parent.parent.parent / "data/2026/day_01.txt"
    ids = parse_ids(input_path.read_text())

    print(f"Part 1: {solve_part1(ids)}")
    print(f"Part 2: {solve_part2(ids)}")
