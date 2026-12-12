"""Day 12: Unfathomable Workshop.

The workshop is a single room ``T`` deployed in *recursive* mode.  A recursive
deployment of a room is its name-diagram (a ``B x B`` grid of room names); a
*mundane* deployment is its wall/floor diagram (a ``B x B`` grid of ``#``/``.``).

The fully-expanded workshop is obtained by:

  1. starting from the recursive deployment of ``T`` (a ``B x B`` name grid),
  2. performing 8 recursive expansions (each replaces every name by that
     room's ``B x B`` name-diagram), and
  3. deploying every remaining room in mundane mode.

The result is a ``B^10 x B^10`` wall/floor grid -- far too large to build -- so
we exploit its self-similarity.

Self-similar model
------------------
Let ``C_K^(s)`` be the cell grid produced by ``K`` tiling levels starting from
room ``s``: ``C_0^(s)`` is the single ``B x B`` mundane diagram of ``s`` and
``C_K^(s)`` is a ``B x B`` array of the ``C_{K-1}^(R_s[a][b])`` super-blocks.
The workshop after 8 expansions is ``C_9^(T)``.

Each room has exactly one opening on each of its four walls, so a room is a
little "gadget" with four ports (W/E/N/S).  Two rooms sharing a wall are
connected through that wall iff their openings line up (in this input every
opening sits at the centre of its wall, so they always do).

We compute, for every room ``s`` and every pair of sides ``(in, out)``::

    M(K, s, in, out) = the minimum, over the boundary rows, of the shortest
                       path from side ``in`` to side ``out`` of ``C_K^(s)``.

``M`` is built bottom-up.  ``M(0, s, in, out)`` is the shortest path between
the two ports inside the single ``B x B`` room.  For ``K >= 1`` we run a
Dijkstra over the ``B x B`` "port graph" whose nodes are ``(cell, side)``: a
within-cell edge ``(a,b,X) -> (a,b,Y)`` costs ``M(K-1, R_s[a][b], X, Y)`` and
an interface edge to the neighbouring cell costs 1 (or is absent if the two
openings do not align).  The optimal path is self-similar, so the per-sub-block
optimal rows line up across interfaces; this is validated against a brute force
on small expansion counts in the tests.

The answer is ``M(9, T, left, right)``.
"""

import heapq
import re
from collections import deque
from pathlib import Path

SIDES = (0, 1, 2, 3)  # 0=W(left) 1=E(right) 2=N(top) 3=S(bottom)
OPP = {0: 1, 1: 0, 2: 3, 3: 2}
INF = float("inf")


def parse_rooms(text: str) -> dict[str, dict]:
    """Parse the schematic into ``{name: {"rec": [...], "mund": [...]}}``.

    Each room is ``Room "X":`` followed by a blank line, a ``B x B`` grid of
    room names (recursive mode), a blank line and a ``B x B`` grid of
    ``#``/``.`` (mundane mode).
    """
    rooms: dict[str, dict] = {}
    lines = text.splitlines()
    i, n = 0, len(lines)
    while i < n:
        m = re.match(r'Room "(\w+)":', lines[i].strip())
        if not m:
            i += 1
            continue
        name = m.group(1)
        i += 1
        while i < n and not lines[i].strip():
            i += 1
        rec = []
        while i < n and lines[i].strip():
            rec.append(lines[i].strip())
            i += 1
        while i < n and not lines[i].strip():
            i += 1
        mund = []
        while i < n and lines[i].strip():
            mund.append(lines[i].strip())
            i += 1
        rooms[name] = {"rec": rec, "mund": mund}
    return rooms


class Workshop:
    """Self-similar shortest-path solver for a parsed schematic."""

    def __init__(self, rooms: dict[str, dict]):
        self.rooms = rooms
        self.B = len(next(iter(rooms.values()))["rec"])
        self._validate()
        # openings: (W_row, E_row, N_col, S_col)
        self.open = {
            s: (
                [i for i in range(self.B) if r["mund"][i][0] == "."][0],
                [i for i in range(self.B) if r["mund"][i][self.B - 1] == "."][0],
                r["mund"][0].index("."),
                r["mund"][self.B - 1].index("."),
            )
            for s, r in rooms.items()
        }
        self._internal = {
            s: [self._internal_dist(s, i, o) for i in SIDES for o in SIDES]
            for s in rooms
        }

    def _validate(self) -> None:
        b = self.B
        for s, r in self.rooms.items():
            assert len(r["rec"]) == b and all(len(x) == b for x in r["rec"]), s
            assert len(r["mund"]) == b and all(len(x) == b for x in r["mund"]), s
            d = r["mund"]
            assert d[0].count(".") == 1 and d[b - 1].count(".") == 1, s
            assert sum(1 for i in range(b) if d[i][0] == ".") == 1, s
            assert sum(1 for i in range(b) if d[i][b - 1] == ".") == 1, s
        rec_chars = set("".join("".join(r["rec"]) for r in self.rooms.values()))
        assert rec_chars <= set(self.rooms), f"undefined rooms: {rec_chars - set(self.rooms)}"

    def _internal_dist(self, s: str, X: int, Y: int) -> int:
        """Shortest path inside room ``s`` between ports ``X`` and ``Y``."""
        if X == Y:
            return 0
        d = self.rooms[s]["mund"]
        w, e, n, so = self.open[s]
        port = {0: (w, 0), 1: (e, self.B - 1), 2: (0, n), 3: (self.B - 1, so)}
        sr, sc = port[X]
        tr, tc = port[Y]
        dist = {(sr, sc): 0}
        q = deque([(sr, sc)])
        while q:
            r, c = q.popleft()
            if (r, c) == (tr, tc):
                return dist[(r, c)]
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < self.B and 0 <= nc < self.B and d[nr][nc] == "." and (nr, nc) not in dist:
                    dist[(nr, nc)] = dist[(r, c)] + 1
                    q.append((nr, nc))
        return INF

    def _neighbor(self, a, b, side):
        if side == 0:
            return (a, b - 1) if b > 0 else None
        if side == 1:
            return (a, b + 1) if b < self.B - 1 else None
        if side == 2:
            return (a - 1, b) if a > 0 else None
        return (a + 1, b) if a < self.B - 1 else None

    def _interface_cost(self, s, a, b, side) -> int:
        """Cost to cross from cell (a,b) to its neighbour in direction ``side``."""
        nb = self._neighbor(a, b, side)
        if nb is None:
            return INF
        o1 = self.open[self.rooms[s]["rec"][a][b]]
        o2 = self.open[self.rooms[s]["rec"][nb[0]][nb[1]]]
        if side == 0:
            return 1 if o1[0] == o2[1] else INF
        if side == 1:
            return 1 if o1[1] == o2[0] else INF
        if side == 2:
            return 1 if o1[2] == o2[3] else INF
        return 1 if o1[3] == o2[2] else INF

    def _boundary_ports(self, side):
        b = self.B
        if side == 0:
            return [a * b * 4 for a in range(b)]                        # (a, 0, 0)
        if side == 1:
            return [(a * b + b - 1) * 4 + 1 for a in range(b)]          # (a, b-1, 1)
        if side == 2:
            return [bb * 4 + 2 for bb in range(b)]                      # (0, bb, 2)
        return [((b - 1) * b + bb) * 4 + 3 for bb in range(b)]          # (b-1, bb, 3)

    def _dijkstra(self, s, in_side, mprev):
        """Distance array from every boundary port on ``in_side`` (B x B port graph)."""
        b = self.B
        size = b * b * 4
        dist = [INF] * size
        pq = []
        for v in self._boundary_ports(in_side):
            dist[v] = 0
            pq.append((0, v))
        heapq.heapify(pq)
        rec = self.rooms[s]["rec"]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            cell = u // 4
            side = u % 4
            a, bb = divmod(cell, b)
            base = cell * 4
            t = rec[a][bb]
            for Y in SIDES:
                if Y == side:
                    continue
                w = mprev[t][side * 4 + Y]
                if w >= INF:
                    continue
                v = base + Y
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd
                    heapq.heappush(pq, (nd, v))
            w = self._interface_cost(s, a, bb, side)
            if w < INF:
                na, nb = self._neighbor(a, bb, side)
                v = (na * b + nb) * 4 + OPP[side]
                nd = d + w
                if nd < dist[v]:
                    dist[v] = nd
                    heapq.heappush(pq, (nd, v))
        return dist

    def fewest_steps(self, expansions: int) -> int:
        """Fewest steps from the left wall to the right wall after ``expansions``.

        This is ``M(expansions + 1, T, left, right)``.
        """
        rooms = list(self.rooms)
        m = {s: self._internal[s][:] for s in rooms}  # K = 0
        for _ in range(expansions + 1):
            nxt = {}
            for s in rooms:
                dists = [self._dijkstra(s, in_side, m) for in_side in SIDES]
                row = []
                for in_side in SIDES:
                    for out_side in SIDES:
                        row.append(min(dists[in_side][v] for v in self._boundary_ports(out_side)))
                nxt[s] = row
            m = nxt
        return m["T"][0 * 4 + 1]


def solve(text: str, expansions: int = 8) -> int:
    return Workshop(parse_rooms(text)).fewest_steps(expansions)


EXAMPLE = """Room "T":

92tt9
2929t
TTt2T
ttt29
99t9t

##.##
##..#
..#..
#...#
##.##


Room "t":

t9tt9
9t2tt
t9t9t
tt22t
9tt29

##.##
##..#
..#..
#..##
##.##


Room "9":

92229
ttt9t
t2ttt
t9t29
9tt9t

##.##
###.#
..#..
#.###
##.##


Room "2":

92299
222t2
222t2
9t222
29229

##.##
#..##
..#..
##..#
##.##
"""


def run_examples() -> None:
    # 0 recursive expansions -> 25x25 map -> 40 steps (from the statement).
    got0 = solve(EXAMPLE, expansions=0)
    assert got0 == 40, f"0-expansion example failed: expected 40, got {got0}"
    # 8 recursive expansions -> 5^10 x 5^10 map -> 19472200 steps.
    got8 = solve(EXAMPLE, expansions=8)
    assert got8 == 19472200, f"8-expansion example failed: expected 19472200, got {got8}"


if __name__ == "__main__":
    run_examples()

    input_path = Path(__file__).parent.parent.parent / "data/2026/day_12.txt"
    text = input_path.read_text()
    print(f"Part 1: {solve(text, expansions=8)}")
