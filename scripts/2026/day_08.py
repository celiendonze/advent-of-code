from pathlib import Path


def extend(seed: str, min_len: int) -> str:
    s = seed
    n = 1
    while len(s) < min_len:
        # N letters starting from the Nth letter (1-indexed)
        chunk = s[n - 1 : n - 1 + n]
        s += chunk[::-1]
        n += 1
    return s


def solve(seed: str, start: int, length: int) -> str:
    s = extend(seed, start - 1 + length)
    return s[start - 1 : start - 1 + length]


def _seed_index(seed_len: int, p: int) -> int:
    """Map a (0-indexed) position in the extended string back to the seed.

    The string is built so that the character appended at position
    ``p`` during step ``N`` is a copy of the character that was at
    position ``2*N - 2 - k`` (where ``k = p - len_{N-1}``) in the
    previous string.  We walk backwards until we land inside the seed.
    """
    while p >= seed_len:
        # Find step N such that len_{N-1} <= p < len_N.
        # len_N = seed_len + N*(N+1)//2
        # Solve for N: smallest N with seed_len + N*(N+1)//2 > p.
        excess = p - seed_len
        # N*(N+1)//2 > excess
        n = int(((1 + 8 * (excess + 1)) ** 0.5) // 2)
        while seed_len + n * (n + 1) // 2 <= p:
            n += 1
        while seed_len + (n - 1) * n // 2 > p:
            n -= 1
        prev_len = seed_len + (n - 1) * n // 2
        k = p - prev_len
        p = 2 * n - 2 - k
    return p


def solve_large(seed: str, start: int, length: int) -> str:
    """Extract the password for astronomically large ``start`` values."""
    out = []
    for i in range(length):
        out.append(seed[_seed_index(len(seed), start - 1 + i)])
    return "".join(out)


def run_example() -> None:
    assert solve("abcde", 60, 8) == "dceacbed"
    # Part two example: start 100000000000060, length 8 -> edebcaac
    assert solve_large("abcde", 100000000000060, 8) == "edebcaac"


if __name__ == "__main__":
    run_example()

    text = Path(__file__).parent.parent.parent / "data/2026/day_08.txt"
    lines = text.read_text().splitlines()
    seed = lines[0].split(":", 1)[1].strip()
    start = int(lines[1].split(":", 1)[1].strip())
    length = int(lines[2].split(":", 1)[1].strip())

    print(f"Part 1: {solve(seed, start, length)}")
    print(f"Part 2: {solve_large(seed, start + 100000000000000, length)}")
