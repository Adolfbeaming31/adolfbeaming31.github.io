"""Kociemba's two-phase algorithm, and an optimal IDA* solver.

The problem
-----------
God's number is 20: every state can be solved in at most 20 face turns. But a
plain IDA* to depth 20 with branching factor 13.35 is hopeless in Python.

The idea (Herbert Kociemba, 1992)
---------------------------------
Split the journey in two through the subgroup ::

    G1 = <U, D, R2, L2, F2, B2>

States in G1 have no corner twist, no edge flip, and the four middle-layer edges in
the middle layer. Then:

* **Phase 1** — reach G1 with any of the 18 moves. The phase-1 state space has only
  2187 · 2048 · 495 ≈ 2.2·10^9 states and needs at most 12 moves.
* **Phase 2** — solve the cube using only the 10 moves of G1. The phase-2 space has
  8! · 8! · 4! / 2 ≈ 1.95·10^10 states and needs at most 18 moves.

Both phases are IDA* searches with the pattern databases of :mod:`rubik.tables` as
heuristics. The first solution is usually ~22–25 moves. Then the solver keeps
looking: it tries *longer* phase-1 solutions, because a slightly longer phase 1 can
lead to a much shorter phase 2. That is why the algorithm improves with time.

The optimal solver
------------------
:func:`optimal_solve` runs a single IDA* on the whole cube, reusing
:func:`rubik.search.ida_star`, with the maximum of several pattern databases as
heuristic. It truly finds a shortest solution, but in pure Python only for states
that are roughly 11 moves or closer to solved — perfect for hints near the end.
Give it a ``deadline`` and it becomes an *anytime* search: it stops when time is up
and reports the lower bound it proved (see :func:`optimal_search`).
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from . import coords
from .cube import FACE_TURNS, Cube
from .cubie import CubieCube
from .search import SearchResult, ida_star
from .tables import (
    SLICE_SOLVED_COMB,
    move_table,
    phase2_tables,
    pruning_table,
    slice_move_table,
)

# Face index (0..5 for U R F D L B) of every move index 0..17.
_FACE = [m // 3 for m in range(18)]
# Opposite faces commute; allow them only as U-D, R-L, F-B (index difference 3).
_PHASE2_MOVE_INDEX = [FACE_TURNS.index(m) for m in coords.PHASE2_MOVES]
_PHASE2_FACE = [_FACE[m] for m in _PHASE2_MOVE_INDEX]


def _redundant(last_face: int, face: int) -> bool:
    """Same face twice, or an opposite pair in the "wrong" order (see search.is_redundant)."""
    return last_face == face or last_face == face + 3


@dataclass
class Solution:
    """A two-phase solution, split into its phases for teaching purposes."""

    phase1: list[str] = field(default_factory=list)
    phase2: list[str] = field(default_factory=list)

    @property
    def moves(self) -> list[str]:
        return self.phase1 + self.phase2

    def __len__(self) -> int:
        return len(self.phase1) + len(self.phase2)


class _Stop(Exception):
    """Raised to unwind the recursion once we are satisfied (or out of time)."""


class TwoPhaseSolver:
    """One solving session: holds the tables, the best solution so far and the clock."""

    def __init__(self, cube: CubieCube, target_length: int, timeout: float, max_length: int):
        self.cube = cube
        self.target_length = target_length
        self.deadline = time.monotonic() + timeout
        self.best: Solution | None = None
        self.max_length = max_length
        self.nodes = 0
        # Phase-1 tables
        self.twist_move = move_table("twist")
        self.flip_move = move_table("flip")
        self.slice_move = slice_move_table()
        self.prune_twist = pruning_table("phase1_twist")
        self.prune_flip = pruning_table("phase1_flip")
        # Phase-2 tables
        self.sp_move, self.cp_move, self.ep_move = phase2_tables()
        self.prune_cp = pruning_table("phase2_corners")
        self.prune_ep = pruning_table("phase2_edges")

    # -- phase 1 ------------------------------------------------------------------------
    def h1(self, twist: int, flip: int, slc: int) -> int:
        return max(self.prune_twist[slc * 2187 + twist], self.prune_flip[slc * 2048 + flip])

    def run(self) -> Solution:
        c = self.cube
        twist, flip = coords.twist(c), coords.flip(c)
        slc = coords.edge_subset(c, coords.SLICE_EDGES) // 24
        path: list[int] = []
        try:
            # Iterative deepening on the phase-1 length: 0, 1, 2, ...
            for depth in range(self.h1(twist, flip, slc), self.max_length + 1):
                if self.best and depth >= len(self.best):
                    break  # phase 2 would need a negative length
                self.phase1(twist, flip, slc, depth, -1, path)
        except _Stop:
            pass
        return self.best or Solution()

    def phase1(self, twist: int, flip: int, slc: int, togo: int, last_face: int, path: list[int]) -> None:
        if togo == 0:
            # In G1 (the heuristic guarantees it when togo reaches 0). Phase-1 paths that
            # end with a G1 move are skipped: the shorter path without it was tried earlier.
            if not path or path[-1] not in _PHASE2_MOVE_INDEX:
                self.start_phase2(path)
            return
        self.nodes += 1
        if self.nodes & 0x3FF == 0 and time.monotonic() > self.deadline and self.best:
            raise _Stop
        for m in range(18):
            face = _FACE[m]
            if _redundant(last_face, face):
                continue
            t = self.twist_move[twist * 18 + m]
            f = self.flip_move[flip * 18 + m]
            s = self.slice_move[slc * 18 + m]
            h = self.h1(t, f, s)
            # Prune if G1 is out of reach, and also if we hit G1 too early (h == 0 with
            # moves left): such paths only leave G1 to come back later.
            if h >= togo or (h == 0 and togo > 1):
                continue
            path.append(m)
            self.phase1(t, f, s, togo - 1, face, path)
            path.pop()

    # -- phase 2 ------------------------------------------------------------------------
    def start_phase2(self, path1: list[int]) -> None:
        c = self.cube.apply([FACE_TURNS[m] for m in path1])
        cp, ep = coords.corners(c), coords.ud_edges(c)
        sp = coords.edge_subset(c, coords.SLICE_EDGES) - SLICE_SOLVED_COMB * 24
        limit = (len(self.best) if self.best else self.max_length + 1) - len(path1) - 1
        last_face = _FACE[path1[-1]] if path1 else -1
        h = max(self.prune_cp[sp * 40320 + cp], self.prune_ep[sp * 40320 + ep])
        path2: list[int] = []
        for depth in range(h, limit + 1):
            if self.phase2(cp, ep, sp, depth, last_face, path2):
                self.best = Solution(
                    [FACE_TURNS[m] for m in path1],
                    [coords.PHASE2_MOVES[k] for k in path2],
                )
                if len(self.best) <= self.target_length:
                    raise _Stop
                return

    def phase2(self, cp: int, ep: int, sp: int, togo: int, last_face: int, path: list[int]) -> bool:
        if togo == 0:
            return cp == 0 and ep == 0 and sp == 0
        self.nodes += 1
        for k in range(10):
            face = _PHASE2_FACE[k]
            if _redundant(last_face, face):
                continue
            ncp = self.cp_move[cp * 10 + k]
            nep = self.ep_move[ep * 10 + k]
            nsp = self.sp_move[sp * 10 + k]
            if max(self.prune_cp[nsp * 40320 + ncp], self.prune_ep[nsp * 40320 + nep]) >= togo:
                continue
            path.append(k)
            if self.phase2(ncp, nep, nsp, togo - 1, face, path):
                return True
            path.pop()
        return False


def _as_cubie(cube: CubieCube | Cube) -> CubieCube:
    c = CubieCube.from_cube(cube) if isinstance(cube, Cube) else cube
    c.verify()  # never search for a solution that does not exist
    return c


def solve(cube: CubieCube | Cube, target_length: int = 20, timeout: float = 3.0,
          max_length: int = 30) -> Solution:
    """Solve with the two-phase algorithm.

    :param target_length: stop as soon as a solution this short is found
    :param timeout:       otherwise keep improving for at most this many seconds
                          (the first solution is always returned, even if late)
    """
    c = _as_cubie(cube)
    if c == CubieCube():
        return Solution()
    return TwoPhaseSolver(c, target_length, timeout, max_length).run()


# ---------------------------------------------------------------------------
# Optimal solver: one IDA* over the whole cube
# ---------------------------------------------------------------------------

_OPTIMAL_COORDS = ("twist", "flip", "slice_sorted", "u_edges", "d_edges", "corners")
_OPTIMAL_PRUNING = ("phase1_twist", "phase1_flip", "corners", "u_edges", "d_edges")


def prepare_tables() -> None:
    """Load (or build) every table the solvers use.

    Call this *before* starting a clock: a time budget is meant for searching, and the
    one-off table build must not eat it.
    """
    for name in _OPTIMAL_COORDS:
        move_table(name)
    slice_move_table()
    phase2_tables()
    for name in _OPTIMAL_PRUNING + ("phase2_corners", "phase2_edges"):
        pruning_table(name)


def optimal_solve(cube: CubieCube | Cube, max_depth: int = 11, deadline: float | None = None) -> list[str] | None:
    """A shortest solution (half-turn metric), or ``None`` if longer than ``max_depth``
    (or not found before ``deadline``)."""
    return optimal_search(cube, max_depth, deadline).path


def optimal_search(cube: CubieCube | Cube, max_depth: int = 11, deadline: float | None = None) -> SearchResult:
    """IDA* over the whole cube; the result also carries the proven lower bound.

    The state is the 6-tuple of coordinates in ``_OPTIMAL_COORDS``; together they
    determine the cube completely. The heuristic is the maximum of five pattern
    databases — a maximum of admissible heuristics is admissible. A stronger heuristic
    only prunes more: the solution found (the first optimal one in move order) is the
    same.
    """
    c = _as_cubie(cube)
    tables = [move_table(name) for name in _OPTIMAL_COORDS]
    p_twist, p_flip, p_corners, p_u, p_d = (pruning_table(n) for n in _OPTIMAL_PRUNING)
    goal = tuple(coords.SOLVED[name] for name in _OPTIMAL_COORDS)

    def apply(state: tuple[int, ...], move: str) -> tuple[int, ...]:
        m = FACE_TURNS.index(move)
        return tuple(t[v * 18 + m] for t, v in zip(tables, state))

    def heuristic(state: tuple[int, ...]) -> int:
        twist, flip, slice_sorted, u_edges, d_edges, corners = state
        slc = slice_sorted // 24
        return max(p_twist[slc * 2187 + twist], p_flip[slc * 2048 + flip], p_corners[corners],
                   p_u[u_edges], p_d[d_edges])

    start = tuple(coords.COORDS[name].get(c) for name in _OPTIMAL_COORDS)
    return ida_star(start, lambda s: s == goal, FACE_TURNS, apply, heuristic, max_depth, deadline)
