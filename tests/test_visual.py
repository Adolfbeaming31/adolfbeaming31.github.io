"""Tests for the 3D viewer.

The JavaScript model is checked *against the Python model* by running it in Node:
two independent implementations that must agree sticker for sticker.
"""

import json
import shutil
import subprocess
from importlib import resources

import pytest

from rubik.cfop.solver import solve_cfop
from rubik.cube import Cube
from rubik.notation import parse, random_scramble
from rubik.visual import cfop_html, model_data, moves_html

NODE = shutil.which("node")


def run_js_model(start: Cube, moves: list[str]) -> str:
    model_js = resources.files("rubik.web").joinpath("cube_model.js")
    data = {**model_data(), "start": start.facelets, "moves_to_apply": moves}
    script = f"""
        const {{ CubeModel }} = require({json.dumps(str(model_js))});
        const d = {json.dumps(data)};
        const m = new CubeModel(d.geometry, d.moves, d.start);
        for (const t of d.moves_to_apply) m.apply(t);
        process.stdout.write(m.facelets());
    """
    return subprocess.run([NODE, "-e", script], capture_output=True, text=True, check=True).stdout


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
@pytest.mark.parametrize(
    "alg",
    [
        "R U R' U'",
        "M2 E S' x y' z2 r u' f2 l b d",
        " ".join(random_scramble(30, seed=9)),
    ],
)
def test_javascript_model_agrees_with_python(alg):
    moves = parse(alg)
    start = Cube().apply(random_scramble(10, seed=1))
    assert run_js_model(start, moves) == start.apply(moves).facelets


def test_model_data_is_complete():
    data = model_data()
    assert len(data["geometry"]) == 54
    assert set(data["moves"]) == set("URFDLBMESxyzurfdlb")


def test_moves_page_embeds_the_data():
    html = moves_html(Cube().apply("R U"), ["U'", "R'"], "Demo")
    assert html.startswith("<!DOCTYPE html>")
    assert "/*__DATA_JSON__*/" not in html and "/*__MODEL_JS__*/" not in html
    assert '"moves": ["U\'", "R\'"]' in html
    assert "class CubeModel" in html


def test_script_injection_is_escaped():
    html = moves_html(Cube(), [], "x</script><b>")
    assert "x</script><b>" not in html


@pytest.mark.slow
def test_cfop_page_lists_every_step():
    scramble = random_scramble(20, seed=3)
    solution = solve_cfop(Cube().apply(scramble))
    html = cfop_html(solution, scramble)
    for step in solution.steps:
        assert json.dumps(step.title, ensure_ascii=False) in html


def run_node(script: str) -> str:
    return subprocess.run([NODE, "-e", script], capture_output=True, text=True, check=True).stdout


@pytest.mark.skipif(NODE is None, reason="Node.js is not installed")
def test_renderer_maths():
    """Quarter-turn rotation matches the integer model; the CSS matrix flips y."""
    renderer = resources.files("rubik.web").joinpath("renderer3d.js")
    model = resources.files("rubik.web").joinpath("cube_model.js")
    out = run_node(f"""
        const r = require({json.dumps(str(renderer))});
        const m = require({json.dumps(str(model))});
        const axis = [1, 0, 0], v = [0, 0, 1];
        const R = r.rotationMatrix(axis, -Math.PI / 2);   // clockwise quarter seen from +x
        const fv = R.map(row => Math.round(row[0]*v[0] + row[1]*v[1] + row[2]*v[2]));
        const iv = m.rotateQuarter(v, axis);
        const I = [[1,0,0],[0,1,0],[0,0,1]];
        process.stdout.write(JSON.stringify({{fv, iv, css: r.cssMatrix(I, [0, 60, 0])}}));
    """)
    data = json.loads(out)
    assert data["fv"] == data["iv"] == [0, 1, 0]  # front goes up, as R should do
    assert data["css"].endswith("0,-60,0,1)")       # "up" in our frame is negative y in CSS


def test_viewer_embeds_the_shared_renderer():
    html = moves_html(Cube(), ["R"], "Demo")
    assert "class CubeRenderer" in html and "/*__RENDERER_JS__*/" not in html
