"""Tracking a few pieces: the state space of one CFOP step.

A human solving the cross does not care about the other 16 pieces. In search terms,
the cross step lives in a much smaller state space: only the positions and
orientations of the 4 cross edges. This *abstraction* is the key to fast step
solvers.

Piece values
------------
We describe one tracked piece by a single number in ``range(24)``:

* corner: ``position * 3 + twist``  (8 positions × 3 twists)
* edge:   ``position * 2 + flip``   (12 positions × 2 flips)

A group of tracked pieces is a tuple of such values, and the tuple can be packed into
one integer ``sum(v_i * 24**i)`` to index a :class:`PatternDB`.

How a move acts on one piece
----------------------------
From ``c' = c * M`` (see :mod:`rubik.cubie`): the piece at position ``j = M.cp[i]``
travels to position ``i`` and gains twist ``M.co[i]``. So each move is a small lookup
table over the 24 piece values — no full cube needed.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache

from ..cube import FACE_TURNS
from ..cubie import CORNER_NAMES, EDGE_NAMES, CubieCube
from ..tables import UNKNOWN, _cached

CORNER, EDGE = "c", "e"
Piece = tuple[str, int]  # ("c", 4) is the DFR corner, ("e", 8) is the FR edge


@cache
def transitions() -> dict[str, list[list[int]]]:
    """``transitions()[kind][move_index][value] -> value after the move``."""
    corner, edge = [], []
    for move in FACE_TURNS:
        m = CubieCube.move(move)
        ct = [0] * 24
        for i in range(8):
            for o in range(3):
                ct[m.cp[i] * 3 + o] = i * 3 + (o + m.co[i]) % 3
        et = [0] * 24
        for i in range(12):
            for o in range(2):
                et[m.ep[i] * 2 + o] = i * 2 + (o + m.eo[i]) % 2
        corner.append(ct)
        edge.append(et)
    return {CORNER: corner, EDGE: edge}


def piece_value(cube: CubieCube, piece: Piece) -> int:
    """Where is ``piece`` and how is it oriented?"""
    kind, k = piece
    if kind == CORNER:
        i = cube.cp.index(k)
        return i * 3 + cube.co[i]
    i = cube.ep.index(k)
    return i * 2 + cube.eo[i]


def home_value(piece: Piece) -> int:
    """The value of ``piece`` when solved (own position, orientation 0)."""
    kind, k = piece
    return k * 3 if kind == CORNER else k * 2


def piece_name(piece: Piece) -> str:
    kind, k = piece
    return CORNER_NAMES[k] if kind == CORNER else EDGE_NAMES[k]


@dataclass(frozen=True)
class PieceGroup:
    """A tuple of tracked pieces with fast move application."""

    pieces: tuple[Piece, ...]

    def values(self, cube: CubieCube) -> tuple[int, ...]:
        return tuple(piece_value(cube, p) for p in self.pieces)

    @property
    def home(self) -> tuple[int, ...]:
        return tuple(home_value(p) for p in self.pieces)

    def apply(self, values: tuple[int, ...], move_index: int) -> tuple[int, ...]:
        t = transitions()
        return tuple(t[kind][move_index][v] for (kind, _), v in zip(self.pieces, values))

    @staticmethod
    def pack(values: tuple[int, ...]) -> int:
        index = 0
        for v in reversed(values):
            index = index * 24 + v
        return index


class PatternDB:
    """Exact distance-to-solved for a small group of pieces (built by BFS, cached).

    With an *exact* distance table a search is no longer needed: from any state,
    some move lowers the distance by one, so greedy descent gives an optimal path.
    """

    def __init__(self, name: str, pieces: tuple[Piece, ...]):
        self.name = name
        self.group = PieceGroup(pieces)
        self.table: bytearray = _cached(f"pdb_{name}", "B", self._build)

    def _build(self) -> bytearray:
        group = self.group
        dist = bytearray([UNKNOWN]) * (24 ** len(group.pieces))
        start = group.home
        dist[group.pack(start)] = 0
        frontier, depth = [start], 0
        while frontier:
            depth += 1
            nxt = []
            for values in frontier:
                for m in range(18):
                    v = group.apply(values, m)
                    i = group.pack(v)
                    if dist[i] == UNKNOWN:
                        dist[i] = depth
                        nxt.append(v)
            frontier = nxt
        return dist

    def distance(self, values: tuple[int, ...]) -> int:
        return self.table[self.group.pack(values)]

    def solve(self, values: tuple[int, ...]) -> list[str]:
        """One optimal move sequence by greedy descent on the exact distances."""
        path = []
        d = self.distance(values)
        while d > 0:
            for m in range(18):
                v = self.group.apply(values, m)
                if self.distance(v) == d - 1:
                    path.append(FACE_TURNS[m])
                    values, d = v, d - 1
                    break
        return path

    def all_optimal(self, values: tuple[int, ...], limit: int = 50) -> list[list[str]]:
        """Every optimal sequence (up to ``limit``) — useful to show alternatives."""
        out: list[list[str]] = []

        def walk(v: tuple[int, ...], d: int, path: list[str]) -> None:
            if len(out) >= limit:
                return
            if d == 0:
                out.append(list(path))
                return
            for m in range(18):
                if path and path[-1][0] == FACE_TURNS[m][0]:
                    continue
                w = self.group.apply(v, m)
                if self.distance(w) == d - 1:
                    path.append(FACE_TURNS[m])
                    walk(w, d - 1, path)
                    path.pop()

        walk(values, self.distance(values), [])
        return out

