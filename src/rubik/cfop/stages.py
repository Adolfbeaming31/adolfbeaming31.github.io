"""What does "done" mean at each CFOP stage?

CFOP = **C**ross, **F**irst two layers, **O**rientation of the last layer,
**P**ermutation of the last layer. Each stage is a *goal predicate* on the cube;
the stage solvers search for moves that make the next predicate true while keeping
the previous ones true.

We build the cross on the D face (cubers usually hold the cross colour at the
bottom so they can look at the F2L pieces in the top layer).
"""

from __future__ import annotations

from ..cubie import CubieCube
from .pieces import CORNER, EDGE, Piece, home_value, piece_value

#: The four D-layer edges: DR, DF, DL, DB.
CROSS_EDGES: tuple[Piece, ...] = ((EDGE, 4), (EDGE, 5), (EDGE, 6), (EDGE, 7))

#: An F2L "slot" is a D-layer corner plus the middle-layer edge above it.
SLOTS: dict[str, tuple[Piece, Piece]] = {
    "FR": ((CORNER, 4), (EDGE, 8)),   # DFR corner + FR edge
    "FL": ((CORNER, 5), (EDGE, 9)),   # DLF corner + FL edge
    "BL": ((CORNER, 6), (EDGE, 10)),  # DBL corner + BL edge
    "BR": ((CORNER, 7), (EDGE, 11)),  # DRB corner + BR edge
}

#: Vietnamese names used by the tutor.
SLOT_NAMES_VI = {"FR": "trước-phải", "FL": "trước-trái", "BL": "sau-trái", "BR": "sau-phải"}


def pieces_solved(cube: CubieCube, pieces) -> bool:
    return all(piece_value(cube, p) == home_value(p) for p in pieces)


def cross_solved(cube: CubieCube) -> bool:
    return pieces_solved(cube, CROSS_EDGES)


def slot_solved(cube: CubieCube, slot: str) -> bool:
    return pieces_solved(cube, SLOTS[slot])


def f2l_solved(cube: CubieCube) -> bool:
    return cross_solved(cube) and all(slot_solved(cube, s) for s in SLOTS)


def last_layer_edges_oriented(cube: CubieCube) -> bool:
    """First look of 2-look OLL: a "cross" of the top colour on U."""
    return f2l_solved(cube) and not any(cube.eo[:4])


def oll_solved(cube: CubieCube) -> bool:
    """The whole U face shows one colour."""
    return last_layer_edges_oriented(cube) and not any(cube.co[:4])


def _solved_up_to_auf(cube: CubieCube, check) -> bool:
    """True if some U-turn (AUF = "adjust U face") makes ``check`` true."""
    for auf in ("", "U", "U2", "U'"):
        if check(cube.apply(auf)):
            return True
    return False


def last_layer_corners_permuted(cube: CubieCube) -> bool:
    """First look of 2-look PLL: the four U corners are in the right cyclic order."""
    return oll_solved(cube) and _solved_up_to_auf(cube, lambda c: c.cp[:4] == (0, 1, 2, 3))


def solved_up_to_auf(cube: CubieCube) -> bool:
    return oll_solved(cube) and _solved_up_to_auf(cube, lambda c: c == CubieCube())
