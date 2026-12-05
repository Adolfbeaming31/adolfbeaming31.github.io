"""Interactive 3D visualization: export a solve as a self-contained HTML page.

The page (``rubik/web/viewer.html``) shows an animated 3D cube built from CSS 3D
transforms — no libraries, no server, it works offline — next to the lesson: every
step with its title, moves and explanation. Play, pause, step forwards/backwards,
or click a step to jump there.

One source of truth: the JavaScript model (``rubik/web/cube_model.js``) receives the
sticker geometry and the move definitions *from Python* as JSON, and the test suite
runs it under Node to check that it agrees with :class:`rubik.cube.Cube`.
"""

from __future__ import annotations

import json
from importlib import resources
from pathlib import Path
from typing import Iterable

from .cube import BASIC_MOVES, Cube
from .geometry import facelet_location
from .notation import format_alg

#: Sticker paint for the browser (Western scheme, like the terminal renderer).
HTML_COLORS = {"U": "#ffffff", "R": "#d32f2f", "F": "#2e9d48", "D": "#ffd500", "L": "#ff7a00", "B": "#1f5fd6"}


def _asset(name: str) -> str:
    return resources.files("rubik.web").joinpath(name).read_text(encoding="utf-8")


def model_data() -> dict:
    """Geometry and move definitions shared with the JavaScript model."""
    return {
        "geometry": [list(map(list, facelet_location(i))) for i in range(54)],
        "moves": {name: {"axis": list(axis), "layers": sorted(layers)} for name, (axis, layers) in BASIC_MOVES.items()},
    }


def viewer_html(start: Cube, steps: Iterable[dict], title: str, subtitle: str = "") -> str:
    """Render the viewer page.

    :param start: the state shown before the first move
    :param steps: dicts with keys ``stage``, ``title``, ``moves`` (list), ``explanation``
    """
    data = {
        **model_data(),
        "title": title,
        "subtitle": subtitle,
        "start": start.facelets,
        "colors": HTML_COLORS,
        "steps": [dict(step, moves=list(step["moves"])) for step in steps],
    }
    # "</" inside a <script> would end the script early: escape it in the JSON.
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html = _asset("viewer.html")
    html = html.replace("__TITLE__", title.replace("<", "&lt;"))
    html = html.replace("/*__MODEL_JS__*/", _asset("cube_model.js"))
    html = html.replace("/*__RENDERER_JS__*/", _asset("renderer3d.js"))
    return html.replace("/*__DATA_JSON__*/", payload)


def cfop_html(solution, scramble: list[str] | None = None) -> str:
    """Page for a :class:`rubik.cfop.solver.CfopSolution`."""
    steps = [
        {"stage": s.stage, "title": s.title, "moves": s.moves, "explanation": s.explanation}
        for s in solution.steps
    ]
    sub = f"Xáo trộn: {format_alg(scramble)} · " if scramble else ""
    sub += f"Lời giải CFOP: {solution.move_count()} nước (HTM)"
    return viewer_html(solution.start, steps, "Gia sư Rubik — CFOP từng bước", sub)


def moves_html(start: Cube, moves: list[str], title: str, explanation: str = "") -> str:
    """Page for a single move sequence (e.g. an optimal or two-phase solution)."""
    step = {"stage": "Solution", "title": title, "moves": moves, "explanation": explanation}
    return viewer_html(start, [step], title, f"{len(moves)} nước: {format_alg(moves)}")


def write(path: str | Path, html: str) -> Path:
    path = Path(path)
    path.write_text(html, encoding="utf-8")
    return path
