"""Tests for rubik.search: generic, problem-agnostic search engines.

The engines know nothing about cubes: they take a start state, a goal test, a list
of moves and an ``apply(state, move)`` function. That makes them reusable for the
whole cube, for the cross only, for one F2L pair — and easy to test on toy problems.
"""

import pytest

from rubik.cube import FACE_TURNS, MOVES, SOLVED, Cube
from rubik.cubie import CubieCube
from rubik.search import (
    bfs,
    count_states_by_depth,
    ida_star,
    iddfs,
    is_redundant,
    misplaced_pieces_heuristic,
)


def apply_facelets(state: str, move: str) -> str:
    """Fast move application on raw 54-char strings."""
    return "".join([state[i] for i in MOVES[move]])


def scrambled(alg: str) -> str:
    return Cube().apply(alg).facelets


def is_solved(state: str) -> bool:
    return state == SOLVED


def check(path, start):
    """A returned path must really lead from start to the goal."""
    state = start
    for m in path:
        state = apply_facelets(state, m)
    assert is_solved(state)


# -- move pruning ------------------------------------------------------------------

def test_redundant_move_pairs():
    assert is_redundant("R", "R2")      # same face twice: merge into one move
    assert is_redundant("L", "R")       # opposite faces commute: only allow R then L
    assert not is_redundant("R", "L")
    assert not is_redundant("R", "U")
    assert not is_redundant(None, "R")  # first move of a sequence


def test_pruned_sequences_of_length_two_match_distinct_states():
    # Every non-redundant pair of moves gives a different state (and vice versa):
    # 243 is exactly the number of cube states at distance 2.
    pairs = [(a, b) for a in FACE_TURNS for b in FACE_TURNS if not is_redundant(a, b)]
    assert len(pairs) == 243


def test_state_space_grows_exponentially():
    # The famous sequence 1, 18, 243, 3240, ... (OEIS A080601, half-turn metric).
    assert count_states_by_depth(SOLVED, FACE_TURNS, apply_facelets, 3) == [1, 18, 243, 3240]


# -- the engines ---------------------------------------------------------------------

@pytest.mark.parametrize("engine", [bfs, iddfs])
@pytest.mark.parametrize("scramble, optimal", [("R", 1), ("R U", 2), ("R U R'", 3), ("F2 U' R L", 4)])
def test_uninformed_engines_find_optimal_solutions(engine, scramble, optimal):
    start = scrambled(scramble)
    result = engine(start, is_solved, FACE_TURNS, apply_facelets, max_depth=5)
    assert len(result.path) == optimal
    check(result.path, start)


def test_engines_report_failure_beyond_max_depth():
    start = scrambled("R U F")
    assert bfs(start, is_solved, FACE_TURNS, apply_facelets, max_depth=2).path is None
    assert iddfs(start, is_solved, FACE_TURNS, apply_facelets, max_depth=2).path is None


def test_bfs_of_solved_state_is_the_empty_path():
    assert bfs(SOLVED, is_solved, FACE_TURNS, apply_facelets).path == []


def test_ida_star_is_optimal_and_expands_fewer_nodes():
    start = scrambled("F2 U' R L")
    h = lambda s: misplaced_pieces_heuristic(CubieCube.from_cube(Cube(s)))
    informed = ida_star(start, is_solved, FACE_TURNS, apply_facelets, h, max_depth=6)
    blind = iddfs(start, is_solved, FACE_TURNS, apply_facelets, max_depth=6)
    assert len(informed.path) == len(blind.path) == 4
    check(informed.path, start)
    # A heuristic lets the search skip whole subtrees: that is the point of IDA*.
    assert informed.nodes < blind.nodes


def test_misplaced_pieces_heuristic_is_admissible_on_examples():
    # A heuristic is *admissible* if it never overestimates the true distance.
    for alg, distance in [("", 0), ("R", 1), ("R U", 2), ("R U F", 3)]:
        h = misplaced_pieces_heuristic(CubieCube().apply(alg))
        assert h <= distance
    assert misplaced_pieces_heuristic(CubieCube()) == 0
    assert misplaced_pieces_heuristic(CubieCube().apply("R")) == 1


def test_ida_star_reports_a_lower_bound():
    # Every completed iteration proves "no solution this short": a lower bound.
    start = scrambled("F2 U' R L")
    found = iddfs(start, is_solved, FACE_TURNS, apply_facelets, max_depth=6)
    assert found.lower_bound == 4 and not found.timed_out
    too_deep = iddfs(start, is_solved, FACE_TURNS, apply_facelets, max_depth=2)
    assert too_deep.path is None and too_deep.lower_bound == 3


def test_ida_star_gives_up_at_the_deadline():
    import time

    start = scrambled("F2 U' R L B D2 F' U2")
    started = time.monotonic()
    result = iddfs(start, is_solved, FACE_TURNS, apply_facelets, max_depth=8, deadline=started + 0.2)
    assert result.timed_out and result.path is None
    assert 1 <= result.lower_bound <= 8      # what was proven before time ran out
    assert time.monotonic() - started < 1.0
