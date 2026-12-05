"""Tests for rubik.cubie: the cubie model and the laws of the cube group.

The facelet model says *which colour is where*. The cubie model says *which piece
is where and how it is twisted*. It is smaller (20 pieces instead of 54 stickers)
and exposes the invariants that make exactly 1/12 of all sticker assignments
reachable.
"""

import random

import pytest

from rubik.cube import Cube
from rubik.cubie import (
    CORNER_FACELETS,
    CORNER_NAMES,
    EDGE_NAMES,
    NUMBER_OF_STATES,
    CubieCube,
    InvalidCube,
)
from rubik.geometry import cross, dot, facelet_location
from rubik.notation import random_scramble


def test_piece_names_follow_kociemba_order():
    assert CORNER_NAMES == ("URF", "UFL", "ULB", "UBR", "DFR", "DLF", "DBL", "DRB")
    assert EDGE_NAMES == ("UR", "UF", "UL", "UB", "DR", "DF", "DL", "DB", "FR", "FL", "BL", "BR")


def test_corner_stickers_are_listed_in_the_same_rotational_order():
    # Corner twist arithmetic only works if every corner lists its stickers in the
    # same rotational sense. The sign of the triple product n1·(n2×n3) tells the sense.
    signs = set()
    for stickers in CORNER_FACELETS:
        n1, n2, n3 = (facelet_location(i)[1] for i in stickers)
        signs.add(dot(n1, cross(n2, n3)))
    assert len(signs) == 1


def test_solved_cube_round_trip():
    assert CubieCube.from_cube(Cube()) == CubieCube()
    assert CubieCube().to_cube() == Cube()


@pytest.mark.parametrize("seed", range(10))
def test_facelet_cubie_round_trip_on_scrambles(seed):
    cube = Cube().apply(random_scramble(30, seed=seed))
    assert CubieCube.from_cube(cube).to_cube() == cube


def test_R_matches_the_table_published_by_kociemba():
    r = CubieCube.from_cube(Cube().apply("R"))
    c = {name: i for i, name in enumerate(CORNER_NAMES)}
    e = {name: i for i, name in enumerate(EDGE_NAMES)}
    assert r.cp == tuple(c[n] for n in ("DFR", "UFL", "ULB", "URF", "DRB", "DLF", "DBL", "UBR"))
    assert r.co == (2, 0, 0, 1, 1, 0, 0, 2)
    assert r.ep == tuple(e[n] for n in ("FR", "UF", "UL", "UB", "BR", "DF", "DL", "DB", "DR", "FL", "BL", "UR"))
    assert r.eo == (0,) * 12  # R and L never flip edges in this convention


def test_F_flips_four_edges():
    assert sum(CubieCube.from_cube(Cube().apply("F")).eo) == 4


@pytest.mark.parametrize("seed", range(5))
def test_multiplication_agrees_with_the_facelet_model(seed):
    alg = random_scramble(20, seed=seed)
    product = CubieCube()
    for move in alg:
        product = product * CubieCube.move(move)
    assert product == CubieCube.from_cube(Cube().apply(alg))


def test_inverse():
    c = CubieCube.from_cube(Cube().apply("R U F' L2 D B'"))
    assert c * c.inverse() == CubieCube()
    assert c.inverse() * c == CubieCube()


def test_rotated_cube_is_read_relative_to_its_centres():
    # After a y rotation the cube is still solved — only the viewpoint changed.
    assert CubieCube.from_cube(Cube().apply("y")) == CubieCube()


# -- invariants ----------------------------------------------------------------------

def test_reachable_states_pass_verification():
    for seed in range(10):
        CubieCube.from_cube(Cube().apply(random_scramble(25, seed=seed))).verify()


def test_twisted_corner_is_detected():
    c = CubieCube(co=(1, 0, 0, 0, 0, 0, 0, 0))
    with pytest.raises(InvalidCube, match="twist"):
        c.verify()


def test_flipped_edge_is_detected():
    c = CubieCube(eo=(1,) + (0,) * 11)
    with pytest.raises(InvalidCube, match="flip"):
        c.verify()


def test_single_edge_swap_is_detected():
    ep = list(range(12))
    ep[0], ep[1] = ep[1], ep[0]
    with pytest.raises(InvalidCube, match="parity"):
        CubieCube(ep=tuple(ep)).verify()


def test_impossible_sticker_colours_are_detected():
    # Swap two stickers of one corner: no real piece has that colour order.
    s = list(Cube().facelets)
    a, b = CORNER_FACELETS[0][0], CORNER_FACELETS[0][1]
    s[a], s[b] = s[b], s[a]
    with pytest.raises(InvalidCube):
        CubieCube.from_cube(Cube("".join(s)))


def test_number_of_states():
    # 8! · 3^7 · 12! · 2^11 / 2  — the famous 43 quintillion.
    assert NUMBER_OF_STATES == 43_252_003_274_489_856_000


def test_random_state_is_valid_and_reproducible():
    rng = random.Random(7)
    states = [CubieCube.random(rng) for _ in range(20)]
    for s in states:
        s.verify()
        assert CubieCube.from_cube(s.to_cube()) == s
    assert len(set(states)) == 20


def test_two_centres_of_the_same_colour_are_invalid():
    # Swap a white centre sticker with a red edge sticker: counts stay 9 each, but
    # two centres are now red and no centre is white.
    s = list(Cube().facelets)
    s[4], s[10] = s[10], s[4]
    with pytest.raises(InvalidCube) as info:
        CubieCube.from_cube(Cube("".join(s)))
    assert info.value.kind == "colors"
