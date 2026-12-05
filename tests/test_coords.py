"""Tests for rubik.coords: compressing a cube state into small integers.

A *coordinate* is a function state -> 0..N-1 that captures one aspect of the state
(e.g. only the corner twists). Coordinates are what make fast search possible: a
move becomes a table lookup ``table[coord][move]`` instead of shuffling 54 stickers.
"""

import random

import pytest

from rubik import coords
from rubik.cube import FACE_TURNS
from rubik.cubie import CubieCube

RNG = random.Random(2024)
RANDOM_CUBES = [CubieCube.random(RNG) for _ in range(20)]


def test_combination_ranking_is_a_bijection():
    from itertools import combinations

    ranks = sorted(coords.comb_rank(list(c)) for c in combinations(range(12), 4))
    assert ranks == list(range(495))  # C(12, 4) = 495
    for r in (0, 17, 494):
        assert coords.comb_rank(coords.comb_unrank(r, 4)) == r


def test_permutation_ranking_is_a_bijection():
    from itertools import permutations

    ranks = sorted(coords.perm_rank(list(p)) for p in permutations(range(5)))
    assert ranks == list(range(120))
    assert coords.perm_rank([0, 1, 2, 3]) == 0            # identity first
    assert coords.perm_unrank(23, 4) == [3, 2, 1, 0]       # reversed last


@pytest.mark.parametrize(
    "name, size",
    [("twist", 2187), ("flip", 2048), ("slice_sorted", 11880), ("u_edges", 11880),
     ("d_edges", 11880), ("corners", 40320)],
)
def test_coordinate_sizes(name, size):
    assert coords.COORDS[name].size == size


@pytest.mark.parametrize("name", ["twist", "flip", "slice_sorted", "u_edges", "d_edges", "corners"])
def test_coordinate_is_a_function_of_the_partial_state(name):
    """set(get(cube)) must reproduce the same coordinate value (rank/unrank round trip)."""
    c = coords.COORDS[name]
    for cube in RANDOM_CUBES:
        value = c.get(cube)
        assert 0 <= value < c.size
        assert c.get(c.set(value)) == value


def test_solved_values():
    solved = CubieCube()
    assert coords.COORDS["twist"].get(solved) == 0
    assert coords.COORDS["flip"].get(solved) == 0
    assert coords.COORDS["corners"].get(solved) == 0


@pytest.mark.parametrize("name", ["twist", "flip", "slice_sorted", "u_edges", "d_edges", "corners"])
def test_move_on_coordinate_agrees_with_move_on_cube(name):
    """The key property behind move tables: moving then measuring == measuring then moving."""
    c = coords.COORDS[name]
    for cube in RANDOM_CUBES[:5]:
        for move in FACE_TURNS:
            after = cube * CubieCube.move(move)
            assert c.get(after) == c.get(c.apply(c.set(c.get(cube)), move))


def test_ud_edges_coordinate_lives_in_phase_two():
    # After phase-2 moves only, the 8 U/D edges stay in the U and D layers.
    cube = CubieCube().apply("U R2 D' F2 L2 U2 B2")
    value = coords.ud_edges(cube)
    assert 0 <= value < 40320
    assert coords.ud_edges(CubieCube()) == 0


def test_phase_one_goal_is_the_subgroup_G1():
    # G1 = <U, D, R2, L2, F2, B2>: no twist, no flip, slice edges in the slice.
    g1 = CubieCube().apply("U R2 D' F2 L2 U2 B2")
    assert coords.in_g1(g1)
    assert not coords.in_g1(CubieCube().apply("R"))
