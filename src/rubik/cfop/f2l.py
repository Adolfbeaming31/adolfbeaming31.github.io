"""Step 2 — F2L: insert four corner/edge pairs into their slots.

Human F2L is "intuitive": find a corner and its matching edge, pair them up in the
U layer, then insert the pair into its slot — without breaking the cross or the
pairs already solved.

As a search problem, one F2L step is: track the cross edges, the pairs already in
place and the new pair (at most 4 + 6 + 2 = 12 pieces). The goal is "all tracked
pieces home". Everything else may move freely — that freedom is why F2L is so much
shorter than solving piece by piece.

We use IDA* (:func:`rubik.search.ida_star`) with the maximum of small pattern
databases as heuristic:

* the cross database (exact distance for the 4 cross edges),
* one 24×24 database per slot (exact distance for a corner + edge pair).

The pair to solve next is the one with the *shortest* solution — this is what good
solvers do when they "look ahead".
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache

from ..cube import FACE_TURNS
from ..cubie import CubieCube
from ..search import ida_star
from .cross import cross_db
from .pieces import PatternDB, PieceGroup
from .stages import CROSS_EDGES, SLOTS, cross_solved, slot_solved

# Humans rarely turn D during F2L (it disturbs the cross), so we leave it out. This
# keeps solutions natural and shrinks the branching factor from 13.3 to ~11.
F2L_MOVES = tuple(m for m in FACE_TURNS if m[0] != "D")
_MOVE_INDEX = {m: FACE_TURNS.index(m) for m in F2L_MOVES}


@cache
def pair_db(slot: str) -> PatternDB:
    return PatternDB(f"pair_{slot}", SLOTS[slot])


@dataclass
class PairSolution:
    slot: str
    moves: list[str]


def solve_pair(cube: CubieCube, slot: str, solved_slots: list[str], max_depth: int = 12) -> list[str] | None:
    """Shortest move sequence (without D turns) that solves ``slot`` and keeps the cross
    and ``solved_slots`` intact. ``None`` if nothing within ``max_depth``."""
    pieces = CROSS_EDGES + tuple(p for s in solved_slots + [slot] for p in SLOTS[s])
    group = PieceGroup(pieces)
    goal = group.home
    dbs = [(cross_db(), slice(0, 4))]
    for k, s in enumerate(solved_slots + [slot]):
        dbs.append((pair_db(s), slice(4 + 2 * k, 6 + 2 * k)))

    def heuristic(values: tuple[int, ...]) -> int:
        return max(db.distance(values[sl]) for db, sl in dbs)

    def apply(values: tuple[int, ...], move: str) -> tuple[int, ...]:
        return group.apply(values, _MOVE_INDEX[move])

    result = ida_star(group.values(cube), lambda v: v == goal, F2L_MOVES, apply, heuristic, max_depth)
    return result.path


def best_next_pair(cube: CubieCube, solved_slots: list[str]) -> PairSolution:
    """Try every unsolved slot and keep the one with the shortest solution."""
    best: PairSolution | None = None
    for slot in SLOTS:
        if slot in solved_slots:
            continue
        limit = len(best.moves) - 1 if best else 14
        moves = solve_pair(cube, slot, solved_slots, max_depth=limit)
        if moves is not None and (best is None or len(moves) < len(best.moves)):
            best = PairSolution(slot, moves)
    if best is None:
        raise RuntimeError("no F2L pair found within the depth limit")
    return best


def solve_f2l(cube: CubieCube) -> list[PairSolution]:
    """All four pairs, greedily choosing the shortest next pair each time."""
    if not cross_solved(cube):
        raise ValueError("solve the cross first")
    solved = [s for s in SLOTS if slot_solved(cube, s)]
    steps = []
    while len(solved) < 4:
        step = best_next_pair(cube, solved)
        cube = cube.apply(step.moves)
        solved.append(step.slot)
        steps.append(step)
    return steps
