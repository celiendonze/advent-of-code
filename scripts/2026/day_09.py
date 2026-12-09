"""Day 9: Peaceful Parlor.

Part one: deduce the shapes of as many damaged traces (``.``) as possible on
the soft serve machine's mainboard and total the print time of every trace
whose shape is known.

Part two: repair *every* damaged trace so that all traces form a single
giant closed loop, then total the print time of the fully repaired board.

Model
-----
Every non-obstruction tile is a trace connecting in exactly two directions,
and a connection between two adjacent tiles exists only if both point at
each other.  Directions are ``U``/``D``/``L``/``R``.

Part one is plain constraint propagation: for a damaged tile a direction is
*off* (neighbour out of bounds / ``#`` / known trace not pointing back),
*on* (known trace pointing back), or unknown (damaged neighbour).  The tile
must use exactly two directions, so two on or two off force its shape.

Part two: after the part-one fixpoint the remaining damaged cells split
into small connected components, each ringed by determined tiles.  A
determined tile pointing into a component creates a mandatory *stub* at the
bordering component cell (the cell must connect back).  Inside a component
the cycle must be a set of vertex-disjoint paths covering every cell, with
endpoints exactly at the stubs.  The determined tiles themselves form
*skeleton paths* (each with exactly two stubs at its ends).  Globally the
stubs pair skeleton-path ends with filling-path ends; the machine works iff
this 2-regular pairing graph is one single cycle.  We enumerate every valid
filling of every component (backtracking with degree propagation and a
"every partial chunk needs two stubs" pruning rule) and then search the
component choices with a union-find, rejecting any filling that closes a
loop before all skeleton paths have been joined.
"""

from collections import deque
from pathlib import Path

# Directions a trace can point, as (row delta, col delta).
DIRS = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}
OPPOSITE = {"U": "D", "D": "U", "L": "R", "R": "L"}

# The two directions each trace shape connects to.
CONNECTIONS = {
    "|": frozenset("UD"),
    "-": frozenset("LR"),
    "F": frozenset("DR"),
    "7": frozenset("DL"),
    "L": frozenset("UR"),
    "J": frozenset("UL"),
}

# Inverse: the pair of directions -> the shape connecting exactly there.
SHAPE = {v: k for k, v in CONNECTIONS.items()}

# Base print time (microseconds) per shape.
PRINT_TIME = {"|": 2, "-": 3, "F": 5, "7": 7, "L": 11, "J": 13}


def parse(text: str) -> list[list[str]]:
    return [list(line) for line in text.splitlines() if line]


def make_find(parent: list[int]):
    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    return find


# ---------------------------------------------------------------------------
# Part one
# ---------------------------------------------------------------------------


def deduce(grid: list[list[str]]) -> list[list[str]]:
    """Return a copy of ``grid`` with as many ``.`` tiles resolved as possible.

    A trace connects in exactly two directions, and a connection between two
    adjacent tiles only exists if both point at each other.  For a damaged
    tile each direction is therefore:

    * impossible ("off") if the neighbour is out of bounds, an obstruction,
      or a known trace that does not point back at the tile;
    * forced ("on") if the neighbour is a known trace pointing back;
    * unknown if the neighbour is still damaged.

    Since the tile must connect in exactly two directions, its shape is
    forced as soon as two directions are on (it must be those two) or two
    are off (it must be the other two).  Propagate to a fixpoint.
    """
    rows, cols = len(grid), len(grid[0])
    result = [row[:] for row in grid]
    queue = deque((r, c) for r in range(rows) for c in range(cols) if result[r][c] == ".")
    while queue:
        r, c = queue.popleft()
        if result[r][c] != ".":
            continue
        on, off = [], []
        for d, (dr, dc) in DIRS.items():
            nr, nc = r + dr, c + dc
            if not (0 <= nr < rows and 0 <= nc < cols) or result[nr][nc] == "#":
                off.append(d)
            elif result[nr][nc] != ".":
                (on if OPPOSITE[d] in CONNECTIONS[result[nr][nc]] else off).append(d)
        if len(on) == 2 or len(off) == 2:
            dirs = on if len(on) == 2 else [d for d in DIRS if d not in off]
            result[r][c] = SHAPE[frozenset(dirs)]
            for dr, dc in DIRS.values():
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols and result[nr][nc] == ".":
                    queue.append((nr, nc))
    return result


def print_time(grid: list[list[str]]) -> int:
    """Total print time of every known trace (undamaged or deduced)."""
    total = 0
    for r, row in enumerate(grid):
        for c, tile in enumerate(row):
            if tile in PRINT_TIME:
                total += PRINT_TIME[tile] * (1 + r + 1000 * c)
    return total


def part1(text: str) -> int:
    return print_time(deduce(parse(text)))


# ---------------------------------------------------------------------------
# Part two
# ---------------------------------------------------------------------------


def components_and_stubs(grid: list[list[str]]):
    """Split the remaining ``.`` cells into 4-connected components.

    For each component return ``(cells, stubs)`` where a stub is
    ``(cell, direction)``: ``cell`` is a component cell and ``direction`` is
    the direction it must connect in, because the determined tile on the
    other side points into the component.
    """
    rows, cols = len(grid), len(grid[0])
    seen = [[False] * cols for _ in range(rows)]
    out = []
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] != "." or seen[r][c]:
                continue
            stack = [(r, c)]
            seen[r][c] = True
            comp = []
            while stack:
                cr, cc = stack.pop()
                comp.append((cr, cc))
                for dr, dc in DIRS.values():
                    nr, nc = cr + dr, cc + dc
                    if 0 <= nr < rows and 0 <= nc < cols and not seen[nr][nc] and grid[nr][nc] == ".":
                        seen[nr][nc] = True
                        stack.append((nr, nc))
            stubs = []
            for (cr, cc) in comp:
                for d, (dr, dc) in DIRS.items():
                    nr, nc = cr - dr, cc - dc  # neighbour in direction OPPOSITE[d]
                    if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] not in ".#":
                        if d in CONNECTIONS[grid[nr][nc]]:  # that tile points at (cr, cc)
                            stubs.append(((cr, cc), OPPOSITE[d]))
            out.append((comp, stubs))
    return out


def solve_component(comp: list[tuple[int, int]], stubs: list[tuple[tuple[int, int], str]]) -> list[frozenset]:
    """Enumerate every valid filling of one component.

    A filling is a set of internal edges (pairs of component indices) such
    that every cell connects in exactly its stub directions plus the
    directions of its internal edges (two directions in total), and the
    result is a set of paths (no internal loop).
    """
    n = len(comp)
    idx = {cell: i for i, cell in enumerate(comp)}
    stub_dirs = [set() for _ in range(n)]
    for (cell, d) in stubs:
        stub_dirs[idx[cell]].add(d)
    need = [2 - len(sd) for sd in stub_dirs]  # internal edges required per cell
    if any(nd < 0 for nd in need):
        return []

    # Internal edges: adjacent cells, direction free (not a stub direction) at both ends.
    neighbors = [[] for _ in range(n)]
    edges = []
    for i in range(n):
        r1, c1 = comp[i]
        for j in range(i + 1, n):
            r2, c2 = comp[j]
            if abs(r1 - r2) + abs(c1 - c2) != 1:
                continue
            if r2 == r1 + 1:
                d1, d2 = "D", "U"
            elif r2 == r1 - 1:
                d1, d2 = "U", "D"
            elif c2 == c1 + 1:
                d1, d2 = "R", "L"
            else:
                d1, d2 = "L", "R"
            if d1 in stub_dirs[i] or d2 in stub_dirs[j]:
                continue
            neighbors[i].append(j)
            neighbors[j].append(i)
            edges.append((i, j))

    solutions: list[frozenset] = []
    state = {e: 0 for e in edges}  # 0 undecided, 1 used, 2 excluded
    used_cnt = [0] * n
    avail_cnt = [len(neighbors[v]) for v in range(n)]

    def propagate() -> bool:
        """Arc consistency; returns False on a dead end."""
        changed = True
        while changed:
            changed = False
            # Done cells (>= need internal edges) exclude their remaining edges.
            for v in range(n):
                if used_cnt[v] >= need[v]:
                    for u in neighbors[v]:
                        e = (min(v, u), max(v, u))
                        if state[e] == 0:
                            state[e] = 2
                            avail_cnt[v] -= 1
                            avail_cnt[u] -= 1
                            changed = True
            for v in range(n):
                if used_cnt[v] >= need[v]:
                    continue
                if avail_cnt[v] < need[v] - used_cnt[v]:
                    return False
                if avail_cnt[v] == need[v] - used_cnt[v]:
                    for u in neighbors[v]:
                        e = (min(v, u), max(v, u))
                        if state[e] == 0:
                            if used_cnt[u] >= need[u]:
                                state[e] = 2
                                avail_cnt[v] -= 1
                                avail_cnt[u] -= 1
                            else:
                                state[e] = 1
                                used_cnt[v] += 1
                                used_cnt[u] += 1
                                avail_cnt[v] -= 1
                                avail_cnt[u] -= 1
                            changed = True
        return True

    def connectivity_ok() -> bool:
        """Every chunk of (used + undecided) edges must hold at least 2 stubs.

        Paths end at stubs, so a chunk of cells with fewer than two stubs
        can never be completed into paths.
        """
        parent = list(range(n))
        find = make_find(parent)
        for (u, v) in edges:
            if state[(u, v)] in (0, 1):
                ru, rv = find(u), find(v)
                if ru != rv:
                    parent[ru] = rv
        cnt = {}
        for v in range(n):
            r = find(v)
            cnt[r] = cnt.get(r, 0) + len(stub_dirs[v])
        return all(c >= 2 for c in cnt.values())

    def search() -> None:
        best = -1
        best_avail = 99
        for v in range(n):
            if used_cnt[v] < need[v] and avail_cnt[v] < best_avail:
                best_avail = avail_cnt[v]
                best = v
        if best == -1:
            # All cells satisfied: accept only if no internal loop formed
            # (a loop would be a used-edge component holding zero stubs).
            parent = list(range(n))
            find = make_find(parent)
            for (u, v) in edges:
                if state[(u, v)] == 1:
                    ru, rv = find(u), find(v)
                    if ru != rv:
                        parent[ru] = rv
            cnt = {}
            for v in range(n):
                r = find(v)
                cnt[r] = cnt.get(r, 0) + len(stub_dirs[v])
            if all(c >= 2 for c in cnt.values()):
                solutions.append(frozenset(e for e in edges if state[e] == 1))
            return
        for u in neighbors[best]:
            e = (min(best, u), max(best, u))
            if state[e] != 0:
                continue
            state_save = dict(state)
            used_save = used_cnt[:]
            avail_save = avail_cnt[:]
            state[e] = 1
            used_cnt[best] += 1
            used_cnt[u] += 1
            avail_cnt[best] -= 1
            avail_cnt[u] -= 1
            if propagate() and connectivity_ok():
                search()
            state.clear()
            state.update(state_save)
            used_cnt[:] = used_save
            avail_cnt[:] = avail_save

    if propagate() and connectivity_ok():
        search()
    return solutions


def skeleton_paths(grid: list[list[str]]):
    """The determined tiles form disjoint paths; each has exactly two stubs.

    Returns ``(ordered_cells, stubs)`` per path, where a stub is
    ``(determined_cell, its_direction, component_cell)``.
    """
    rows, cols = len(grid), len(grid[0])
    tile_dirs = {}
    for r in range(rows):
        for c in range(cols):
            t = grid[r][c]
            if t in ".#":
                continue
            for d in CONNECTIONS[t]:
                dr, dc = DIRS[d]
                tile_dirs.setdefault((r, c), []).append((d, (r + dr, c + dc)))

    adj = {}
    for (r, c), ds in tile_dirs.items():
        for d, nb in ds:
            if grid[nb[0]][nb[1]] not in ".#":
                adj.setdefault((r, c), []).append(nb)

    visited = set()
    paths = []
    for start in tile_dirs:
        if start in visited:
            continue
        comp = [start]
        stack = [start]
        visited.add(start)
        while stack:
            cur = stack.pop()
            for nb in adj.get(cur, []):
                if nb not in visited:
                    visited.add(nb)
                    comp.append(nb)
                    stack.append(nb)
        if len(comp) == 1:
            ordered = comp
        else:
            ends = [x for x in comp if len(adj.get(x, [])) <= 1]
            ordered = [ends[0]]
            prev, cur = None, ends[0]
            while len(ordered) < len(comp):
                nxt = [x for x in adj[cur] if x != prev][0]
                ordered.append(nxt)
                prev, cur = cur, nxt
        stubs = []
        for (r, c) in ordered:
            for d, nb in tile_dirs[(r, c)]:
                if grid[nb[0]][nb[1]] == ".":
                    stubs.append(((r, c), d, nb))
        paths.append((ordered, stubs))
    return paths


def build_final(grid: list[list[str]], comps, chosen: list[frozenset]) -> list[list[str]]:
    """Fill every component with its chosen filling and return the full board."""
    final = [row[:] for row in grid]
    for (comp, stubs), sol in zip(comps, chosen):
        n = len(comp)
        dirs = [set() for _ in range(n)]
        for (cell, d) in stubs:
            dirs[comp.index(cell)].add(d)
        for (i, j) in sol:
            r1, c1 = comp[i]
            r2, c2 = comp[j]
            if r2 == r1 + 1:
                d1, d2 = "D", "U"
            elif r2 == r1 - 1:
                d1, d2 = "U", "D"
            elif c2 == c1 + 1:
                d1, d2 = "R", "L"
            else:
                d1, d2 = "L", "R"
            dirs[i].add(d1)
            dirs[j].add(d2)
        for i, cell in enumerate(comp):
            final[cell[0]][cell[1]] = SHAPE[frozenset(dirs[i])]
    return final


def repair(grid: list[list[str]]):
    """Repair every remaining damaged tile into one giant loop.

    Returns ``(comps, chosen)`` where ``chosen[i]`` is the filling used for
    component ``i``; ``build_final(grid, comps, chosen)`` is the answer.
    Raises ``ValueError`` if no (or more than one) single-loop repair exists.
    """
    comps = components_and_stubs(grid)
    spaths = skeleton_paths(grid)
    assert all(len(stubs) == 2 for _, stubs in spaths), "skeleton path without exactly two stubs"

    comp_of_cell = {}
    for ci, (comp, _) in enumerate(comps):
        for cell in comp:
            comp_of_cell[cell] = ci

    # For each component: its stubs as (cell, skeleton_path) pairs (one entry
    # per stub, so a cell holding two stubs appears twice).
    comp_stub_info = {ci: [] for ci in range(len(comps))}
    for spi, (_, stubs) in enumerate(spaths):
        for (_, _, cc) in stubs:
            comp_stub_info[comp_of_cell[cc]].append((cc, spi))

    # All fillings per component, as sets of (skeleton_path, skeleton_path) pairs.
    comp_sols: list[list[frozenset]] = []
    comp_pairs: list[list[frozenset]] = []
    for ci, (comp, stubs) in enumerate(comps):
        sols = solve_component(comp, stubs)
        if not sols:
            raise ValueError("component has no valid filling")
        comp_sols.append(sols)
        stubs_by_cell = {}
        for (cc, spi) in comp_stub_info[ci]:
            stubs_by_cell.setdefault(cc, []).append(spi)
        pairs_list = []
        for sol in sols:
            n = len(comp)
            parent = list(range(n))
            find = make_find(parent)
            for (i, j) in sol:
                parent[find(i)] = find(j)
            groups = {}
            for i in range(n):
                groups.setdefault(find(i), []).append(i)
            pairs = []
            for members in groups.values():
                # The path's endpoints are its stubs (a zero-length path holds
                # both stubs on the same cell).
                ends = []
                for i in members:
                    ends.extend(stubs_by_cell.get(comp[i], []))
                if len(ends) != 2:
                    raise ValueError("filling path without exactly two stub endpoints")
                pairs.append((ends[0], ends[1]))
            pairs_list.append(frozenset(pairs))
        comp_pairs.append(pairs_list)

    # Global search: skeleton paths are the nodes; each filling path is an
    # edge between two nodes.  The final graph must be one single cycle, so
    # a filling may close a loop only if it is the last one and joins
    # everything.
    n_sp = len(spaths)
    order = sorted(range(len(comps)), key=lambda ci: len(comp_pairs[ci]))
    parent = list(range(n_sp))
    find = make_find(parent)
    n_sets = n_sp
    found: list[tuple] = []
    choice = [None] * len(comps)

    def dfs(k: int) -> None:
        nonlocal n_sets
        if k == len(order):
            return
        ci = order[k]
        m = len(comps[ci][1]) // 2
        is_last = k + 1 == len(order)
        for fi, pairs in enumerate(comp_pairs[ci]):
            parent_save = parent[:]
            n_before = n_sets
            for (a, b) in pairs:
                ra, rb = find(a), find(b)
                if ra != rb:
                    parent[ra] = rb
                    n_sets -= 1
            cycles = m - (n_before - n_sets)  # edges that closed a loop
            if is_last:
                if cycles == 1 and n_sets == 1:  # the one final loop
                    choice[ci] = fi
                    found.append(tuple(choice))
                    choice[ci] = None
            elif cycles == 0:  # a loop now would be a separate circuit
                choice[ci] = fi
                dfs(k + 1)
                choice[ci] = None
            parent[:] = parent_save
            n_sets = n_before

    dfs(0)
    if not found:
        raise ValueError("no repair forms a single loop")
    if len(found) > 1:
        raise ValueError(f"ambiguous repair: {len(found)} single-loop solutions")
    chosen = [comp_sols[ci][fi] for ci, fi in enumerate(found[0])]
    return comps, chosen


def part2(text: str) -> int:
    grid = deduce(parse(text))
    return print_time(build_final(grid, *repair(grid)))


def run_examples() -> None:
    example1 = """\
...#..
......
F...F.
L..7..
......
...#..
"""
    repaired1 = deduce(parse(example1))
    assert repaired1 == [
        list(line)
        for line in """\
F-7#F7
L.....
F..JF.
L..7..
F.....
L-J#LJ
""".splitlines()
    ], "example 1: wrong repaired board"
    assert print_time(repaired1) == 290521, "example 1: wrong print time"

    example2 = """\
F-7
|#|
L-J
"""
    assert part1(example2) == 50104, "example 2: wrong print time"

    example3 = """\
..........
.|.F..|...
..|....-..
...L.F-..J
L...#...-.
.....-...|
..7#L..|..
|.........
..||..-.-.
..........
"""
    repaired3 = deduce(parse(example3))
    assert repaired3 == [
        list(line)
        for line in """\
F7F-.....7
|||F..|L..
..||FJL-..
...LJF-..J
L..7#L..-7
F..JF-.F7|
|F7#L..|||
|||F...JLJ
||||..---7
LJLJL----J
""".splitlines()
    ], "example 3: wrong repaired board"
    assert print_time(repaired3) == 1853455, "example 3: wrong print time"

    # Part two: the fully repaired boards and their print times.
    final1 = build_final(deduce(parse(example1)), *repair(deduce(parse(example1))))
    assert final1 == [
        list(line)
        for line in """\
F-7#F7
L7|FJ|
FJLJFJ
L7F7L7
FJ|L7|
L-J#LJ
""".splitlines()
    ], "part 2 example 1: wrong repaired board"
    assert print_time(final1) == 662985, "part 2 example 1: wrong print time"

    final3 = build_final(deduce(parse(example3)), *repair(deduce(parse(example3))))
    assert final3 == [
        list(line)
        for line in """\
F7F-7F7F-7
|||FJ||L7|
||||FJL-J|
|LJLJF---J
L--7#L---7
F--JF-7F7|
|F7#L7||||
|||F7|LJLJ
|||||L---7
LJLJL----J
""".splitlines()
    ], "part 2 example 3: wrong repaired board"
    assert print_time(final3) == 2663193, "part 2 example 3: wrong print time"


if __name__ == "__main__":
    run_examples()

    input_path = Path(__file__).parent.parent.parent / "data/2026/day_09.txt"
    text = input_path.read_text()

    print(f"Part 1: {part1(text)}")
    print(f"Part 2: {part2(text)}")
