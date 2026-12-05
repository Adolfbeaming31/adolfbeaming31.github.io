"""Tests for rubik.tables: move tables and pruning tables (pattern databases).

These tests build the tables on first run (about half a minute in pure Python) and
then reuse the on-disk cache, see ``rubik.tables.cache_dir``.
"""

import random

import pytest

from rubik import coords
from rubik.cube import FACE_TURNS
from rubik.cubie import CubieCube
from rubik.notation import random_scramble
from rubik.tables import SLICE_SOLVED_COMB, move_table, pruning_table

pytestmark = pytest.mark.slow


@pytest.mark.parametrize("name", ["twist", "flip", "slice_sorted", "corners"])
def test_move_table_matches_the_cubie_model(name):
    coord = coords.COORDS[name]
    table = move_table(name)
    rng = random.Random(3)
    for _ in range(10):
        cube = CubieCube.random(rng)
        for k, move in enumerate(FACE_TURNS):
            expected = coord.get(cube * CubieCube.move(move))
            assert table[coord.get(cube) * 18 + k] == expected


def phase1_heuristic(cube: CubieCube) -> int:
    s = coords.edge_subset(cube, coords.SLICE_EDGES) // 24
    return max(
        pruning_table("phase1_twist")[s * 2187 + coords.twist(cube)],
        pruning_table("phase1_flip")[s * 2048 + coords.flip(cube)],
    )


def test_pruning_tables_are_zero_exactly_on_the_goal():
    assert pruning_table("phase1_twist")[SLICE_SOLVED_COMB * 2187] == 0
    assert pruning_table("phase1_twist").count(0) == 1
    assert pruning_table("phase2_corners")[0] == 0


def test_pruning_tables_are_complete():
    # No entry is left at 255: every abstract state was reached by the BFS.
    for name in ("phase1_twist", "phase1_flip", "phase2_corners", "phase2_edges", "corners"):
        assert 255 not in pruning_table(name)


def test_known_maximum_depths():
    # Published values: the deepest (slice, twist) and (slice, flip) states need 9 moves.
    assert max(pruning_table("phase1_twist")) == 9
    assert max(pruning_table("phase1_flip")) == 9


def test_phase1_heuristic_is_admissible():
    """h(state) <= length of any scramble that produced it (a distance upper bound)."""
    for seed in range(30):
        n = seed % 10
        cube = CubieCube().apply(random_scramble(n, seed=seed))
        assert phase1_heuristic(cube) <= n


def test_a_single_quarter_turn_of_R_is_one_move_from_G1():
    assert phase1_heuristic(CubieCube().apply("R")) == 1
    assert phase1_heuristic(CubieCube().apply("R2")) == 0  # R2 is a G1 move
