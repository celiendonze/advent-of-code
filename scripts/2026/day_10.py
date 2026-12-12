"""Day 10: Icy Expanse.

Part one: for each region, find the minimum total instructions to move all
robots onto distinct shelters (robots move one step at a time; two robots
may never share a tile).  Multiply the per-region minima together.

Part two: broadcast mode — every robot receives the same instruction
simultaneously.  A robot moves if its target is walkable and unoccupied,
otherwise it stays.  Find the minimum number of broadcast instructions to
get all robots into shelters.  Multiply the per-region minima together.

Approach
--------
Part one: minimum-cost assignment of robots to shelters (BFS distances +
Hungarian algorithm).  The collision constraint never forces a detour in
these open grids because moves are sequenced one-at-a-time with free
waiting.

Part two: A* search in the joint state space (frozenset of robot
positions).  Heuristic: max over all robots of (BFS distance to nearest
shelter), which is admissible because each broadcast step moves a robot at
most one tile.
"""

from collections import deque
from heapq import heappush, heappop
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment


def parse_regions(text: str) -> list[list[list[str]]]:
    """Split input into region grids."""
    regions = []
    for block in text.strip().split("\n\n"):
        if block.strip():
            grid = [list(row) for row in block.strip().split("\n")]
            regions.append(grid)
    return regions


def bfs(grid: list[list[str]], source: tuple[int, int]) -> list[list[int]]:
    """BFS distances from *source* to every reachable walkable tile."""
    rows, cols = len(grid), len(grid[0])
    dist = [[-1] * cols for _ in range(rows)]
    dist[source[0]][source[1]] = 0
    queue = deque([source])
    while queue:
        r, c = queue.popleft()
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols:
                if grid[nr][nc] in (".", "@", "S") and dist[nr][nc] == -1:
                    dist[nr][nc] = dist[r][c] + 1
                    queue.append((nr, nc))
    return dist


# ---------------------------------------------------------------------------
# Part 1
# ---------------------------------------------------------------------------

def solve_region_p1(grid: list[list[str]]) -> int:
    """Minimum total instructions (sum of path lengths) via assignment."""
    robots: list[tuple[int, int]] = []
    shelters: list[tuple[int, int]] = []
    for r in range(len(grid)):
        for c in range(len(grid[0])):
            if grid[r][c] == "@":
                robots.append((r, c))
            elif grid[r][c] == "S":
                shelters.append((r, c))

    n = len(robots)
    shelter_dists = [bfs(grid, s) for s in shelters]

    INF = 10**9
    cost = np.full((n, n), INF, dtype=int)
    for i, (r, c) in enumerate(robots):
        for j in range(n):
            d = shelter_dists[j][r][c]
            if d >= 0:
                cost[i][j] = d

    row_ind, col_ind = linear_sum_assignment(cost)
    return int(cost[row_ind, col_ind].sum())


# ---------------------------------------------------------------------------
# Part 2
# ---------------------------------------------------------------------------

DIRS = ((-1, 0), (1, 0), (0, -1), (0, 1))


def solve_region_p2(grid: list[list[str]]) -> int:
    """Minimum broadcast instructions via A* in joint state space."""
    rows, cols = len(grid), len(grid[0])

    robots: list[tuple[int, int]] = []
    shelters: set[tuple[int, int]] = set()
    walkable: set[tuple[int, int]] = set()
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] in (".", "@", "S"):
                walkable.add((r, c))
            if grid[r][c] == "@":
                robots.append((r, c))
            elif grid[r][c] == "S":
                shelters.add((r, c))

    # Precompute: for each walkable tile and each direction, the target tile
    # (or None if not walkable).
    def target(pos, d):
        nr, nc = pos[0] + d[0], pos[1] + d[1]
        t = (nr, nc)
        return t if t in walkable else None

    # BFS distance from every tile to the nearest shelter
    # (multi-source BFS from all shelters)
    dist_to_shelter: dict[tuple[int, int], int] = {}
    queue = deque()
    for s in shelters:
        dist_to_shelter[s] = 0
        queue.append(s)
    while queue:
        pos = queue.popleft()
        for d in DIRS:
            t = target(pos, d)
            if t is not None and t not in dist_to_shelter:
                dist_to_shelter[t] = dist_to_shelter[pos] + 1
                queue.append(t)

    def heuristic(state: frozenset) -> int:
        """Max BFS distance to nearest shelter over all robots."""
        best = 0
        for pos in state:
            d = dist_to_shelter.get(pos, 0)
            if d > best:
                best = d
        return best

    start = frozenset(robots)
    if start.issubset(shelters):
        return 0

    h0 = heuristic(start)
    counter = 0  # tie-breaker for heapq
    open_set = [(h0, counter, 0, start)]
    g_score: dict[frozenset, int] = {start: 0}

    while open_set:
        f, _, g, state = heappop(open_set)

        if g > g_score.get(state, float("inf")):
            continue

        # Goal check
        if state.issubset(shelters):
            return g

        # Generate successors: broadcast each of the 4 directions
        for d in DIRS:
            new_positions = set()
            for pos in state:
                t = target(pos, d)
                if t is not None and t not in state:
                    new_positions.add(t)
                else:
                    new_positions.add(pos)
            new_state = frozenset(new_positions)

            new_g = g + 1
            if new_g < g_score.get(new_state, float("inf")):
                g_score[new_state] = new_g
                counter += 1
                heappush(open_set, (new_g + heuristic(new_state), counter, new_g, new_state))

    return -1  # unreachable (should not happen)


# ---------------------------------------------------------------------------
# Examples
# ---------------------------------------------------------------------------

def run_examples() -> None:
    # Part 1 examples
    grid1 = [list(row) for row in """\
###################
#@#...#@....#@....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################""".split("\n")]
    r1 = solve_region_p1(grid1)
    assert r1 == 28, f"P1 Example 1: expected 28, got {r1}"

    grid2 = [list(row) for row in """\
#########################
#@..#.#@....#@..#.#@....#
#.###.#.#####.#.#.#####.#
#.....#.#...#.#.#.#.#...#
#####.#.#.###.###.#.#.###
#....S#....S#....S#....S#
#########################""".split("\n")]
    r2 = solve_region_p1(grid2)
    assert r2 == 36, f"P1 Example 2: expected 36, got {r2}"

    grid3 = [list(row) for row in """\
#########################
#@..#...#@....#.#@......#
#.#.#.#.#.#####.#.#.#####
#.#...#.#.#.....#.#.....#
#.#######.#.###.#.#####.#
#...#...#.#...#.#.#...#.#
#.#.#.###.###.#.#.###.#.#
#.#....S#.....#S#...#..S#
#########################""".split("\n")]
    r3 = solve_region_p1(grid3)
    assert r3 == 48, f"P1 Example 3: expected 48, got {r3}"

    # Part 2 examples
    r1b = solve_region_p2(grid1)
    assert r1b == 21, f"P2 Example 1: expected 21, got {r1b}"

    r2b = solve_region_p2(grid2)
    assert r2b == 16, f"P2 Example 2: expected 16, got {r2b}"

    r3b = solve_region_p2(grid3)
    assert r3b == 34, f"P2 Example 3: expected 34, got {r3b}"

    print("All examples passed!")


if __name__ == "__main__":
    run_examples()

    input_path = Path(__file__).parent.parent.parent / "data/2026/day_10.txt"
    text = input_path.read_text()
    regions = parse_regions(text)

    # Part 1
    result1 = 1
    for i, grid in enumerate(regions):
        cost = solve_region_p1(grid)
        n_robots = sum(row.count("@") for row in grid)
        print(f"P1 Region {i + 1}: {n_robots} robots -> {cost}")
        result1 *= cost
    print(f"Part 1: {result1}")

    # Part 2
    result2 = 1
    for i, grid in enumerate(regions):
        cost = solve_region_p2(grid)
        n_robots = sum(row.count("@") for row in grid)
        print(f"P2 Region {i + 1}: {n_robots} robots -> {cost}")
        result2 *= cost
    print(f"Part 2: {result2}")
