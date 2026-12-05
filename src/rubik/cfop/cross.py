"""Step 1 — the Cross: four D-layer edges home, correctly oriented.

The cross involves only 4 edges, so its state space is tiny:
``12·11·10·9 · 2^4 = 190,080`` states. We BFS the whole space once (a pattern
database) and store the *exact* number of moves each state needs.

With exact distances no search is required: from any state at distance ``d`` there
is always a move leading to distance ``d - 1``. Following such moves gives an
optimal cross — which is at most 8 moves, and 5–6 on average. Good cubers plan the
whole cross during the 15-second inspection; this module shows what "optimal" looks
like so learners can compare.
"""

from __future__ import annotations

from functools import cache

from ..cubie import CubieCube
from .pieces import PatternDB
from .stages import CROSS_EDGES


@cache
def cross_db() -> PatternDB:
    return PatternDB("cross", CROSS_EDGES)


def cross_distance(cube: CubieCube) -> int:
    db = cross_db()
    return db.distance(db.group.values(cube))


def solve_cross(cube: CubieCube) -> list[str]:
    """An optimal sequence of face turns that solves the cross."""
    db = cross_db()
    return db.solve(db.group.values(cube))


def all_optimal_crosses(cube: CubieCube, limit: int = 20) -> list[list[str]]:
    """Alternative optimal crosses: there is rarely just one."""
    db = cross_db()
    return db.all_optimal(db.group.values(cube), limit)
