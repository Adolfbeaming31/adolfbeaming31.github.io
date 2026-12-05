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
