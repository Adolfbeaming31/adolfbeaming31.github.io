"""Tests for rubik.render: looking at a state.

Visual output is tested with *golden strings*: we write down exactly what the
picture must look like. Golden tests are cheap and catch any layout regression.
"""

from rubik.cube import Cube
from rubik.render import COLOR_SCHEME, net


def test_plain_net_of_solved_cube():
    expected = "\n".join(
        [
            "      U U U",
            "      U U U",
            "      U U U",
            "L L L F F F R R R B B B",
            "L L L F F F R R R B B B",
            "L L L F F F R R R B B B",
            "      D D D",
            "      D D D",
            "      D D D",
        ]
    )
    assert net(Cube(), color=False) == expected


def test_plain_net_after_R():
    lines = net(Cube().apply("R"), color=False).splitlines()
    assert lines[0] == "      U U F"          # Front colour came up
    assert lines[3] == "L L L F F D R R R U B B"  # Down came to the front, Up went to the back
    assert lines[8] == "      D D B"


def test_letters_can_be_shown_as_colour_initials():
    first_line = net(Cube(), color=False, letters="colors").splitlines()[0]
    assert first_line == "      W W W"  # Up is white in the standard Western scheme


def test_colour_net_uses_ansi_escape_codes():
    out = net(Cube())
    assert "\x1b[" in out and out.endswith("\x1b[0m")


def test_colour_scheme_covers_every_face():
    assert set(COLOR_SCHEME) == set("URFDLB")


def test_top_view_shows_the_last_layer_with_side_stickers():
    from rubik.render import top_view

    expected = "\n".join(
        [
            "  B B B",
            "L U U U R",
            "L U U U R",
            "L U U U R",
            "  F F F",
        ]
    )
    assert top_view(Cube(), color=False) == expected
    # After U the front row shows what was on the right.
    assert top_view(Cube().apply("U"), color=False).splitlines()[-1] == "  R R R"
