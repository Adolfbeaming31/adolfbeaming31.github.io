"""Generic search engines over an implicit state space.

Modeling a puzzle as a graph
----------------------------
* **nodes**  = states (any hashable value: a facelet string, a tuple of coordinates ...)
* **edges**  = moves; ``apply(state, move)`` returns the neighbour
* **goal**   = a predicate ``is_goal(state)``

The graph is never stored — it is *implicit*: we generate neighbours on demand.
That matters because the cube graph has 4.3·10^19 nodes.

Three classic engines
---------------------
=========  ============================  ====================  ===================
engine     idea                          memory                optimal?
=========  ============================  ====================  ===================
BFS        explore layer by layer        all visited states    yes
IDDFS      depth-first, limit 0,1,2,...  only the current path  yes
IDA*       IDDFS but prune when          only the current path  yes, if h is
           ``depth + h(state) > limit``                         admissible
=========  ============================  ====================  ===================

With branching factor ~13 (after pruning redundant moves), BFS runs out of memory
around depth 7, IDDFS runs out of *time* around depth 8–9, and IDA* with a good
heuristic (see :mod:`rubik.kociemba`) reaches the 18–20 moves needed for a full cube.
"""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass
from typing import Callable, Hashable, Iterable, Sequence, TypeVar

from .notation import AXIS

S = TypeVar("S", bound=Hashable)
ApplyFn = Callable[[S, str], S]
GoalFn = Callable[[S], bool]
HeuristicFn = Callable[[S], int]

# Opposite faces commute (R L = L R). We only allow them in one fixed order.
_FIRST_OF_PAIR = set("URF")


def is_redundant(previous: str | None, move: str) -> bool:
    """True if ``move`` right after ``previous`` can never be part of a shortest path.

    * Same face twice (``R`` then ``R2``) could be merged into one move.
    * Opposite faces commute, so ``L R`` reaches the same state as ``R L``:
      we keep only the order U-before-D, R-before-L, F-before-B.

    This cuts the branching factor from 18 to about 13.35.
    """
    if previous is None:
        return False
    p, m = previous[0], move[0]
    if p == m:
        return True
    return AXIS[p] == AXIS[m] and p not in _FIRST_OF_PAIR


@dataclass
class SearchResult:
    """Outcome of a search.

    :ivar path:  list of moves from start to goal, or ``None`` if none was found
    :ivar nodes: number of states expanded — the honest measure of search effort
    :ivar lower_bound: (IDA*) the goal is *proven* to be at least this far away
    :ivar timed_out: (IDA*) the deadline stopped the search before it finished
    """

    path: list[str] | None
    nodes: int
    lower_bound: int = 0
    timed_out: bool = False


class _Timeout(Exception):
    """Raised inside the recursion when the deadline has passed."""


# ---------------------------------------------------------------------------
# Breadth-first search
# ---------------------------------------------------------------------------

def bfs(start: S, is_goal: GoalFn, moves: Sequence[str], apply: ApplyFn, max_depth: int = 7) -> SearchResult:
    """Breadth-first search: the first goal found is a shortest one.

    We remember a *parent pointer* for every visited state; when the goal is reached
    we walk the pointers back to rebuild the path. The ``visited`` dictionary is both
    the strength (no state expanded twice) and the weakness (memory!) of BFS.
    """
    if is_goal(start):
        return SearchResult([], 0)
    parent: dict[S, tuple[S, str] | None] = {start: None}
    frontier = deque([(start, None, 0)])
    nodes = 0
    while frontier:
        state, last, depth = frontier.popleft()
        if depth == max_depth:
            continue
        nodes += 1
        for move in moves:
            if is_redundant(last, move):
                continue
            nxt = apply(state, move)
            if nxt in parent:
                continue
            parent[nxt] = (state, move)
            if is_goal(nxt):
                return SearchResult(_rebuild(parent, nxt), nodes)
            frontier.append((nxt, move, depth + 1))
    return SearchResult(None, nodes)


def _rebuild(parent: dict, state) -> list[str]:
    path = []
    while parent[state] is not None:
        state, move = parent[state]
        path.append(move)
    return path[::-1]


def count_states_by_depth(start: S, moves: Sequence[str], apply: ApplyFn, max_depth: int) -> list[int]:
    """How many *distinct* states lie at distance 0, 1, ..., max_depth from ``start``."""
    seen = {start}
    layer = [start]
    counts = [1]
    for _ in range(max_depth):
        nxt = []
        for state in layer:
            for move in moves:
                s = apply(state, move)
                if s not in seen:
                    seen.add(s)
                    nxt.append(s)
        counts.append(len(nxt))
        layer = nxt
    return counts


# ---------------------------------------------------------------------------
# Iterative deepening (with and without a heuristic)
# ---------------------------------------------------------------------------

def iddfs(start: S, is_goal: GoalFn, moves: Sequence[str], apply: ApplyFn, max_depth: int = 8,
          deadline: float | None = None) -> SearchResult:
    """Iterative-deepening depth-first search.

    Run a depth-limited DFS with limit 0, 1, 2, ... The repeated work on shallow
    levels is cheap compared to the last level (a geometric series), and memory is
    only the current path. It is IDA* with the heuristic ``h = 0``.
    """
    return ida_star(start, is_goal, moves, apply, lambda _s: 0, max_depth, deadline)


def ida_star(
    start: S,
    is_goal: GoalFn,
    moves: Sequence[str],
    apply: ApplyFn,
    heuristic: HeuristicFn,
    max_depth: int = 20,
    deadline: float | None = None,
) -> SearchResult:
    """Iterative-deepening A* (Korf, 1985) — the engine behind optimal cube solvers.

    ``heuristic(state)`` must be *admissible*: never larger than the true distance to
    the goal. Then any branch with ``depth + h > limit`` cannot reach the goal within
    the limit and is cut off, and the first solution found is optimal.

    **Anytime use.** Each iteration that ends without a solution *proves* that no
    solution of that length exists, so ``lower_bound`` grows as the search runs. With
    a ``deadline`` (a :func:`time.monotonic` value) the search stops when time is up
    and still reports what it proved. Combined with an upper bound from a fast
    non-optimal solver, the two bounds meeting is a proof of optimality.
    """
    path: list[str] = []
    nodes = 0

    def dfs(state: S, depth_left: int, last: str | None) -> bool:
        nonlocal nodes
        if is_goal(state):
            return True
        if depth_left == 0 or heuristic(state) > depth_left:
            return False  # prune: the goal is provably out of reach
        nodes += 1
        if deadline is not None and nodes & 0x3FF == 0 and time.monotonic() > deadline:
            raise _Timeout
        for move in moves:
            if is_redundant(last, move):
                continue
            path.append(move)
            if dfs(apply(state, move), depth_left - 1, move):
                return True
            path.pop()
        return False

    bound = heuristic(start)
    try:
        for limit in range(bound, max_depth + 1):
            if dfs(start, limit, None):
                return SearchResult(list(path), nodes, limit)
            bound = limit + 1  # proven: nothing within `limit` moves
    except _Timeout:
        return SearchResult(None, nodes, bound, timed_out=True)
    return SearchResult(None, nodes, bound)


# ---------------------------------------------------------------------------
# A first heuristic
# ---------------------------------------------------------------------------

def misplaced_pieces_heuristic(cubie) -> int:
    """A simple admissible heuristic for the whole cube.

    One face turn moves exactly 4 corners and 4 edges. If ``k`` corners are out of
    place (or twisted), at least ``ceil(k / 4)`` turns are needed to fix them; the
    same holds for edges. The maximum of two lower bounds is still a lower bound.

    It is weak (at most 3), which is why real solvers use pattern databases.
    """
    wrong_corners = sum(1 for i in range(8) if cubie.cp[i] != i or cubie.co[i])
    wrong_edges = sum(1 for i in range(12) if cubie.ep[i] != i or cubie.eo[i])
    return max(-(-wrong_corners // 4), -(-wrong_edges // 4))


def path_states(start: S, path: Iterable[str], apply: ApplyFn) -> list[S]:
    """All states visited along ``path`` (handy for visualizing a solution)."""
    states = [start]
    for move in path:
        states.append(apply(states[-1], move))
    return states
