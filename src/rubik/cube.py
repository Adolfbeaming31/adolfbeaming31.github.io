"""The facelet model: a cube state is a string of 54 sticker colours.

State representation
--------------------
``Cube.facelets`` is a 54-character string. Character ``i`` is the colour of
sticker ``i`` (numbering explained in :mod:`rubik.geometry`). Colours are written
as the *face letter whose centre has that colour* in the solved cube, so the solved
state is ``"UUUUUUUUURRRRRRRRRFFFFFFFFFDDDDDDDDDLLLLLLLLLBBBBBBBBB"``. This keeps the
model independent of any particular colour scheme (rendering decides the paint).

Moves are permutations
----------------------
A move never changes colours, it only *moves stickers around*. So a move is a
permutation ``p`` of ``range(54)`` with the meaning::

    new_facelets[i] = old_facelets[p[i]]        # "position i receives the sticker from p[i]"

Composing two moves is composing permutations, which is why the set of cube states
forms a *group* (the Rubik's Cube group, ~4.3·10^19 elements).

Why a facelet model? It is the most direct picture of what a player sees, it is
easy to render and to type in from a real cube. It is *not* the fastest model for
search — see :mod:`rubik.cubie` for a compact one.
"""

from __future__ import annotations

from collections import Counter
from typing import Iterable

from .geometry import FACE_NORMALS, FACES, Vec, dot, facelet_index, facelet_location, rotate_quarter

Permutation = tuple[int, ...]

SOLVED = "".join(face * 9 for face in FACES)
IDENTITY: Permutation = tuple(range(54))


# ---------------------------------------------------------------------------
# Building the move permutations from geometry
# ---------------------------------------------------------------------------

def _quarter_turn(axis: Vec, layers: frozenset[int]) -> Permutation:
    """Permutation for a clockwise quarter turn of some layers around ``axis``.

    ``layers`` selects cubies by ``dot(position, axis)``: ``{1}`` is the outer face,
    ``{0}`` the middle slice, ``{1, 0}`` a wide move, ``{-1, 0, 1}`` the whole cube.
    """
    perm = list(IDENTITY)
    for source in range(54):
        position, normal = facelet_location(source)
        if dot(position, axis) in layers:
            target = facelet_index(rotate_quarter(position, axis), rotate_quarter(normal, axis))
            perm[target] = source  # the sticker at `source` travels to `target`
    return tuple(perm)


def compose(first: Permutation, second: Permutation) -> Permutation:
    """Permutation of "do ``first``, then ``second``".

    After ``first``: ``a[i] = s[first[i]]``; after ``second``: ``b[k] = a[second[k]]``,
    hence ``b[k] = s[first[second[k]]]``.
    """
    return tuple(first[j] for j in second)


def power(perm: Permutation, n: int) -> Permutation:
    """``perm`` applied ``n`` times."""
    result = IDENTITY
    for _ in range(n):
        result = compose(result, perm)
    return result


# Every basic move = (rotation axis, selected layers). Slices follow the face that
# gives them their direction, by convention: M like L, E like D, S like F.
_ALL = frozenset({-1, 0, 1})
_BASIC_MOVES: dict[str, tuple[Vec, frozenset[int]]] = {
    **{face: (FACE_NORMALS[face], frozenset({1})) for face in FACES},
    **{face.lower(): (FACE_NORMALS[face], frozenset({1, 0})) for face in FACES},
    "M": (FACE_NORMALS["L"], frozenset({0})),
    "E": (FACE_NORMALS["D"], frozenset({0})),
    "S": (FACE_NORMALS["F"], frozenset({0})),
    "x": (FACE_NORMALS["R"], _ALL),
    "y": (FACE_NORMALS["U"], _ALL),
    "z": (FACE_NORMALS["F"], _ALL),
}


def _build_move_table() -> dict[str, Permutation]:
    table: dict[str, Permutation] = {}
    for name, (axis, layers) in _BASIC_MOVES.items():
        quarter = _quarter_turn(axis, layers)
        table[name] = quarter
        table[name + "2"] = power(quarter, 2)
        table[name + "'"] = power(quarter, 3)  # three clockwise = one counter-clockwise
    return table


#: Every supported move token (``"R"``, ``"R2"``, ``"R'"``, ``"M"``, ``"x"``, ``"r'"``, ...)
#: mapped to its permutation.
MOVES: dict[str, Permutation] = _build_move_table()

#: The 18 face turns of the "half-turn metric", the move set used by solvers.
FACE_TURNS: tuple[str, ...] = tuple(f + s for f in FACES for s in ("", "2", "'"))


# ---------------------------------------------------------------------------
# The Cube value object
# ---------------------------------------------------------------------------

class Cube:
    """An immutable cube state (a *value object*: equal states compare equal).

    >>> Cube().apply_move("R").apply_move("R'").is_solved()
    True
    """

    __slots__ = ("facelets",)

    def __init__(self, facelets: str = SOLVED):
        _validate(facelets)
        self.facelets = facelets

    # -- moves --------------------------------------------------------------
    def apply_permutation(self, perm: Permutation) -> "Cube":
        """Return the state reached by applying a sticker permutation."""
        s = self.facelets
        # Skip validation: a permutation cannot break sticker counts.
        cube = object.__new__(Cube)
        cube.facelets = "".join([s[i] for i in perm])
        return cube

    def apply_move(self, move: str) -> "Cube":
        """Apply a single move token such as ``"R"``, ``"U'"``, ``"M2"`` or ``"y"``."""
        try:
            return self.apply_permutation(MOVES[move])
        except KeyError:
            raise ValueError(f"unknown move {move!r}") from None

    def apply(self, moves: str | Iterable[str]) -> "Cube":
        """Apply a whole algorithm, given as text (``"R U R' U'"``) or a list of tokens."""
        from .notation import parse  # local import: notation builds on top of this module

        tokens = parse(moves) if isinstance(moves, str) else moves
        cube = self
        for token in tokens:
            cube = cube.apply_move(token)
        return cube

    # -- queries ------------------------------------------------------------
    def face(self, name: str) -> str:
        """The 9 stickers of face ``name`` in reading order."""
        f = FACES.index(name)
        return self.facelets[9 * f : 9 * f + 9]

    def is_solved(self) -> bool:
        """True if every face shows a single colour (whole-cube rotations allowed)."""
        return all(len(set(self.facelets[i : i + 9])) == 1 for i in range(0, 54, 9))

    # -- value-object protocol ---------------------------------------------
    def __eq__(self, other: object) -> bool:
        return isinstance(other, Cube) and self.facelets == other.facelets

    def __hash__(self) -> int:
        return hash(self.facelets)

    def __repr__(self) -> str:
        return f"Cube({self.facelets!r})"


def _validate(facelets: str) -> None:
    """Reject strings that cannot even be a sticker assignment.

    This is only a *syntactic* check (54 stickers, 9 of each colour). Whether the
    stickers can come from a real cube is a deeper question answered in
    :mod:`rubik.cubie` with group-theory invariants.
    """
    if len(facelets) != 54:
        raise ValueError(f"a cube has 54 stickers, got {len(facelets)}")
    counts = Counter(facelets)
    if set(counts) != set(FACES) or any(n != 9 for n in counts.values()):
        raise ValueError(f"each of {FACES} must appear exactly 9 times, got {dict(counts)}")
