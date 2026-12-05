"""Geometry of the cube: from a physical object to integer coordinates.

Modeling step 1 — choose a coordinate system
--------------------------------------------
Hold the cube with White on top and Green in front. We use a right-handed frame::

        y (Up)
        |
        +---- x (Right)
       /
      z (Front)

Every one of the 27 small cubes ("cubies") sits at a position ``(x, y, z)`` with each
coordinate in ``{-1, 0, 1}``. A sticker ("facelet") is fully described by:

* ``position`` — the cubie it is glued on, and
* ``normal``   — the unit vector it faces (e.g. ``(0, 1, 0)`` for the Up face).

Modeling step 2 — number the stickers
-------------------------------------
For storage we number the 54 stickers ``0..53`` face by face in the order
``U R F D L B`` (Kociemba's convention). Inside a face, stickers are numbered row by
row as you look straight at that face, exactly like the unfolded "net" below::

                 U0 U1 U2
                 U3 U4 U5
                 U6 U7 U8
        L0 L1 L2 F0 F1 F2 R0 R1 R2 B0 B1 B2
        L3 L4 L5 F3 F4 F5 R3 R4 R5 B3 B4 B5
        L6 L7 L8 F6 F7 F8 R6 R7 R8 B6 B7 B8
                 D0 D1 D2
                 D3 D4 D5
                 D6 D7 D8

(Speedcubing literature counts 1..9; here indices start at 0, as in Python.)

Why bother with 3D coordinates? Because then *every* move — face turns, slice moves,
wide moves and whole-cube rotations — is just "rotate the stickers of some layers by 90°".
We never type a permutation table by hand, so there is nothing to mistype.
"""

from __future__ import annotations

from typing import Callable

Vec = tuple[int, int, int]

#: Face letters in storage order.
FACES = "URFDLB"

#: Outward normal of every face.
FACE_NORMALS: dict[str, Vec] = {
    "U": (0, 1, 0),
    "R": (1, 0, 0),
    "F": (0, 0, 1),
    "D": (0, -1, 0),
    "L": (-1, 0, 0),
    "B": (0, 0, -1),
}

# For each face: a function (row, col) -> cubie position, describing how the face's
# 3x3 grid lies in space when you look straight at it (row 0 = top, col 0 = left).
# Each lambda was derived by imagining yourself facing that side of the cube.
_GRID_TO_POSITION: dict[str, Callable[[int, int], Vec]] = {
    # Looking down at U with F towards you: rows go back->front, cols left->right.
    "U": lambda r, c: (c - 1, 1, r - 1),
    # Looking at R: cols go front->back.
    "R": lambda r, c: (1, 1 - r, 1 - c),
    # Looking at F: the "natural" view.
    "F": lambda r, c: (c - 1, 1 - r, 1),
    # Looking up at D with F on top of your view: rows go front->back.
    "D": lambda r, c: (c - 1, -1, 1 - r),
    # Looking at L: cols go back->front.
    "L": lambda r, c: (-1, 1 - r, c - 1),
    # Looking at B: cols go right->left (your left is the cube's right).
    "B": lambda r, c: (1 - c, 1 - r, -1),
}


def facelet_location(index: int) -> tuple[Vec, Vec]:
    """Return ``(position, normal)`` of sticker ``index`` (0..53)."""
    face = FACES[index // 9]
    row, col = divmod(index % 9, 3)
    return _GRID_TO_POSITION[face](row, col), FACE_NORMALS[face]


# The inverse mapping is computed once from the forward one: a single source of truth.
_INDEX_OF: dict[tuple[Vec, Vec], int] = {facelet_location(i): i for i in range(54)}


def facelet_index(position: Vec, normal: Vec) -> int:
    """Inverse of :func:`facelet_location`."""
    return _INDEX_OF[(position, normal)]


def dot(a: Vec, b: Vec) -> int:
    """Dot product; ``dot(position, axis)`` tells which layer a cubie is in."""
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a: Vec, b: Vec) -> Vec:
    """Cross product ``a × b``."""
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def rotate_quarter(v: Vec, axis: Vec) -> Vec:
    """Rotate ``v`` by a quarter turn *clockwise when looking at the face* ``axis``.

    "Clockwise seen from outside" is a rotation of -90° about the outward axis.
    Rodrigues' rotation formula with angle θ = -90° (cos θ = 0, sin θ = -1) gives::

        v' = v·cosθ + (axis × v)·sinθ + axis·(axis·v)·(1 - cosθ)
           = -(axis × v) + axis·(axis·v)

    Everything stays in integers — no floating point rounding to worry about.
    """
    c = cross(axis, v)
    k = dot(axis, v)
    return (-c[0] + axis[0] * k, -c[1] + axis[1] * k, -c[2] + axis[2] * k)
