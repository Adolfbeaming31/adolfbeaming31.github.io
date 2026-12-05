"""The hint engine: "what should I do next?"

A player stuck in the middle of a solve can get two very different kinds of help:

1. **The machine's answer** — the shortest move sequence to solve the cube from here,
   found by squeezing it between two bounds within a fixed *time budget*:
   * an **upper bound** — two-phase finds *some* short solution almost instantly;
   * a **lower bound** — optimal IDA* proves, depth after depth, "nothing shorter
     than d exists". If it reaches the upper bound in time, the answer is proven
     optimal; otherwise we keep the two-phase answer and say honestly how far from
     optimal it can be.

   Why a budget and not a depth limit? The cost of a proof depends on how well the
   pattern databases see the state, not only on its distance. A last-layer (PLL)
   state looks "almost solved" to them — no twist, no flip, middle edges home — so
   proving a 14-move E-perm optimal means exhausting the tree 13 moves deep: tens of
   seconds in the browser, minutes in Python, even though a random cube 20 moves away
   is dismissed in a fraction of a second. A deadline bounds the wait for every state.
2. **The teacher's answer** — which CFOP stage the player is in and the next step of
   the method. This is the hint that makes the player *better*, not just done.

:func:`hint` returns both, and :func:`best_first_moves` lists every first move that
starts an optimal solution — great for "which turn now?" questions.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

from .cfop.solver import ROTATION_TO_BOTTOM, CfopSolution, Step, solve_cfop
from .cfop.stages import SLOTS, cross_solved, f2l_solved, oll_solved, slot_solved, solved_up_to_auf
from .cube import FACE_TURNS, Cube
from .cubie import CubieCube
from .twophase import optimal_search, prepare_tables, solve

#: Seconds allowed for proving a hint optimal (pure Python is ~30x slower than the
#: browser engine, which uses 1.5 s).
SHORTEST_BUDGET = 3.0
#: Seconds allowed for listing every optimal first move.
BEST_FIRST_BUDGET = 3.0


@dataclass
class Shortest:
    moves: list[str]
    optimal: bool         # True: proven shortest. False: two-phase, near-optimal.
    lower_bound: int = 0  # proven: no solution shorter than this exists


def shortest_solution(cube: Cube | CubieCube, budget: float = SHORTEST_BUDGET) -> Shortest:
    """The shortest solution we can find within ``budget`` seconds.

    1. Upper bound: two-phase (first solution of at most 20 moves, usually instant).
    2. IDA* up to that length, until the deadline. Finishing means it found a shortest
       solution (at worst one as long as the upper bound): proven optimal.
    3. Out of time: keep the two-phase solution, with the lower bound IDA* proved.
    """
    c = CubieCube.from_cube(cube) if isinstance(cube, Cube) else cube
    if c == CubieCube():
        return Shortest([], optimal=True, lower_bound=0)
    prepare_tables()  # the budget is for searching, not for a one-off table build
    deadline = time.monotonic() + budget
    upper = solve(c, timeout=budget).moves
    result = optimal_search(c, max_depth=len(upper), deadline=deadline)
    if result.path is not None:
        return Shortest(result.path, optimal=True, lower_bound=len(result.path))
    return Shortest(upper, optimal=False, lower_bound=result.lower_bound)


def best_first_moves(cube: Cube | CubieCube, max_depth: int = 8,
                     budget: float | None = None) -> tuple[int, list[str]]:
    """``(distance, moves)``: every move that starts *some* optimal solution.

    Only for cubes within ``max_depth`` moves of solved (and only if the 19 searches
    finish within ``budget`` seconds), else ``(-1, [])`` — a partial list would
    wrongly suggest that the missing moves are not optimal.
    """
    c = CubieCube.from_cube(cube) if isinstance(cube, Cube) else cube
    if c == CubieCube():
        return 0, []
    prepare_tables()
    deadline = None if budget is None else time.monotonic() + budget
    best = optimal_search(c, max_depth=max_depth, deadline=deadline)
    if best.path is None:
        return -1, []
    d = len(best.path)
    good = []
    for move in FACE_TURNS:
        rest = optimal_search(c * CubieCube.move(move), max_depth=d - 1, deadline=deadline)
        if rest.timed_out:
            return -1, []
        if rest.path is not None:
            good.append(move)
    return d, good


def cfop_stage(cube: Cube | CubieCube) -> str:
    """Name of the CFOP stage the cube is in (cross on D)."""
    c = CubieCube.from_cube(cube) if isinstance(cube, Cube) else cube
    if c == CubieCube():
        return "Solved"
    if not cross_solved(c):
        return "Cross"
    if not f2l_solved(c):
        done = sum(slot_solved(c, s) for s in SLOTS)
        return f"F2L ({done}/4)"
    if not oll_solved(c):
        return "OLL"
    if not solved_up_to_auf(c):
        return "PLL"
    return "AUF"


@dataclass
class Hint:
    stage: str
    next_step: Step | None   # the next CFOP step (None when solved)
    shortest: Shortest
    cfop: CfopSolution | None

    def text(self) -> str:
        if self.stage == "Solved":
            return "Khối Rubik đã được giải xong!"
        kind = ("tối ưu (đã chứng minh ngắn nhất)" if self.shortest.optimal else
                f"gần tối ưu (thuật toán hai pha; chắc chắn cần ít nhất {self.shortest.lower_bound} nước)")
        lines = [f"Giai đoạn hiện tại: {self.stage}"]
        if self.cfop and self.cfop.steps[0].stage == "Rotation":
            lines.append(f"Trước tiên: {self.cfop.steps[0].explanation}")
        if self.next_step is not None and self.next_step.stage != "Rotation":
            lines.append(f"Bước CFOP tiếp theo — {self.next_step.title}: {' '.join(self.next_step.moves)}")
            lines.append(f"  {self.next_step.explanation}")
        elif self.next_step is not None:
            following = next((s for s in self.cfop.steps[1:] if s.moves), None)
            if following is not None:
                lines.append(f"Bước CFOP tiếp theo — {following.title}: {' '.join(following.moves)}")
                lines.append(f"  {following.explanation}")
        lines.append(f"Lời giải ngắn nhất tìm được ({len(self.shortest.moves)} nước, {kind}; giữ nguyên hướng cầm hiện tại):")
        lines.append("  " + " ".join(self.shortest.moves))
        return "\n".join(lines)


def hint(cube: Cube, cross_face: str = "D") -> Hint:
    """Both kinds of help for the cube in hand.

    :param cross_face: the face holding the player's cross colour (D by default).
    """
    stage = cfop_stage(cube.apply(ROTATION_TO_BOTTOM[cross_face]))
    if stage == "Solved":
        return Hint(stage, None, Shortest([], True), None)
    cfop = solve_cfop(cube, cross_face=cross_face)
    next_step = next((s for s in cfop.steps if s.moves), None)
    return Hint(stage, next_step, shortest_solution(cube), cfop)
