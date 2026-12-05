"""The hint engine: "what should I do next?"

A player stuck in the middle of a solve can get two very different kinds of help:

1. **The machine's answer** — the shortest move sequence to solve the cube from here.
   * Far from solved (more than ~10 moves): Kociemba's two-phase algorithm gives a
     near-optimal answer in about a second.
   * Close to solved: the optimal IDA* solver is fast enough, so we *prove* the answer
     is shortest. We first ask two-phase for an upper bound ``L``; if ``L`` is small
     the optimal search to depth ``L`` is cheap.
2. **The teacher's answer** — which CFOP stage the player is in and the next step of
   the method. This is the hint that makes the player *better*, not just done.

:func:`hint` returns both, and :func:`best_first_moves` lists every first move that
starts an optimal solution — great for "which turn now?" questions.
"""

from __future__ import annotations

from dataclasses import dataclass

from .cfop.solver import ROTATION_TO_BOTTOM, CfopSolution, Step, solve_cfop
from .cfop.stages import SLOTS, cross_solved, f2l_solved, oll_solved, slot_solved, solved_up_to_auf
from .cube import FACE_TURNS, Cube
from .cubie import CubieCube
from .twophase import optimal_solve, solve

#: An optimal search this deep is always cheap (~0.1 s), even on a far-away cube.
CHEAP_DEPTH = 8
#: Up to this many moves we run the optimal solver (pure Python stays around ~1 s).
OPTIMAL_LIMIT = 10


@dataclass
class Shortest:
    moves: list[str]
    optimal: bool  # True: proven shortest. False: two-phase, near-optimal.


def shortest_solution(cube: Cube | CubieCube, optimal_limit: int = OPTIMAL_LIMIT,
                      timeout: float = 3.0) -> Shortest:
    """The shortest solution we can afford to find.

    1. Optimal IDA* up to :data:`CHEAP_DEPTH` — if it succeeds, done (proven optimal).
    2. Otherwise two-phase gives an upper bound ``L``. Two-phase stops at the first
       solution of at most 20 moves, so ``L`` can be loose for nearly solved cubes.
    3. If ``L <= optimal_limit``, optimal IDA* to depth ``L`` settles it.
    """
    c = CubieCube.from_cube(cube) if isinstance(cube, Cube) else cube
    best = optimal_solve(c, max_depth=CHEAP_DEPTH)
    if best is not None:
        return Shortest(best, optimal=True)
    upper = solve(c, timeout=timeout).moves
    if len(upper) <= optimal_limit:
        best = optimal_solve(c, max_depth=len(upper))
        return Shortest(best if best is not None else upper, optimal=True)
    return Shortest(upper, optimal=False)


def best_first_moves(cube: Cube | CubieCube, max_depth: int = 8) -> tuple[int, list[str]]:
    """``(distance, moves)``: every move that starts *some* optimal solution.

    Only for cubes within ``max_depth`` moves of solved, else ``(-1, [])``.
    """
    c = CubieCube.from_cube(cube) if isinstance(cube, Cube) else cube
    if c == CubieCube():
        return 0, []
    best = optimal_solve(c, max_depth=max_depth)
    if best is None:
        return -1, []
    d = len(best)
    good = []
    for move in FACE_TURNS:
        rest = optimal_solve(c * CubieCube.move(move), max_depth=d - 1)
        if rest is not None and len(rest) == d - 1:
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
        kind = "tối ưu (đã chứng minh ngắn nhất)" if self.shortest.optimal else "gần tối ưu (thuật toán hai pha)"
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
