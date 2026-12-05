"""Singmaster notation: algorithms are just data.

A move token is a *base* letter plus an optional *suffix*:

=========  =====================================================
Base       Meaning
=========  =====================================================
U R F D L B  outer face, clockwise when you look at that face
M E S        middle slices (M follows L, E follows D, S follows F)
u r f d l b  "wide" moves: face + adjacent slice (WCA spelling ``Rw``)
x y z        whole-cube rotations (x follows R, y follows U, z follows F)
=========  =====================================================

Suffix ``'`` means counter-clockwise, ``2`` means a half turn.

Internally a move is an *amount* of quarter turns modulo 4 (1, 2, 3). Thinking in
amounts makes the algebra trivial: inverting negates the amount, merging two moves of
the same layer adds the amounts. This module turns these observations into code:

* :func:`parse`     text -> list of tokens (supports ``( )n``, ``[A, B]``, ``[A: B]``)
* :func:`invert`    the algorithm that undoes another one
* :func:`simplify`  cancel/merge moves, exploiting that moves about one axis commute
* :func:`mirror`    left/right mirror (how cubers derive left-hand algorithms)
* :func:`move_count` length in the HTM / QTM / STM metrics
"""

from __future__ import annotations

import random
from typing import Iterable, Sequence

Alg = list[str]

FACE_LETTERS = "URFDLB"
SLICE_LETTERS = "MES"
WIDE_LETTERS = "urfdlb"
ROTATION_LETTERS = "xyz"
BASE_LETTERS = FACE_LETTERS + SLICE_LETTERS + WIDE_LETTERS + ROTATION_LETTERS

#: The rotation axis of every base letter. Moves about the same axis commute.
AXIS = {
    **dict.fromkeys("RLMrlx", "x"),
    **dict.fromkeys("UDEudy", "y"),
    **dict.fromkeys("FBSfbz", "z"),
}


# ---------------------------------------------------------------------------
# tokens <-> (base, amount)
# ---------------------------------------------------------------------------

def split_token(token: str) -> tuple[str, int]:
    """``"R'"`` -> ``("R", 3)``, ``"U2"`` -> ``("U", 2)``, ``"F"`` -> ``("F", 1)``."""
    base, suffix = token[0], token[1:]
    amount = {"": 1, "2": 2, "'": 3}.get(suffix)
    if base not in BASE_LETTERS or amount is None:
        raise ValueError(f"not a move token: {token!r}")
    return base, amount


def make_token(base: str, amount: int) -> str | None:
    """Inverse of :func:`split_token`; returns ``None`` for a zero amount."""
    return {0: None, 1: base, 2: base + "2", 3: base + "'"}[amount % 4]


# ---------------------------------------------------------------------------
# Parsing: a tiny recursive-descent parser
# ---------------------------------------------------------------------------

class _Parser:
    """Grammar (whitespace ignored)::

        sequence    := item*
        item        := move | group | bracket
        move        := BASE ['w'] [digits] [''']
        group       := '(' sequence ')' [digits]
        bracket     := '[' sequence (',' | ':') sequence ']'

    ``[A, B]`` is the commutator ``A B A' B'``; ``[A: B]`` is the conjugate ``A B A'``.
    """

    def __init__(self, text: str):
        # Normalise typographic apostrophes copied from web pages.
        self.text = "".join(text.replace("’", "'").replace("′", "'").split())
        self.pos = 0

    def peek(self) -> str:
        return self.text[self.pos] if self.pos < len(self.text) else ""

    def error(self, message: str) -> ValueError:
        return ValueError(f"{message} at position {self.pos} in {self.text!r}")

    def parse(self) -> Alg:
        result = self.sequence()
        if self.pos != len(self.text):
            raise self.error(f"unexpected {self.peek()!r}")
        return result

    def sequence(self) -> Alg:
        out: Alg = []
        while self.peek() and self.peek() not in ")],:":
            out.extend(self.item())
        return out

    def number(self, default: int) -> int:
        start = self.pos
        while self.peek().isdigit():
            self.pos += 1
        return int(self.text[start : self.pos]) if self.pos > start else default

    def item(self) -> Alg:
        c = self.peek()
        if c == "(":
            self.pos += 1
            inner = self.sequence()
            self.expect(")")
            return inner * self.number(default=1)
        if c == "[":
            self.pos += 1
            a = self.sequence()
            sep = self.peek()
            if sep not in ",:":
                raise self.error("expected ',' or ':' inside [ ]")
            self.pos += 1
            b = self.sequence()
            self.expect("]")
            return a + b + invert(a) + (invert(b) if sep == "," else [])
        return self.move()

    def move(self) -> Alg:
        base = self.peek()
        if base not in BASE_LETTERS:
            raise self.error(f"unknown move {base!r}")
        self.pos += 1
        if self.peek() == "w" and base in FACE_LETTERS:  # Rw == r
            base = base.lower()
            self.pos += 1
        amount = self.number(default=1)
        if self.peek() == "'":
            amount = -amount
            self.pos += 1
        token = make_token(base, amount)
        return [token] if token else []

    def expect(self, char: str) -> None:
        if self.peek() != char:
            raise self.error(f"expected {char!r}")
        self.pos += 1


def parse(text: str) -> Alg:
    """Parse Singmaster notation into a list of canonical tokens."""
    return _Parser(text).parse()


def format_alg(alg: Iterable[str]) -> str:
    """Tokens -> human readable text."""
    return " ".join(alg)


# ---------------------------------------------------------------------------
# Algebra on algorithms
# ---------------------------------------------------------------------------

def invert(alg: Sequence[str]) -> Alg:
    """The inverse algorithm: reverse the order *and* invert every move.

    Like taking off socks and shoes: what you did last you undo first.
    """
    out = []
    for token in reversed(alg):
        base, amount = split_token(token)
        out.append(make_token(base, -amount))
    return out


def simplify(alg: Sequence[str]) -> Alg:
    """Merge and cancel moves of the same layer.

    Moves about the same axis commute (``R L = L R``), so when a new move arrives we
    look *back* through the trailing run of same-axis moves for the same base letter
    and add the amounts. Because we process left to right, cancellations cascade:
    ``R U U' R'`` -> ``R R'`` -> nothing.
    """
    out: Alg = []
    for token in alg:
        base, amount = split_token(token)
        i = len(out) - 1
        while i >= 0 and AXIS[out[i][0]] == AXIS[base]:
            if out[i][0] == base:
                merged = make_token(base, split_token(out[i])[1] + amount)
                if merged:
                    out[i] = merged
                else:
                    del out[i]
                break
            i -= 1
        else:  # no same-layer move to merge with
            out.append(token)
    return out


# Reflection through the plane x = 0 swaps R<->L and reverses every turn direction,
# *except* for turns about the x axis itself, which keep their absolute direction:
# R (x>0 layer, clockwise seen from +x) becomes the x<0 layer turned the same absolute
# way, which seen from -x is anticlockwise: L'.
_MIRROR_BASE = {"R": "L", "L": "R", "r": "l", "l": "r"}
_KEEPS_DIRECTION = set("Mx")


def mirror(alg: Sequence[str]) -> Alg:
    """Mirror an algorithm left <-> right (through the M slice plane)."""
    out = []
    for token in alg:
        base, amount = split_token(token)
        if base not in _KEEPS_DIRECTION:
            amount = -amount
        out.append(make_token(_MIRROR_BASE.get(base, base), amount))
    return out


def move_count(alg: Sequence[str], metric: str = "HTM") -> int:
    """Length of ``alg`` in a turn metric.

    * HTM (half-turn metric): any face turn counts 1; a slice counts 2 (it is two
      face turns plus a rotation); rotations are free.
    * QTM (quarter-turn metric): half turns count 2.
    * STM (slice-turn metric): face, wide and slice turns each count 1.
    """
    total = 0
    for token in alg:
        base, amount = split_token(token)
        quarters = 2 if amount == 2 else 1
        if base in ROTATION_LETTERS:
            continue
        is_slice = base in SLICE_LETTERS
        if metric == "HTM":
            total += 2 if is_slice else 1
        elif metric == "QTM":
            total += quarters * (2 if is_slice else 1)
        elif metric == "STM":
            total += 1
        else:
            raise ValueError(f"unknown metric {metric!r}")
    return total


def random_scramble(length: int = 25, seed: int | None = None) -> Alg:
    """A random-move scramble with no immediately cancelling moves.

    Rules (the same as old WCA scramblers): never turn the same face twice in a row,
    and never ``R L R`` style sequences (two moves on one axis followed by a third).
    Note: modern official scrambles use *random states* instead, because random moves
    do not sample the 4.3·10^19 states uniformly.
    """
    rng = random.Random(seed)
    alg: Alg = []
    while len(alg) < length:
        face = rng.choice(FACE_LETTERS)
        if alg and alg[-1][0] == face:
            continue
        if len(alg) >= 2 and AXIS[alg[-1][0]] == AXIS[face] == AXIS[alg[-2][0]]:
            continue
        alg.append(make_token(face, rng.choice((1, 2, 3))))
    return alg
