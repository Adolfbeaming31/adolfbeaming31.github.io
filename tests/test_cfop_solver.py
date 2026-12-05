"""End-to-end tests of the CFOP tutor."""

import pytest

from rubik.cfop.solver import solve_cfop, describe
from rubik.cube import Cube
from rubik.cubie import InvalidCube
from rubik.notation import random_scramble

pytestmark = pytest.mark.slow


@pytest.mark.parametrize("seed", range(3))
@pytest.mark.parametrize("last_layer", ["4LLL", "full-pll"])
def test_cfop_solves_scrambles(seed, last_layer):
    cube = Cube().apply(random_scramble(25, seed=seed))
    solution = solve_cfop(cube, last_layer=last_layer)
    assert cube.apply(solution.moves).is_solved()
    # Each step's recorded state is the previous one plus its moves.
    state = cube
    for step in solution.steps:
        state = state.apply(step.moves)
        assert step.cube_after == state


def test_stage_order():
    cube = Cube().apply(random_scramble(25, seed=5))
    stages = [s.stage for s in solve_cfop(cube).steps]
    assert stages[0] == "Cross"
    assert stages[1:5] == ["F2L"] * 4
    assert stages[5:7] == ["OLL", "OLL"]
    assert stages[7:9] == ["PLL", "PLL"]


def test_cross_on_another_face_starts_with_a_rotation():
    cube = Cube().apply(random_scramble(25, seed=1))
    solution = solve_cfop(cube, cross_face="U")  # white cross on the standard scheme
    assert solution.steps[0].stage == "Rotation"
    assert "trắng" in solution.steps[0].explanation
    assert "trắng" in solution.steps[1].title
    assert cube.apply(solution.moves).is_solved()


def test_skipped_steps_are_reported():
    # A cube that only needs a PLL: OLL looks are skips.
    cube = Cube().apply("R U R' U' R' F R2 U' R' U' R U R' F'")  # a T-perm
    solution = solve_cfop(cube, last_layer="full-pll")
    oll = [s for s in solution.steps if s.stage == "OLL"]
    assert all(s.moves == [] and "skip" in s.explanation for s in oll)
    pll = [s for s in solution.steps if s.stage == "PLL"]
    assert pll[0].case.name == "T"


def test_description_mentions_every_stage():
    text = describe(solve_cfop(Cube().apply(random_scramble(20, seed=2))))
    for word in ("Cross", "F2L", "OLL", "PLL", "Tổng"):
        assert word in text


def test_impossible_cube_is_rejected():
    s = list(Cube().facelets)
    s[8], s[9] = s[9], s[8]  # swap two stickers of the URF corner
    with pytest.raises(InvalidCube):
        solve_cfop(Cube("".join(s)))
