"""Tests for rubik.geometry: turning the physical cube into coordinates.

We place the cube in a right-handed coordinate system:
x points to the Right face, y points Up, z points to the Front.
Every sticker ("facelet") is described by the position of the small cube it is
glued on (each coordinate in {-1, 0, 1}) and the outward normal of the sticker.
"""

import pytest

from rubik.geometry import (
    FACES,
    FACE_NORMALS,
    facelet_index,
    facelet_location,
    rotate_quarter,
)


def test_there_are_six_faces_in_standard_order():
    # The order U R F D L B is the convention used by Kociemba's facelet strings.
    assert FACES == "URFDLB"


def test_every_facelet_has_a_unique_location():
    locations = {facelet_location(i) for i in range(54)}
    assert len(locations) == 54


def test_location_and_index_are_inverse_functions():
    for i in range(54):
        assert facelet_index(*facelet_location(i)) == i


def test_centres_sit_at_the_middle_of_their_face():
    for f, face in enumerate(FACES):
        position, normal = facelet_location(9 * f + 4)
        assert normal == FACE_NORMALS[face]
        assert position == normal  # a centre cubie is at distance 1 along its normal


@pytest.mark.parametrize(
    "stickers",
    [
        # The URF corner carries U9, R1 and F3 (1-based numbering inside a face).
        ("U", 9, "R", 1, "F", 3),
        # The DFR corner carries D3, F9 and R7.
        ("D", 3, "F", 9, "R", 7),
    ],
)
def test_known_corner_stickers_share_a_cubie(stickers):
    faces, numbers = stickers[0::2], stickers[1::2]
    positions = {
        facelet_location(9 * FACES.index(f) + n - 1)[0] for f, n in zip(faces, numbers)
    }
    assert len(positions) == 1


def test_quarter_rotation_follows_the_clockwise_convention():
    # Turning R clockwise (seen from the right) carries the Front sticker to the Up face.
    up, front, right = (0, 1, 0), (0, 0, 1), (1, 0, 0)
    assert rotate_quarter(front, right) == up


def test_four_quarter_rotations_are_the_identity():
    v = (1, -1, 0)
    for axis in FACE_NORMALS.values():
        w = v
        for _ in range(4):
            w = rotate_quarter(w, axis)
        assert w == v
