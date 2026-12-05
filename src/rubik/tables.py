"""Precomputed tables: trading memory (and a one-off build) for search speed.

Move tables
-----------
For a coordinate with ``size`` values and ``n`` moves, the move table is a flat
array with ``table[value * n + move_index] = value after that move``. Building it
uses the (slow) cubie model once per entry; afterwards a move costs one lookup.

Pruning tables (pattern databases)
----------------------------------
Combine two coordinates ``a`` and ``b`` into an index ``a * size_b + b`` and run a
BFS *backwards from the goal* over that small, abstract state space. The result is
the exact number of moves needed to solve *that aspect* of the cube — which can never
exceed the moves needed for the whole cube. Hence an **admissible heuristic** for
IDA*, and a very strong one: the classic phase-1 table already tells us the distance
to G1 for 1,082,565 (slice, twist) combinations.

Caching
-------
Building everything takes a few dozen seconds in pure Python, so tables are stored
in ``$RUBIK_TUTOR_CACHE`` (default ``~/.cache/rubik-tutor``) and loaded in
milliseconds afterwards. Delete the folder to rebuild.
"""

from __future__ import annotations

import os
import time
from array import array
from functools import cache
from pathlib import Path
from typing import Callable

from .coords import COORDS, PHASE2_MOVES, SOLVED
from .cube import FACE_TURNS

UNKNOWN = 255  # marker for "distance not yet known" in a bytearray

#: Column of each phase-2 move inside an 18-column table.
PHASE2_COLUMNS = tuple(FACE_TURNS.index(m) for m in PHASE2_MOVES)

#: Comb-part of slice_sorted when FR, FL, BL, BR are in the middle layer.
SLICE_SOLVED_COMB = SOLVED["slice_sorted"] // 24


def cache_dir() -> Path:
    return Path(os.environ.get("RUBIK_TUTOR_CACHE", Path.home() / ".cache" / "rubik-tutor"))


def _cached(name: str, typecode: str, build: Callable[[], array | bytearray]):
    """Load table ``name`` from disk, or build it and save it."""
    path = cache_dir() / f"{name}.{typecode}.bin"
    if path.exists():
        data = path.read_bytes()
        if typecode == "B":
            return bytearray(data)
        table = array(typecode)
        table.frombytes(data)
        return table
    start = time.perf_counter()
    table = build()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(bytes(table) if typecode == "B" else table.tobytes())
    tmp.replace(path)  # atomic: never leave a half-written table behind
    if os.environ.get("RUBIK_TUTOR_VERBOSE"):
        print(f"built {name} in {time.perf_counter() - start:.1f}s")
    return table


# ---------------------------------------------------------------------------
# Move tables
# ---------------------------------------------------------------------------

@cache
def move_table(name: str) -> array:
    """Flat move table of coordinate ``name`` (see :data:`rubik.coords.COORDS`)."""
    coord = COORDS[name]

    def build() -> array:
        n = len(coord.moves)
        table = array("H", bytes(2 * coord.size * n))
        for value in range(coord.size):
            partial = coord.set(value)
            for k, move in enumerate(coord.moves):
                table[value * n + k] = coord.get(coord.apply(partial, move))
        return table

    return _cached(f"move_{name}", "H", build)


@cache
def slice_move_table() -> array:
    """Move table of the 495-valued 'slice' coordinate (which positions, ignoring order)."""
    sorted_table = move_table("slice_sorted")
    table = array("H", bytes(2 * 495 * 18))
    for s in range(495):
        for m in range(18):
            table[s * 18 + m] = sorted_table[(s * 24) * 18 + m] // 24
    return table


def _restrict(table: array, offset: int, count: int, columns: tuple[int, ...], width: int = 18) -> array:
    """Phase-2 view of an 18-column table: only ``columns``, values shifted by ``-offset``."""
    out = array("H", bytes(2 * count * len(columns)))
    n = len(columns)
    for v in range(count):
        row = (v + offset) * width
        for k, col in enumerate(columns):
            out[v * n + k] = table[row + col] - offset
    return out


@cache
def phase2_tables() -> tuple[array, array, array]:
    """(slice permutation 24×10, corners 40320×10, ud_edges 40320×10) move tables."""
    slice_perm = _restrict(move_table("slice_sorted"), SLICE_SOLVED_COMB * 24, 24, PHASE2_COLUMNS)
    corners = _restrict(move_table("corners"), 0, 40320, PHASE2_COLUMNS)
    return slice_perm, corners, move_table("ud_edges")


# ---------------------------------------------------------------------------
# Pruning tables
# ---------------------------------------------------------------------------

def bfs_distances(move_a: array, size_a: int, move_b: array, size_b: int,
                  n_moves: int, goal: int) -> bytearray:
    """Exact distances in the product space ``a × b`` (index ``a * size_b + b``).

    A plain layer-by-layer BFS from the goal. Moves are invertible and the move set is
    closed under inverses, so "distance from the goal" equals "distance to the goal".
    """
    dist = bytearray([UNKNOWN]) * (size_a * size_b)
    dist[goal] = 0
    frontier = [goal]
    depth = 0
    while frontier:
        depth += 1
        nxt = []
        for index in frontier:
            a, b = divmod(index, size_b)
            ra, rb = a * n_moves, b * n_moves
            for m in range(n_moves):
                j = move_a[ra + m] * size_b + move_b[rb + m]
                if dist[j] == UNKNOWN:
                    dist[j] = depth
                    nxt.append(j)
        frontier = nxt
    return dist


@cache
def pruning_table(name: str) -> bytearray:
    """The pattern databases used by the two-phase and optimal solvers.

    * ``phase1_twist``  (slice, twist)  — 495 × 2187, 18 moves
    * ``phase1_flip``   (slice, flip)   — 495 × 2048, 18 moves
    * ``phase2_corners`` (slice perm, corners)  — 24 × 40320, 10 moves
    * ``phase2_edges``   (slice perm, ud_edges) — 24 × 40320, 10 moves
    * ``corners``       corner permutation alone — 40320, 18 moves
    * ``u_edges`` / ``d_edges``  positions and order of the 4 U (D) edges — 11880, 18 moves

    The last two are tiny but matter for last-layer states: there the phase-1 tables
    see "no twist, no flip, middle edges home" and answer 0, a useless bound.
    """
    if name == "phase1_twist":
        build = lambda: bfs_distances(slice_move_table(), 495, move_table("twist"), 2187,
                                      18, SLICE_SOLVED_COMB * 2187)
    elif name == "phase1_flip":
        build = lambda: bfs_distances(slice_move_table(), 495, move_table("flip"), 2048,
                                      18, SLICE_SOLVED_COMB * 2048)
    elif name in ("phase2_corners", "phase2_edges"):
        def build():
            slice_perm, corners, edges = phase2_tables()
            other = corners if name == "phase2_corners" else edges
            return bfs_distances(slice_perm, 24, other, 40320, 10, 0)
    elif name in ("corners", "u_edges", "d_edges"):
        trivial = array("H", bytes(2 * 18))  # a 1-valued dummy coordinate
        size = COORDS[name].size
        build = lambda: bfs_distances(trivial, 1, move_table(name), size, 18, SOLVED[name])
    else:
        raise KeyError(name)
    return _cached(f"prune_{name}", "B", build)
