"""Verify the last-layer algorithm sets — the way a careful cuber would.

Algorithms copied from memory or from the web can contain typos. Rather than trust
them, we test properties:

* an LL algorithm must not touch the first two layers,
* a PLL algorithm must not change orientation,
* the 21 PLLs must be 21 *different* cases,
* the sets must cover every last-layer state (exhaustive tests: 216 orientation
  states and 288 permutation states).
"""

from itertools import permutations, product

import pytest

from rubik.cfop.algorithms import OLL_CORNERS, OLL_EDGES, PLL, PLL_CORNERS, PLL_EDGES
from rubik.cfop.last_layer import apply_alg, final_auf, recognise
from rubik.cfop.stages import (
    f2l_solved,
    last_layer_corners_permuted,
    last_layer_edges_oriented,
    oll_solved,
    solved_up_to_auf,
)
from rubik.cubie import CubieCube, permutation_parity
from rubik.notation import invert, parse

ALL_CASES = OLL_EDGES + OLL_CORNERS + PLL


@pytest.mark.parametrize("case", ALL_CASES, ids=lambda c: c.name)
def test_algorithm_preserves_the_first_two_layers(case):
    assert f2l_solved(apply_alg(CubieCube(), case.alg))


@pytest.mark.parametrize("case", PLL, ids=lambda c: c.name)
def test_pll_algorithm_only_permutes(case):
    after = apply_alg(CubieCube(), case.alg)
    assert oll_solved(after)
    assert after != CubieCube()


@pytest.mark.parametrize("case", PLL, ids=lambda c: c.name)
def test_pll_algorithm_is_its_own_case_solver(case):
    # Set up the case with the inverse algorithm, then the solver must find this case.
    cube = apply_alg(CubieCube(), " ".join(invert(parse(case.alg))))
    match = recognise(cube, PLL, solved_up_to_auf)
    assert match is not None
    solved = apply_alg(cube, match.auf + " " + match.case.alg)
    assert solved.apply(final_auf(solved)) == CubieCube()


def _canonical(cube: CubieCube) -> tuple:
    """A PLL case up to the U turns before and after: the smallest representative."""
    aufs = [CubieCube().apply(a) for a in ("", "U", "U2", "U'")]
    variants = (before * cube * after for before in aufs for after in aufs)
    return min((v.cp, v.ep) for v in variants)


def test_the_21_pll_cases_are_all_different():
    shapes = {_canonical(apply_alg(CubieCube(), c.alg)) for c in PLL}
    assert len(shapes) == 21


# -- exhaustive coverage ------------------------------------------------------------

def all_oll_states():
    for co in product(range(3), repeat=4):
        if sum(co) % 3:
            continue
        for eo in product(range(2), repeat=4):
            if sum(eo) % 2:
                continue
            yield CubieCube(co=co + (0,) * 4, eo=eo + (0,) * 8)


def all_pll_states():
    for cp in permutations(range(4)):
        for ep in permutations(range(4)):
            if permutation_parity(cp) == permutation_parity(ep):
                yield CubieCube(cp=cp + (4, 5, 6, 7), ep=ep + tuple(range(4, 12)))


def test_counts_of_last_layer_states():
    assert len(list(all_oll_states())) == 216
    assert len(list(all_pll_states())) == 288


def test_two_look_oll_solves_every_orientation():
    for cube in all_oll_states():
        m = recognise(cube, OLL_EDGES, last_layer_edges_oriented)
        if m:
            cube = apply_alg(cube, f"{m.auf} {m.case.alg}")
        m = recognise(cube, OLL_CORNERS, oll_solved)
        if m:
            cube = apply_alg(cube, f"{m.auf} {m.case.alg}")
        assert oll_solved(cube)


def test_full_pll_solves_every_permutation_in_one_look():
    for cube in all_pll_states():
        m = recognise(cube, PLL, solved_up_to_auf)
        if m:
            cube = apply_alg(cube, f"{m.auf} {m.case.alg}")
        assert solved_up_to_auf(cube)


def test_two_look_pll_solves_every_permutation():
    for cube in all_pll_states():
        for cases, goal in ((PLL_CORNERS, last_layer_corners_permuted), (PLL_EDGES, solved_up_to_auf)):
            m = recognise(cube, cases, goal)
            if m:
                cube = apply_alg(cube, f"{m.auf} {m.case.alg}")
        assert solved_up_to_auf(cube)
