"""Tests for rubik.notation: algorithms as data.

In Singmaster notation an *algorithm* ("alg") is a sequence of move tokens.
Once algs are plain lists we can compute with them: invert, mirror, simplify,
count moves — all things a cuber does in their head.
"""

import random

import pytest

from rubik.cube import Cube
from rubik.geometry import facelet_index, facelet_location
from rubik.notation import (
    format_alg,
    invert,
    mirror,
    move_count,
    parse,
    random_scramble,
    simplify,
)


# -- parsing -----------------------------------------------------------------

@pytest.mark.parametrize(
    "text, tokens",
    [
        ("R U R' U'", ["R", "U", "R'", "U'"]),
        ("RUR'U'", ["R", "U", "R'", "U'"]),           # spaces are optional
        ("R U2' F", ["R", "U2", "F"]),                  # U2' is the same as U2
        ("Rw U Rw'", ["r", "U", "r'"]),                 # Rw is the WCA spelling of r
        ("(R U R' U')2", ["R", "U", "R'", "U'"] * 2),   # repetition of a group
        ("[R, U]", ["R", "U", "R'", "U'"]),             # commutator [A, B] = A B A' B'
        ("[R: U]", ["R", "U", "R'"]),                   # conjugate  [A: B] = A B A'
        ("R’ U", ["R'", "U"]),                          # typographic apostrophe from web pages
        ("", []),
    ],
)
def test_parse(text, tokens):
    assert parse(text) == tokens


def test_parse_rejects_garbage():
    with pytest.raises(ValueError):
        parse("R Q")
    with pytest.raises(ValueError):
        parse("(R U")


def test_format_round_trip():
    alg = "R U R' U' r2 M' x y2"
    assert format_alg(parse(alg)) == alg


# -- algebra on algorithms -------------------------------------------------------

def test_invert_reverses_and_flips_each_move():
    assert invert(parse("R U2 F'")) == parse("F U2 R'")


def test_alg_followed_by_its_inverse_is_identity():
    alg = parse("R U R' F' r M2 y' S E'")
    assert Cube().apply(alg + invert(alg)) == Cube()


@pytest.mark.parametrize(
    "text, simplified",
    [
        ("R R", "R2"),
        ("R R'", ""),
        ("R2 R", "R'"),
        ("R U U' R'", ""),            # cancellations can cascade
        ("R L R", "R2 L"),            # R and L commute (same axis), so R ... R merge
        ("U D U' D'", ""),
        ("R U R'", "R U R'"),          # nothing to do
    ],
)
def test_simplify(text, simplified):
    assert format_alg(simplify(parse(text))) == simplified


def test_simplify_preserves_the_state():
    rng = random.Random(1)
    for _ in range(50):
        alg = [rng.choice(["R", "R'", "L2", "U", "D'", "M", "x", "r"]) for _ in range(12)]
        assert Cube().apply(simplify(alg)) == Cube().apply(alg)


def _mirror_state(cube: Cube) -> Cube:
    """Reflect a state through the plane x = 0 and swap the R/L colours."""
    swap = {"R": "L", "L": "R"}
    out = [""] * 54
    for i in range(54):
        (x, y, z), (nx, ny, nz) = facelet_location(i)
        j = facelet_index((-x, y, z), (-nx, ny, nz))
        out[j] = swap.get(cube.facelets[i], cube.facelets[i])
    return Cube("".join(out))


def test_mirror_produces_the_mirror_image_state():
    alg = parse("R U R' U' F2 r' M S E x y z")
    assert Cube().apply(mirror(alg)) == _mirror_state(Cube().apply(alg))


def test_mirror_of_sexy_move():
    assert format_alg(mirror(parse("R U R' U'"))) == "L' U' L U"


# -- metrics ---------------------------------------------------------------------

def test_move_count_metrics():
    alg = parse("R U2 M' x")
    assert move_count(alg, "HTM") == 4   # R=1, U2=1, M'=2 (a slice is two face turns), x=0
    assert move_count(alg, "QTM") == 5   # quarter turns: R=1, U2=2, M'=2 (two faces)
    assert move_count(alg, "STM") == 3   # slice turn metric: R, U2, M' each count 1


# -- scrambles -------------------------------------------------------------------

def test_random_scramble_is_reproducible_and_well_formed():
    a = random_scramble(25, seed=42)
    b = random_scramble(25, seed=42)
    assert a == b and len(a) == 25
    for m1, m2 in zip(a, a[1:]):
        assert m1[0] != m2[0]  # never turn the same face twice in a row
    assert simplify(a) == a     # nothing cancels
