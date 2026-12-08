from collections import defaultdict, deque
from pathlib import Path


def parse_grid(text: str) -> dict[int, set[int]]:
    """Parse the instruction manual into an undirected adjacency map.

    Each line has the form: ``ID-conn1,conn2,...``
    """
    adj: dict[int, set[int]] = defaultdict(set)
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        node_part, conn_part = line.split("-", 1)
        node = int(node_part)
        for c in conn_part.split(","):
            c = c.strip()
            if c:
                neighbor = int(c)
                adj[node].add(neighbor)
                adj[neighbor].add(node)
    return adj


def bfs(start: int, adj: dict[int, set[int]]) -> dict[int, int]:
    """BFS distances from ``start`` over the undirected grid."""
    dist = {start: 0}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        for nb in adj[node]:
            if nb not in dist:
                dist[nb] = dist[node] + 1
                queue.append(nb)
    return dist


def solve_part1(text: str) -> int:
    """ID of the light exactly in the middle of the grid.

    The grid is square; the centre is the unique node equidistant from all
    four corners (degree-2 nodes).
    """
    adj = parse_grid(text)
    corners = [n for n, nbrs in adj.items() if len(nbrs) == 2]
    assert len(corners) == 4, f"Expected 4 corners, got {len(corners)}"

    distances = [bfs(c, adj) for c in corners]

    for node in adj:
        d = [dist[node] for dist in distances]
        if len(set(d)) == 1:
            return node
    raise ValueError("No equidistant centre found")


def reconstruct_grid(adj: dict[int, set[int]]) -> list[list[int]]:
    """Rebuild the 2-D grid layout from the adjacency map.

    Returns a list of lists where ``grid[r][c]`` is the light ID at
    row ``r``, column ``c`` (0-indexed).
    """
    n = int(len(adj) ** 0.5)
    corners = [node for node, nbrs in adj.items() if len(nbrs) == 2]
    c0 = corners[0]

    def trace_edge(start: int, first: int) -> list[int]:
        """Walk along the perimeter from a corner, following only
        edge/corner nodes (degree <= 3)."""
        path = [start, first]
        prev, curr = start, first
        while len(adj[curr]) == 3:
            candidates = [nb for nb in adj[curr] if nb != prev and len(adj[nb]) <= 3]
            curr = candidates[0]
            path.append(curr)
            prev = path[-2]
        return path

    nbrs = list(adj[c0])
    edge1 = trace_edge(c0, nbrs[0])  # top row
    edge2 = trace_edge(c0, nbrs[1])  # left column

    grid = [[-1] * n for _ in range(n)]
    for i, node in enumerate(edge1):
        grid[0][i] = node
    for i, node in enumerate(edge2):
        grid[i][0] = node

    assigned: set[int] = set()
    for i in range(n):
        assigned.add(grid[0][i])
        assigned.add(grid[i][0])

    # Fill interior: each cell (r,c) is the unique unassigned neighbour of (r-1,c)
    for r in range(1, n):
        for c in range(1, n):
            above = grid[r - 1][c]
            for nb in adj[above]:
                if nb not in assigned:
                    grid[r][c] = nb
                    assigned.add(nb)
                    break

    assert all(grid[r][c] != -1 for r in range(n) for c in range(n))
    return grid


def solve_part2(
    text: str,
    targets: dict[int, tuple[int, int]],
    target_light: int,
) -> tuple[int, int]:
    """Find the coordinates of ``target_light`` after orienting the grid so
    that lights 1, 2, 3 land at the given target coordinates.

    Tries all 8 symmetries of the square (4 rotations x 2 flips) plus a
    translation offset.
    """
    adj = parse_grid(text)
    grid = reconstruct_grid(adj)
    n = len(grid)

    # Map light ID -> (row, col) in the reconstructed grid
    pos: dict[int, tuple[int, int]] = {}
    for r in range(n):
        for c in range(n):
            pos[grid[r][c]] = (r, c)

    # The 8 symmetry transformations of an n x n square
    transforms = [
        lambda r, c: (r, c),                # identity
        lambda r, c: (c, n - 1 - r),        # rotate 90° CW
        lambda r, c: (n - 1 - r, n - 1 - c),  # rotate 180°
        lambda r, c: (n - 1 - c, r),        # rotate 270° CW
        lambda r, c: (r, n - 1 - c),        # flip horizontal
        lambda r, c: (n - 1 - r, c),        # flip vertical
        lambda r, c: (c, r),                # transpose (flip main diagonal)
        lambda r, c: (n - 1 - c, n - 1 - r),  # anti-transpose
    ]

    for t_func in transforms:
        t1 = t_func(*pos[1])
        t2 = t_func(*pos[2])
        t3 = t_func(*pos[3])

        ox = targets[1][0] - t1[0]
        oy = targets[1][1] - t1[1]

        if (ox + t2[0], oy + t2[1]) == targets[2] and (ox + t3[0], oy + t3[1]) == targets[3]:
            t = t_func(*pos[target_light])
            return (ox + t[0], oy + t[1])

    raise ValueError("No valid transformation found")


def run_examples() -> None:
    example_input = """7-8
6-9,8
1-4,6
5-7,6,2
9-2,4
3-1
8-3"""
    # Part 1
    result = solve_part1(example_input)
    assert result == 6, f"Part 1: Expected 6, got {result}"

    # Part 2
    result = solve_part2(example_input, {1: (11, 20), 2: (10, 22), 3: (12, 20)}, 7)
    assert result == (12, 22), f"Part 2: Expected (12, 22), got {result}"


if __name__ == "__main__":
    run_examples()

    input_path = Path(__file__).parent.parent.parent / "data/2026/day_06.txt"
    text = input_path.read_text()
    print(f"Part 1: {solve_part1(text)}")
    p2 = solve_part2(text, {1: (47, 30), 2: (29, 59), 3: (56, 35)}, 2026)
    print(f"Part 2: {p2[0]},{p2[1]}")
