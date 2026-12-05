"""Recognising and solving a last-layer stage.

A human recognises a case by its sticker pattern, then turns U until the case is in
the orientation the algorithm expects (the "AUF", *adjust U face*), and executes it.

The tutor imitates this literally — "generate and test":

    for each AUF in ("", U, U', U2):
        for each case in the algorithm set:
            if goal(cube · AUF · alg): that's our case!

With at most 4 × 21 tries this is instant, needs no hand-written recognition rules,
and can never mis-recognise a case: the goal predicate is the judge.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable

from ..cubie import CubieCube
from ..notation import parse
from .algorithms import Case

AUFS = ("", "U", "U'", "U2")
Goal = Callable[[CubieCube], bool]


def apply_alg(cube: CubieCube, alg: str) -> CubieCube:
    """Apply any algorithm — including slices, wide moves and rotations.

    Cubie moves are face turns only, so we go through the facelet model, which knows
    every move, and read the pieces back relative to the centres.
    """
    return CubieCube.from_cube(cube.to_cube().apply(alg))


@dataclass
class Match:
    auf: str
    case: Case

    @property
    def moves(self) -> list[str]:
        return parse(self.auf) + parse(self.case.alg)


def recognise(cube: CubieCube, cases: Iterable[Case], goal: Goal) -> Match | None:
    """The first (AUF, case) whose algorithm reaches ``goal``; ``None`` if already there."""
    if goal(cube):
        return None
    cases = tuple(cases)
    for auf in AUFS:
        before = cube.apply(auf)
        for case in cases:
            if goal(apply_alg(before, case.alg)):
                return Match(auf, case)
    raise LookupError("no algorithm in the set solves this case")


def final_auf(cube: CubieCube) -> str:
    """The last U turn that completes a cube which is solved up to AUF."""
    for auf in AUFS:
        if cube.apply(auf) == CubieCube():
            return auf
    raise ValueError("cube is not solved up to a U turn")

