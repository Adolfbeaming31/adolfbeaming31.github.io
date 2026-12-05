"""Tests for the first two CFOP stages: the cross and F2L.

Both are small search problems on *some* of the pieces: we check that the solutions
reach their goal, keep what was already solved, and are optimal where promised.
"""

import random

import pytest

from rubik.cfop.cross import all_optimal_crosses, cross_db, cross_distance, solve_cross
from rubik.cfop.f2l import F2L_MOVES, solve_f2l, solve_pair
from rubik.cfop.pieces import PieceGroup, transitions
from rubik.cfop.stages import CROSS_EDGES, cross_solved, f2l_solved, slot_solved
from rubik.cube import FACE_TURNS
from rubik.cubie import CubieCube
from rubik.notation import invert, parse

pytestmark = pytest.mark.slow

RNG = random.Random(11)
CUBES = [CubieCube.random(RNG) for _ in range(4)]


def test_piece_transitions_agree_with_the_cubie_model():
    group = PieceGroup(CROSS_EDGES + (("c", 0), ("c", 4)))
    for cube in CUBES:
        for k, move in enumerate(FACE_TURNS):
            assert group.apply(group.values(cube), k) == group.values(cube * CubieCube.move(move))


def test_each_move_permutes_the_24_piece_values():
    for kind in ("c", "e"):
        for table in transitions()[kind]:
            assert sorted(table) == list(range(24))


def test_cross_database_has_190080_reachable_states_and_max_depth_8():
    table = cross_db().table
    reachable = [d for d in table if d != 255]
    assert len(reachable) == 12 * 11 * 10 * 9 * 2**4
    assert max(reachable) == 8  # every cross can be solved in at most 8 moves


@pytest.mark.parametrize("cube", CUBES)
def test_cross_solution_is_optimal_and_correct(cube):
    moves = solve_cross(cube)
    assert cross_solved(cube.apply(moves))
    assert len(moves) == cross_distance(cube) <= 8


def test_cross_of_a_known_case():
    # Undo two moves that break the cross: the optimal cross is the inverse.
    cube = CubieCube().apply("F R")
    assert solve_cross(cube) == invert(parse("F R"))


def test_alternative_crosses_are_all_optimal():
    cube = CUBES[0]
    options = all_optimal_crosses(cube, limit=10)
    assert len(options) >= 1
    for moves in options:
        assert len(moves) == cross_distance(cube)
        assert cross_solved(cube.apply(moves))


def test_a_pair_is_inserted_without_breaking_the_cross():
    # Take a solved cube, pull the FR pair out with R U R', and ask for it back.
    cube = CubieCube().apply("R U R'")
    moves = solve_pair(cube, "FR", solved_slots=["FL", "BL", "BR"])
    assert moves == parse("R U' R'")


@pytest.mark.parametrize("cube", CUBES[:2])
def test_f2l_solves_all_pairs_without_D_moves(cube):
    cube = cube.apply(solve_cross(cube))
    steps = solve_f2l(cube)
    assert sorted(s.slot for s in steps) == ["BL", "BR", "FL", "FR"]
    for step in steps:
        assert all(m in F2L_MOVES for m in step.moves)
        cube = cube.apply(step.moves)
        assert cross_solved(cube) and slot_solved(cube, step.slot)
    assert f2l_solved(cube)


def test_f2l_requires_the_cross():
    with pytest.raises(ValueError):
        solve_f2l(CubieCube().apply("F"))
