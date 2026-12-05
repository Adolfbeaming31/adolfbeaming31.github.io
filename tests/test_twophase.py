"""Tests for rubik.twophase: Kociemba's two-phase algorithm and an optimal solver.

Every solution is checked by *applying it* to the scrambled cube — tests should
verify outcomes, not re-implement the algorithm.
"""

import random

import pytest

from rubik.cube import Cube
from rubik.cubie import CubieCube, InvalidCube
from rubik.notation import invert, parse, random_scramble
from rubik.twophase import optimal_solve, solve

pytestmark = pytest.mark.slow


def solves(cube: CubieCube, moves: list[str]) -> bool:
    return cube.apply(moves) == CubieCube()


def test_solved_cube_needs_no_moves():
    assert solve(CubieCube()).moves == []


@pytest.mark.parametrize("seed", range(5))
def test_two_phase_solves_random_states(seed):
    cube = CubieCube.random(random.Random(seed))
    result = solve(cube, target_length=22, timeout=10)
    assert solves(cube, result.moves)
    assert len(result.moves) <= 22  # God's number is 20; two-phase gets close quickly
    # The solution really is "reach G1, then finish inside G1".
    assert result.moves == result.phase1 + result.phase2
    assert set(t for t in result.phase2) <= {"U", "U2", "U'", "D", "D2", "D'", "R2", "L2", "F2", "B2"}


def test_two_phase_accepts_a_facelet_cube():
    cube = Cube().apply("R U R' U' F2 D L'")
    result = solve(cube)
    assert cube.apply(result.moves).is_solved()


def test_two_phase_rejects_impossible_cubes():
    with pytest.raises(InvalidCube):
        solve(CubieCube(co=(1,) + (0,) * 7))


def test_two_phase_finds_short_solutions_for_short_scrambles():
    scramble = parse("R U F D L B")
    result = solve(CubieCube().apply(scramble), target_length=6, timeout=10)
    assert len(result.moves) == 6


@pytest.mark.parametrize("seed", range(4))
def test_optimal_solver_matches_scramble_length(seed):
    # Short random scrambles are almost always optimal already; the solver may only
    # find something shorter or equal, never longer.
    scramble = random_scramble(6, seed=seed)
    cube = CubieCube().apply(scramble)
    moves = optimal_solve(cube, max_depth=8)
    assert moves is not None and solves(cube, moves)
    assert len(moves) <= len(scramble)


def test_optimal_solver_finds_the_known_shortest_solution():
    # The sexy move R U R' U' is 4 moves, and nothing shorter undoes it.
    cube = CubieCube().apply("R U R' U'")
    assert optimal_solve(cube) == invert(parse("R U R' U'"))


def test_optimal_solver_gives_up_beyond_max_depth():
    cube = CubieCube().apply(random_scramble(7, seed=1))
    assert optimal_solve(cube, max_depth=3) is None
