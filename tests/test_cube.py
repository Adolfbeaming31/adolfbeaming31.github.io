"""Tests for rubik.cube: the facelet model and its moves.

A cube state is a 54-character string. A move is a permutation of the 54
positions. Many tests below are *group-theory facts* about the Rubik's Cube:
they are a great way to test a cube model because they are easy to state and
very hard to satisfy by accident.
"""

import pytest

from rubik.cube import Cube, MOVES, SOLVED


def apply_many(cube, moves, times=1):
    for _ in range(times):
        for m in moves.split():
            cube = cube.apply_move(m)
    return cube


def test_solved_cube_is_solved():
    assert Cube().is_solved()
    assert Cube().facelets == SOLVED


def test_cube_is_immutable_value_object():
    c = Cube()
    d = c.apply_move("R")
    assert c.is_solved()  # the original is untouched
    assert d != c
    assert d == Cube().apply_move("R")  # equality by value
    assert hash(d) == hash(Cube().apply_move("R"))


@pytest.mark.parametrize("face", list("URFDLB") + list("MES") + list("xyz") + list("urfdlb"))
def test_every_move_has_order_four(face):
    c = apply_many(Cube(), face, times=4)
    assert c == Cube()
    assert apply_many(Cube(), face, times=1) != Cube()


@pytest.mark.parametrize("face", list("URFDLBMESxyzurfdlb"))
def test_prime_and_double_moves(face):
    assert apply_many(Cube(), f"{face} {face}'") == Cube()
    assert apply_many(Cube(), f"{face} {face}") == apply_many(Cube(), f"{face}2")


def test_R_moves_front_stickers_to_the_up_face():
    c = Cube().apply_move("R")
    up = c.face("U")
    # The right column of U (U3, U6, U9) now shows the Front colour.
    assert [up[2], up[5], up[8]] == ["F", "F", "F"]
    # The rest of U is untouched.
    assert [up[i] for i in (0, 1, 3, 4, 6, 7)] == ["U"] * 6


def test_U_moves_front_stickers_to_the_left_face():
    # Turning U clockwise (seen from above) carries the top row of F to L.
    c = Cube().apply_move("U")
    assert c.face("L")[:3] == "FFF"
    assert c.face("F")[:3] == "RRR"


def test_face_turns_never_move_centres():
    c = apply_many(Cube(), "R U F D L B R' U2 F'")
    for f, face in enumerate("URFDLB"):
        assert c.facelets[9 * f + 4] == face


def test_sexy_move_has_order_six():
    # (R U R' U') is the most famous commutator; six repetitions solve it.
    for k in range(1, 6):
        assert not apply_many(Cube(), "R U R' U'", times=k).is_solved()
    assert apply_many(Cube(), "R U R' U'", times=6).is_solved()


def test_RU_has_order_105():
    # A classic group-theory fact: the element R·U has order 105 = 3·5·7.
    assert apply_many(Cube(), "R U", times=105).is_solved()
    assert not apply_many(Cube(), "R U", times=35).is_solved()
    assert not apply_many(Cube(), "R U", times=21).is_solved()
    assert not apply_many(Cube(), "R U", times=15).is_solved()


def test_slice_move_equals_outer_turns_and_rotation():
    # M turns the middle layer like L, so M = R L' x' (up to nothing at all).
    assert Cube().apply_move("M") == apply_many(Cube(), "R L' x'")


def test_wide_move_equals_face_plus_slice():
    assert Cube().apply_move("r") == apply_many(Cube(), "R M'")


def test_whole_cube_rotation_keeps_the_cube_solved():
    for rotation in ("x", "y", "z", "x y2 z'"):
        c = apply_many(Cube(), rotation)
        assert c.is_solved()
        assert c != Cube()  # ... but the colours now face other directions


def test_unknown_move_is_rejected():
    with pytest.raises(ValueError):
        Cube().apply_move("Q")


def test_cube_from_string_validates_sticker_counts():
    with pytest.raises(ValueError):
        Cube("U" * 54)
    with pytest.raises(ValueError):
        Cube(SOLVED[:-1])


def test_moves_table_contains_permutations_of_54():
    for name, perm in MOVES.items():
        assert sorted(perm) == list(range(54)), name
