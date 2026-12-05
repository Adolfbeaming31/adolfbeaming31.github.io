"""Terminal rendering: draw a cube state as an unfolded net.

The net is the 2D picture every cubing website uses::

          U
        L F R B
          D

Faces are stored in reading order (see :mod:`rubik.geometry`), so drawing is just
slicing the facelet string into rows. For an interactive 3D view see
:mod:`rubik.visual`.
"""

from __future__ import annotations

from .cube import Cube

#: Standard "Western" colour scheme: white top, green front.
#: Each face maps to (colour initial, ANSI 256-colour background code).
COLOR_SCHEME: dict[str, tuple[str, int]] = {
    "U": ("W", 231),  # white
    "R": ("R", 160),  # red
    "F": ("G", 34),   # green
    "D": ("Y", 226),  # yellow
    "L": ("O", 208),  # orange
    "B": ("B", 27),   # blue
}

_RESET = "\x1b[0m"


def _sticker(face_letter: str, color: bool, letters: str) -> str:
    initial, ansi = COLOR_SCHEME[face_letter]
    text = initial if letters == "colors" else face_letter
    if not color:
        return text
    # Two spaces on a coloured background look like a square in most terminals.
    return f"\x1b[48;5;{ansi}m  {_RESET}"


def _rows(cube: Cube, face: str) -> list[list[str]]:
    stickers = cube.face(face)
    return [list(stickers[r * 3 : r * 3 + 3]) for r in range(3)]


def net(cube: Cube, color: bool = True, letters: str = "faces") -> str:
    """Return the unfolded net of ``cube``.

    :param color:   use ANSI background colours (for terminals) instead of letters.
    :param letters: ``"faces"`` prints face letters (U R F ...), ``"colors"`` prints
                    colour initials (W R G ...). Ignored when ``color`` is true.
    """
    sep = "" if color else " "
    pad = ("  " * 3) if color else " " * 6

    def row(face: str, r: int) -> str:
        return sep.join(_sticker(s, color, letters) for s in _rows(cube, face)[r])

    lines = [pad + row("U", r) for r in range(3)]
    lines += [sep.join(row(f, r) for f in "LFRB") for r in range(3)]
    lines += [pad + row("D", r) for r in range(3)]
    return "\n".join(lines)


def top_view(cube: Cube, color: bool = True, letters: str = "faces") -> str:
    """The last layer seen from above, with the top row of each side face around it.

    This is the picture cubers use to recognise OLL/PLL cases::

           B B B
         L U U U R
         L U U U R
         L U U U R
           F F F
    """
    sep = "" if color else " "
    blank = "  " if color else " "
    s = lambda f, i: _sticker(cube.face(f)[i], color, letters)
    u = cube.face("U")
    lines = [blank + sep + sep.join(s("B", i) for i in (2, 1, 0))]
    for r, (left, right) in enumerate(zip((0, 1, 2), (2, 1, 0))):
        row = [s("L", left)] + [_sticker(u[3 * r + c], color, letters) for c in range(3)] + [s("R", right)]
        lines.append(sep.join(row))
    lines.append(blank + sep + sep.join(s("F", i) for i in (0, 1, 2)))
    return "\n".join(lines)
