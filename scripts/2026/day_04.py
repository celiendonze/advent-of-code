from pathlib import Path


def parse_barcodes(text: str) -> list[str]:
    """Parse the list of barcodes (one per line), stripping whitespace.

    Each barcode is a string over the six colors r,o,y,g,b,v plus ``?`` for
    illegible positions.
    """
    return [line.strip() for line in text.splitlines() if line.strip()]


def min_instructions(barcode: str) -> int:
    """Fewest printer instructions needed to reproduce ``barcode``.

    A pattern of length ``k`` prints ``barcode[i] = pattern[i % k]``. So ``k`` is
    valid iff, for every residue class ``r`` (mod ``k``), all *known* colors at
    positions ``i`` with ``i % k == r`` agree (``?`` imposes no constraint). The
    answer is the smallest valid ``k``; ``k = len(barcode)`` is always valid since
    each position is then its own residue class.
    """
    length = len(barcode)
    for k in range(1, length + 1):
        first = {}  # residue r -> required color (only for known positions)
        ok = True
        for i, ch in enumerate(barcode):
            if ch == "?":
                continue
            r = i % k
            if r in first:
                if first[r] != ch:
                    ok = False
                    break
            else:
                first[r] = ch
        if ok:
            return k
    return length


def solve_part1(barcodes: list[str]) -> int:
    """Total number of instructions required to reprint every barcode."""
    return sum(min_instructions(b) for b in barcodes)


def solve_part2(text: str) -> int:
    """Fewest instructions for the single giant barcode (all newlines removed).

    The "list" was actually one barcode with stray newlines; stripping all
    whitespace yields the true barcode to reprint.
    """
    barcode = "".join(text.split())
    return min_instructions(barcode)


def run_examples() -> None:
    part1_cases = [
        ("rgbrgbrgbr", 3),
        ("?rv", 2),
        ("o??v???y", 5),
        ("??bg?v??", 4),
        ("??b?????", 1),
        ("???", 1),
    ]
    for idx, (barcode, expected) in enumerate(part1_cases, start=1):
        got = min_instructions(barcode)
        assert got == expected, f"Part 1 example {idx} ({barcode!r}) failed: expected {expected}, got {got}"

    example_barcodes = [c for c, _ in part1_cases]
    total = solve_part1(example_barcodes)
    assert total == 16, f"Part 1 total example failed: expected 16, got {total}"

    part2_example = """rro??
?g
?g???
??r?????
??g?
??
yy?v?o
???v
b?g??
?y??v?or
????r?o
??
?????
?r??v?r"""
    got2 = solve_part2(part2_example)
    assert got2 == 16, f"Part 2 example failed: expected 16, got {got2}"


if __name__ == "__main__":
    run_examples()

    input_path = Path(__file__).parent.parent.parent / "data/2026/day_04.txt"
    text = input_path.read_text()

    print(f"Part 1: {solve_part1(parse_barcodes(text))}")
    print(f"Part 2: {solve_part2(text)}")
