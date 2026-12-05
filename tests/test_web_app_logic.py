"""Unit tests for the web app's DOM-free JavaScript (app_logic.js), run under Node.

Each test sends a tiny script to Node and checks the JSON it prints. The logic is
compared with the Python implementation wherever there is one.
"""

import json
import shutil
import subprocess
from importlib import resources

import pytest

from rubik.cube import Cube
from rubik.render import top_view

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
LOGIC = str(resources.files("rubik.web.app").joinpath("app_logic.js"))


def js(body: str):
    script = f"const L = require({json.dumps(LOGIC)});\nprocess.stdout.write(JSON.stringify((() => {{ {body} }})()));"
    out = subprocess.run([NODE, "-e", script], capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def test_invert_token():
    assert js("return ['R', \"R'\", 'R2', 'x'].map(L.invertToken);") == ["R'", "R", "R2", "x'"]


def test_history_undo_redo():
    out = js("""
        const h = new L.MoveHistory();
        h.push('R'); h.push('U');
        const u1 = h.undo(), u2 = h.undo(), u3 = h.undo();
        const r1 = h.redo();
        h.push('F');                       // a new move clears the redo stack
        return {u1, u2, u3, r1, redo: h.redo(), moves: h.moves};
    """)
    assert out == {"u1": "U'", "u2": "R'", "u3": None, "r1": "R", "redo": None, "moves": ["R", "F"]}


def test_net_layout_matches_the_terminal_net():
    cells = js("return L.netLayout();")
    assert len({(c["x"], c["y"]) for c in cells}) == 54
    # The terminal renderer prints the same picture: compare sticker by sticker.
    cube = Cube().apply("R U F' L2 D B")
    from rubik.render import net
    rows = net(cube, color=False).splitlines()
    for c in cells:
        line = rows[c["y"]]
        assert line[2 * c["x"]] == cube.facelets[c["index"]]


def test_colour_counts_and_face_of_colour():
    f = Cube().apply("x").facelets
    out = js(f"return [L.colorCounts({json.dumps(f)}), L.faceOfColor({json.dumps(f)}, 'U')];")
    assert out[0] == dict.fromkeys("URFDLB", 9)
    assert out[1] == "B"  # after x, the original Up centre looks backwards


def test_top_view_svg_agrees_with_the_terminal_top_view():
    cube = Cube().apply("R U R' U R U2 R'")  # a Sune case
    colors = {c: f"#{i}{i}{i}" for i, c in enumerate("URFDLB")}
    svg = js(f"return L.topViewSVG({json.dumps(cube.facelets)}, {json.dumps(colors)});")
    assert svg.startswith("<svg") and svg.count("<rect") == 9 + 12
    # Same stickers in the same order as rubik.render.top_view (row by row).
    import re
    fills = re.findall(r'fill="#(\d)\d\d"', svg)
    letters = ["URFDLB"[int(i)] for i in fills]
    t = top_view(cube, color=False).split()
    # Tokens of the 5-line picture: back row (3), then 3 lines "L U U U R", then front row.
    back, front = t[0:3], t[18:21]
    left, right = [t[3], t[8], t[13]], [t[7], t[12], t[17]]
    u = t[4:7] + t[9:12] + t[14:17]
    sides = [x for k in range(3) for x in (back[k], front[k], left[k], right[k])]
    assert letters == u + sides
