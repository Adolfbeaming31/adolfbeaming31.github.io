"""The cubie model: which piece is where, and how is it oriented?

From stickers to pieces
-----------------------
A real cube is built from 8 corner pieces (3 stickers each), 12 edge pieces
(2 stickers each) and 6 fixed centres. A state is therefore fully described by four
small arrays (Kociemba's "is replaced by" convention):

* ``cp[i]`` — which corner sits at corner *position* ``i``
* ``co[i]`` — its twist: 0, 1 or 2 (how far its U/D sticker is turned away from U/D)
* ``ep[i]`` — which edge sits at edge position ``i``
* ``eo[i]`` — its flip: 0 or 1

That is 40 small numbers instead of 54 colours, and — more importantly — it makes
the *structure* of the cube group visible.

The three laws of the cube
--------------------------
Taking a cube apart and reassembling it randomly gives 8!·3^8·12!·2^12 states, but
only 1/12 of them can be reached by turning, because every face turn

1. keeps the total corner twist ``sum(co) % 3 == 0``      (factor 3)
2. keeps the total edge flip   ``sum(eo) % 2 == 0``      (factor 2)
3. is an odd permutation of corners *and* an odd permutation of edges, so the two
   permutation parities are always equal                (factor 2)

:meth:`CubieCube.verify` checks exactly these laws, which is how we detect a
mis-entered cube (a "twisted corner") before wasting time searching for a solution
that does not exist.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from functools import cache
from math import factorial

from .cube import Cube
from .geometry import FACE_NORMALS, FACES, facelet_index

CORNER_NAMES = ("URF", "UFL", "ULB", "UBR", "DFR", "DLF", "DBL", "DRB")
EDGE_NAMES = ("UR", "UF", "UL", "UB", "DR", "DF", "DL", "DB", "FR", "FL", "BL", "BR")

NUMBER_OF_STATES = factorial(8) * 3**7 * factorial(12) * 2**11 // 2


def _piece_facelets(name: str) -> tuple[int, ...]:
    """Sticker indices of the piece called ``name``, in the order of its letters.

    The piece's position is the sum of its faces' normals (URF -> (1, 1, 1)), and
    each sticker is the facelet at that position facing one of those faces. The names
    were chosen so that the letters of every corner go around it in the same sense —
    see the triple-product test in ``tests/test_cubie.py``.
    """
    normals = [FACE_NORMALS[f] for f in name]
    position = tuple(sum(n[k] for n in normals) for k in range(3))
    return tuple(facelet_index(position, n) for n in normals)


#: Sticker indices of every corner / edge position. The first sticker is the
#: *reference* sticker used to define orientation (U/D for corners; U/D, or F/B for
#: the four middle-layer edges).
CORNER_FACELETS = tuple(_piece_facelets(n) for n in CORNER_NAMES)
EDGE_FACELETS = tuple(_piece_facelets(n) for n in EDGE_NAMES)


class InvalidCube(ValueError):
    """The stickers do not describe a state reachable by turning faces.

    ``kind`` says *which* law is broken, so a user interface can explain it:
    ``"colors"`` (a piece with impossible colours), ``"duplicate"``, ``"twist"``,
    ``"flip"`` or ``"parity"``.
    """

    def __init__(self, message: str, kind: str = "invalid"):
        super().__init__(message)
        self.kind = kind


def permutation_parity(perm: tuple[int, ...]) -> int:
    """0 for an even permutation, 1 for an odd one (counts inversions)."""
    inversions = sum(1 for i in range(len(perm)) for j in range(i) if perm[j] > perm[i])
    return inversions % 2


@dataclass(frozen=True)
class CubieCube:
    """An immutable cube state in the cubie representation.

    Multiplication ``a * b`` means "apply ``a``, then ``b``" — the same left-to-right
    order in which you read an algorithm.
    """

    cp: tuple[int, ...] = field(default=tuple(range(8)))
    co: tuple[int, ...] = field(default=(0,) * 8)
    ep: tuple[int, ...] = field(default=tuple(range(12)))
    eo: tuple[int, ...] = field(default=(0,) * 12)

    # -- group operations ------------------------------------------------------------
    def __mul__(self, other: "CubieCube") -> "CubieCube":
        """Compose two states: first ``self``, then ``other``.

        After ``other``, position ``i`` holds what ``self`` had at position
        ``other.cp[i]``; twists add up (mod 3) because twisting is cumulative.
        """
        cp = tuple(self.cp[j] for j in other.cp)
        co = tuple((self.co[j] + t) % 3 for j, t in zip(other.cp, other.co))
        ep = tuple(self.ep[j] for j in other.ep)
        eo = tuple((self.eo[j] + f) % 2 for j, f in zip(other.ep, other.eo))
        return CubieCube(cp, co, ep, eo)

    def inverse(self) -> "CubieCube":
        """The state ``s'`` with ``s * s' == s' * s == identity``."""
        cp = [0] * 8
        co = [0] * 8
        for i, j in enumerate(self.cp):
            cp[j] = i
        for j in range(8):
            co[j] = (-self.co[cp[j]]) % 3
        ep = [0] * 12
        eo = [0] * 12
        for i, j in enumerate(self.ep):
            ep[j] = i
        for j in range(12):
            eo[j] = self.eo[ep[j]]  # -x = x (mod 2)
        return CubieCube(tuple(cp), tuple(co), tuple(ep), tuple(eo))

    @staticmethod
    @cache
    def move(token: str) -> "CubieCube":
        """The cubie state of a single face turn (``"R"``, ``"U2"``, ``"F'"`` ...).

        Derived from the facelet model instead of typed by hand: one source of truth.
        """
        if token[0] not in FACES:
            raise ValueError(f"cubie moves are face turns only, got {token!r}")
        return CubieCube.from_cube(Cube().apply_move(token))

    def apply(self, alg) -> "CubieCube":
        """Apply a sequence of face-turn tokens."""
        from .notation import parse

        state = self
        for token in parse(alg) if isinstance(alg, str) else alg:
            state = state * CubieCube.move(token)
        return state

    # -- conversion to / from stickers ----------------------------------------------
    @classmethod
    def from_cube(cls, cube: Cube) -> "CubieCube":
        """Read the pieces off a facelet cube.

        Colours are interpreted relative to the centres, so a cube that was rotated
        as a whole (``x``, ``y``, ``z``) is read from its current viewpoint.
        """
        s = cube.facelets
        # Which face does each colour belong to? Ask the centres.
        face_of = {s[9 * f + 4]: FACES[f] for f in range(6)}
        if len(face_of) != 6:
            raise InvalidCube("two centres show the same colour", "colors")
        s = [face_of[c] for c in s]

        cp, co = [], []
        for pos, stickers in enumerate(CORNER_FACELETS):
            colours = [s[i] for i in stickers]
            # Twist = where the U/D-coloured sticker is.
            twist = next((k for k in range(3) if colours[k] in "UD"), None)
            if twist is None:
                raise InvalidCube(f"corner at {CORNER_NAMES[pos]} has no U/D sticker: {colours}", "colors")
            # Read the colours starting from the U/D sticker, in the common rotational order.
            ordered = "".join(colours[(twist + k) % 3] for k in range(3))
            if ordered not in CORNER_NAMES:
                raise InvalidCube(f"corner at {CORNER_NAMES[pos]} has impossible colours {colours}", "colors")
            cp.append(CORNER_NAMES.index(ordered))
            co.append(twist)

        ep, eo = [], []
        for pos, stickers in enumerate(EDGE_FACELETS):
            a, b = (s[i] for i in stickers)
            if a + b in EDGE_NAMES:
                ep.append(EDGE_NAMES.index(a + b))
                eo.append(0)
            elif b + a in EDGE_NAMES:
                ep.append(EDGE_NAMES.index(b + a))
                eo.append(1)
            else:
                raise InvalidCube(f"edge at {EDGE_NAMES[pos]} has impossible colours {a}{b}", "colors")

        return cls(tuple(cp), tuple(co), tuple(ep), tuple(eo))

    def to_cube(self) -> Cube:
        """Paint the stickers of this state (standard orientation, U on top)."""
        s = list("".join(face * 9 for face in FACES))
        for pos, stickers in enumerate(CORNER_FACELETS):
            piece, twist = CORNER_NAMES[self.cp[pos]], self.co[pos]
            for k in range(3):
                s[stickers[(k + twist) % 3]] = piece[k]
        for pos, stickers in enumerate(EDGE_FACELETS):
            piece, flip = EDGE_NAMES[self.ep[pos]], self.eo[pos]
            for k in range(2):
                s[stickers[(k + flip) % 2]] = piece[k]
        return Cube("".join(s))

    # -- the laws of the cube -----------------------------------------------------------
    def verify(self) -> None:
        """Raise :class:`InvalidCube` unless this state is reachable by face turns."""
        if sorted(self.cp) != list(range(8)):
            raise InvalidCube("some corner appears twice (or is missing)", "duplicate")
        if sorted(self.ep) != list(range(12)):
            raise InvalidCube("some edge appears twice (or is missing)", "duplicate")
        if sum(self.co) % 3:
            raise InvalidCube("total corner twist is not 0 mod 3 (a single corner is twisted)", "twist")
        if sum(self.eo) % 2:
            raise InvalidCube("total edge flip is odd (a single edge is flipped)", "flip")
        if permutation_parity(self.cp) != permutation_parity(self.ep):
            raise InvalidCube("corner and edge permutation parity differ (two pieces are swapped)", "parity")

    @classmethod
    def random(cls, rng: random.Random | None = None) -> "CubieCube":
        """A uniformly random *reachable* state.

        Shuffle everything, then repair the three laws by adjusting the last piece:
        this samples every reachable state with equal probability, which random
        move sequences do not.
        """
        rng = rng or random.Random()
        cp = list(range(8))
        ep = list(range(12))
        rng.shuffle(cp)
        rng.shuffle(ep)
        if permutation_parity(tuple(cp)) != permutation_parity(tuple(ep)):
            ep[0], ep[1] = ep[1], ep[0]
        co = [rng.randrange(3) for _ in range(7)]
        co.append(-sum(co) % 3)
        eo = [rng.randrange(2) for _ in range(11)]
        eo.append(sum(eo) % 2)
        return cls(tuple(cp), tuple(co), tuple(ep), tuple(eo))
