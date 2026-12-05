"""Coordinates: compressing (part of) a cube state into one small integer.

Why coordinates?
----------------
Search needs millions of "apply move" operations. On a 54-char string that is a
54-element shuffle; on a coordinate it is *one array lookup* in a precomputed move
table (see :mod:`rubik.tables`). Coordinates also let us build *pattern databases*:
an array indexed by coordinate that stores the exact distance to the goal for that
aspect of the cube — an admissible heuristic for IDA*.

A coordinate is a bijection between some *partial* information about the cube and
``range(size)``:

==============  =========================================  ===========
name            what it remembers                          size
==============  =========================================  ===========
twist           orientation of the 8 corners               3^7  = 2187
flip            orientation of the 12 edges                2^11 = 2048
slice_sorted    where FR, FL, BL, BR are (and their order)  12·11·10·9 = 11880
u_edges         where UR, UF, UL, UB are (and their order)  11880
d_edges         where DR, DF, DL, DB are (and their order)  11880
corners         permutation of the 8 corners               8!   = 40320
ud_edges        permutation of the 8 U/D edges (phase 2)   8!   = 40320
==============  =========================================  ===========

(Only 7 twists are free: the 8th follows from the law ``sum(co) ≡ 0 mod 3``.)

Two classic ranking tricks are used:

* **combinatorial number system** — rank a k-subset ``p0 < p1 < ... `` as
  ``C(p0, 1) + C(p1, 2) + ...``
* **Lehmer code** — rank a permutation by counting, for each element, how many
  later elements are smaller (the "factorial number system").
"""

from __future__ import annotations

from dataclasses import dataclass
from math import comb, factorial
from typing import Callable, Sequence

from .cube import FACE_TURNS
from .cubie import CubieCube

# Face turns allowed inside the subgroup G1 = <U, D, R2, L2, F2, B2> (phase 2).
PHASE2_MOVES: tuple[str, ...] = ("U", "U2", "U'", "D", "D2", "D'", "R2", "L2", "F2", "B2")

U_EDGES = (0, 1, 2, 3)      # UR UF UL UB
D_EDGES = (4, 5, 6, 7)      # DR DF DL DB
SLICE_EDGES = (8, 9, 10, 11)  # FR FL BL BR


# ---------------------------------------------------------------------------
# Ranking helpers
# ---------------------------------------------------------------------------

def comb_rank(positions: Sequence[int]) -> int:
    """Rank a sorted k-subset of ``{0..n-1}`` into ``range(C(n, k))``."""
    return sum(comb(p, k + 1) for k, p in enumerate(positions))


def comb_unrank(rank: int, k: int) -> list[int]:
    """Inverse of :func:`comb_rank`: greedily take the largest fitting binomial."""
    positions = []
    for kk in range(k, 0, -1):
        p = kk - 1
        while comb(p + 1, kk) <= rank:
            p += 1
        rank -= comb(p, kk)
        positions.append(p)
    return positions[::-1]


def perm_rank(seq: Sequence[int]) -> int:
    """Lehmer code of a sequence of distinct numbers (identity -> 0)."""
    n = len(seq)
    rank = 0
    for i in range(n):
        smaller_later = sum(1 for j in range(i + 1, n) if seq[j] < seq[i])
        rank = rank * (n - i) + smaller_later
    return rank


def perm_unrank(rank: int, n: int) -> list[int]:
    """Inverse of :func:`perm_rank` for permutations of ``range(n)``."""
    remaining = list(range(n))
    out = []
    for i in range(n):
        f = factorial(n - 1 - i)
        digit, rank = divmod(rank, f)
        out.append(remaining.pop(digit))
    return out


# ---------------------------------------------------------------------------
# The coordinates
# ---------------------------------------------------------------------------

def twist(c: CubieCube) -> int:
    value = 0
    for t in c.co[:7]:
        value = value * 3 + t
    return value


def set_twist(value: int) -> CubieCube:
    co = [0] * 8
    for i in range(6, -1, -1):
        value, co[i] = divmod(value, 3)
    co[7] = -sum(co) % 3
    return CubieCube(co=tuple(co))


def flip(c: CubieCube) -> int:
    value = 0
    for f in c.eo[:11]:
        value = value * 2 + f
    return value


def set_flip(value: int) -> CubieCube:
    eo = [0] * 12
    for i in range(10, -1, -1):
        value, eo[i] = divmod(value, 2)
    eo[11] = sum(eo) % 2
    return CubieCube(eo=tuple(eo))


def edge_subset(c: CubieCube, pieces: Sequence[int]) -> int:
    """Positions *and* order of four given edges: ``comb_rank * 24 + perm_rank``."""
    positions = [p for p in range(12) if c.ep[p] in pieces]
    order = [pieces.index(c.ep[p]) for p in positions]
    return comb_rank(positions) * 24 + perm_rank(order)


def set_edge_subset(value: int, pieces: Sequence[int]) -> CubieCube:
    """A *partial* cube: the four tracked edges placed, every other slot holds -1."""
    comb_part, perm_part = divmod(value, 24)
    ep = [-1] * 12
    for p, k in zip(comb_unrank(comb_part, 4), perm_unrank(perm_part, 4)):
        ep[p] = pieces[k]
    return CubieCube(ep=tuple(ep))


def corners(c: CubieCube) -> int:
    return perm_rank(c.cp)


def set_corners(value: int) -> CubieCube:
    return CubieCube(cp=tuple(perm_unrank(value, 8)))


def ud_edges(c: CubieCube) -> int:
    """Permutation of the 8 U/D edges — meaningful only inside G1 (phase 2)."""
    return perm_rank(c.ep[:8])


def set_ud_edges(value: int) -> CubieCube:
    return CubieCube(ep=tuple(perm_unrank(value, 8)) + SLICE_EDGES)


@dataclass(frozen=True)
class Coordinate:
    """A named coordinate with its size, ``get`` / ``set`` and the moves it supports."""

    name: str
    size: int
    get: Callable[[CubieCube], int]
    set: Callable[[int], CubieCube]
    moves: tuple[str, ...] = FACE_TURNS

    @staticmethod
    def apply(partial: CubieCube, move: str) -> CubieCube:
        """Apply a move to a (partial) cube. Untracked slots (-1) just travel along."""
        return partial * CubieCube.move(move)


COORDS: dict[str, Coordinate] = {
    c.name: c
    for c in (
        Coordinate("twist", 3**7, twist, set_twist),
        Coordinate("flip", 2**11, flip, set_flip),
        Coordinate("slice_sorted", 11880, lambda c: edge_subset(c, SLICE_EDGES),
                   lambda v: set_edge_subset(v, SLICE_EDGES)),
        Coordinate("u_edges", 11880, lambda c: edge_subset(c, U_EDGES),
                   lambda v: set_edge_subset(v, U_EDGES)),
        Coordinate("d_edges", 11880, lambda c: edge_subset(c, D_EDGES),
                   lambda v: set_edge_subset(v, D_EDGES)),
        Coordinate("corners", 40320, corners, set_corners),
        Coordinate("ud_edges", 40320, ud_edges, set_ud_edges, PHASE2_MOVES),
    )
}

#: Coordinate values of the solved cube (not always 0, e.g. for slice_sorted).
SOLVED = {name: c.get(CubieCube()) for name, c in COORDS.items()}


def in_g1(c: CubieCube) -> bool:
    """Is ``c`` in G1 = <U, D, R2, L2, F2, B2>, the goal of phase 1?"""
    return (
        twist(c) == 0
        and flip(c) == 0
        and edge_subset(c, SLICE_EDGES) // 24 == SOLVED["slice_sorted"] // 24
    )
