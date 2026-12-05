"""Tests for rubik.tutor: hints that combine the machine's and the teacher's view."""

import pytest

from rubik.cube import Cube
from rubik.cubie import CubieCube
from rubik.notation import invert, parse, random_scramble
from rubik.tutor import best_first_moves, cfop_stage, hint, shortest_solution

pytestmark = pytest.mark.slow


def test_shortest_solution_is_proven_optimal_when_close():
    cube = Cube().apply("R U R' U' F")
    result = shortest_solution(cube)
    assert result.optimal
    assert len(result.moves) == 5
    assert cube.apply(result.moves).is_solved()


def test_shortest_solution_falls_back_to_two_phase_when_far():
    cube = Cube().apply(random_scramble(30, seed=4))
    result = shortest_solution(cube)
    assert not result.optimal
    assert cube.apply(result.moves).is_solved()


def test_best_first_moves_lists_every_optimal_start():
    # R U is undone by U' R'. Only U' starts an optimal solution.
    assert best_first_moves(Cube().apply("R U")) == (2, ["U'"])
    # R L can be undone starting with either R' or L' (they commute).
    distance, moves = best_first_moves(Cube().apply("R L"))
    assert distance == 2 and sorted(moves) == ["L'", "R'"]


@pytest.mark.parametrize(
    "alg, stage",
    [
        ("", "Solved"),
        ("F", "Cross"),
        ("R U R'", "F2L (3/4)"),
        ("F R U R' U' F'", "OLL"),
        ("R U R' U' R' F R2 U' R' U' R U R' F'", "PLL"),
        ("U", "AUF"),
    ],
)
def test_cfop_stage_detection(alg, stage):
    assert cfop_stage(Cube().apply(alg)) == stage


def test_hint_combines_both_views():
    cube = Cube().apply("R U R' U'")  # a "broken" F2L pair
    h = hint(cube)
    assert h.stage.startswith("F2L")
    assert h.next_step.stage == "F2L"
    assert h.shortest.optimal and h.shortest.moves == invert(parse("R U R' U'"))
    assert "F2L" in h.text()


def test_hint_on_solved_cube():
    assert hint(Cube()).text() == "Khối Rubik đã được giải xong!"


# The PLL cases that used to take ~50 s in the browser: the heuristics see a
# last-layer state as almost solved (no twist, no flip, middle edges home), so proving
# optimality needs an exhaustive search 12-14 moves deep.
@pytest.mark.parametrize("name", ["E", "Na"])
def test_shortest_solution_respects_its_time_budget_on_hard_pll_cases(name):
    import time

    from rubik.cfop.algorithms import PLL

    alg = next(c.alg for c in PLL if c.name == name)
    cube = Cube().apply(invert(parse(alg)))
    started = time.monotonic()
    result = shortest_solution(cube, budget=1.0)
    assert time.monotonic() - started < 3.0
    assert cube.apply(result.moves).is_solved()
    # Not proven, but honest: a lower bound from the completed IDA* iterations.
    assert not result.optimal and 1 <= result.lower_bound < len(result.moves)


def test_best_first_moves_gives_up_at_the_budget():
    from rubik.cfop.algorithms import PLL

    alg = next(c.alg for c in PLL if c.name == "E")
    assert best_first_moves(Cube().apply(invert(parse(alg))), max_depth=14, budget=0.5) == (-1, [])
