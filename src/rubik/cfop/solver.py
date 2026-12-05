"""The whole CFOP method, step by step, with explanations for the learner.

This module is the *orchestrator*: it knows the order of the stages and how to
explain them, but delegates the actual work:

=========  ==========================================  =========================
stage      goal                                        solved by
=========  ==========================================  =========================
Cross      4 bottom edges home                         pattern DB, greedy descent
F2L ×4     corner + edge pairs in their slots          IDA* with pattern DBs
OLL        top face one colour                         algorithm set + AUF search
PLL        everything solved (up to a U turn)          algorithm set + AUF search
AUF        final U turn                                4 tries
=========  ==========================================  =========================

The solver walks a facelet :class:`~rubik.cube.Cube` through the stages. Before each
stage it re-reads the pieces into a :class:`~rubik.cubie.CubieCube` *relative to the
centres*, so algorithms containing rotations or slice moves are handled naturally.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..cube import Cube
from ..cubie import CubieCube
from ..notation import format_alg, move_count, parse, simplify
from ..render import COLOR_SCHEME, top_view
from .algorithms import OLL_CORNERS, OLL_EDGES, PLL, PLL_CORNERS, PLL_EDGES, Case
from .cross import all_optimal_crosses, solve_cross
from .f2l import solve_f2l
from .last_layer import final_auf, recognise
from .pieces import piece_name
from .stages import (
    SLOT_NAMES_VI,
    SLOTS,
    last_layer_corners_permuted,
    last_layer_edges_oriented,
    oll_solved,
    solved_up_to_auf,
)

COLOR_NAMES_VI = {"W": "trắng", "Y": "vàng", "G": "xanh lá", "B": "xanh dương", "R": "đỏ", "O": "cam"}

#: Whole-cube rotation that brings a face to the bottom (D).
ROTATION_TO_BOTTOM = {"D": "", "U": "x2", "F": "x'", "B": "x", "R": "z", "L": "z'"}


@dataclass
class Step:
    """One step of a CFOP solve, ready to be shown to a learner."""

    stage: str                 # "Rotation", "Cross", "F2L", "OLL", "PLL" or "AUF"
    title: str                 # short Vietnamese title
    moves: list[str]
    explanation: str           # what we do and why (Vietnamese)
    case: Case | None = None   # the last-layer case, if any
    cube_after: Cube | None = field(default=None, repr=False)
    case_view: Cube | None = field(default=None, repr=False)  # the case after AUF, before the alg


@dataclass
class CfopSolution:
    start: Cube
    steps: list[Step]

    @property
    def moves(self) -> list[str]:
        """All moves, with cancellations between steps merged away."""
        return simplify([m for step in self.steps for m in step.moves])

    def move_count(self, metric: str = "HTM") -> int:
        return move_count(self.moves, metric)

    def by_stage(self) -> dict[str, int]:
        """Move count per stage: the classic way to analyse a solve."""
        totals: dict[str, int] = {}
        for step in self.steps:
            totals[step.stage] = totals.get(step.stage, 0) + move_count(step.moves)
        return totals


def colour_of_face(cube: Cube, face: str) -> str:
    """Vietnamese colour name of the centre on ``face`` (in the cube's current frame)."""
    initial = COLOR_SCHEME[cube.face(face)[4]][0]
    return COLOR_NAMES_VI[initial]


def piece_colours(cube: Cube, piece) -> str:
    """E.g. "trắng-xanh lá-đỏ" for the DFR corner of a standard cube held upside-down."""
    return "-".join(colour_of_face(cube, f) for f in piece_name(piece))


def solve_cfop(cube: Cube, cross_face: str = "D", last_layer: str = "4LLL") -> CfopSolution:
    """Solve ``cube`` with CFOP and explain every step.

    :param cross_face: the face whose colour is used for the cross; the cube is
                       first rotated so that face is at the bottom.
    :param last_layer: ``"4LLL"`` (2-look OLL + 2-look PLL, 16 algorithms) or
                       ``"full-pll"`` (2-look OLL + 1-look PLL with all 21 PLLs).
    """
    CubieCube.from_cube(cube).verify()
    steps: list[Step] = []
    current = cube

    def add(stage: str, title: str, moves: list[str], explanation: str,
            case: Case | None = None, case_view: Cube | None = None) -> None:
        nonlocal current
        current = current.apply(moves)
        steps.append(Step(stage, title, list(moves), explanation, case, current, case_view))

    # -- 0. hold the cube ---------------------------------------------------------
    rotation = ROTATION_TO_BOTTOM[cross_face]
    if rotation:
        colour = colour_of_face(cube, cross_face)
        add("Rotation", "Cầm khối", parse(rotation),
            f"Xoay cả khối ({rotation}) để tâm màu {colour} nằm ở mặt dưới (D). "
            "Từ giờ mọi nước đi được tính theo hướng cầm mới.")

    # -- 1. cross -------------------------------------------------------------------
    cubie = CubieCube.from_cube(current)
    moves = solve_cross(cubie)
    colour = colour_of_face(current, "D")
    alternatives = len(all_optimal_crosses(cubie, limit=10))
    add("Cross", f"Cross {colour}", moves,
        f"Đưa 4 cạnh có màu {colour} về mặt dưới, mỗi cạnh khớp với tâm bên cạnh. "
        f"Đây là lời giải tối ưu: {len(moves)} nước"
        + (f" (có ít nhất {alternatives} cách tối ưu khác nhau)." if alternatives > 1 else ".")
        + " Mẹo: hãy lên kế hoạch cả cross trong 15 giây quan sát.")

    # -- 2. F2L -----------------------------------------------------------------------
    for k, pair in enumerate(solve_f2l(CubieCube.from_cube(current)), start=1):
        corner, edge = SLOTS[pair.slot]
        add("F2L", f"F2L #{k} — khe {SLOT_NAMES_VI[pair.slot]} ({pair.slot})", pair.moves,
            f"Ghép góc {piece_colours(current, corner)} với cạnh {piece_colours(current, edge)} "
            f"thành một cặp rồi đưa vào khe {SLOT_NAMES_VI[pair.slot]}, không phá cross và các cặp đã xong. "
            f"Cặp này được chọn vì nó ngắn nhất trong các cặp còn lại ({len(pair.moves)} nước).")

    # -- 3/4. last layer -----------------------------------------------------------------
    looks = [
        ("OLL", "OLL 1/2 — định hướng cạnh", OLL_EDGES, last_layer_edges_oriented),
        ("OLL", "OLL 2/2 — định hướng góc", OLL_CORNERS, oll_solved),
    ]
    if last_layer == "full-pll":
        looks.append(("PLL", "PLL — hoán vị lớp trên", PLL, solved_up_to_auf))
    elif last_layer == "4LLL":
        looks += [
            ("PLL", "PLL 1/2 — hoán vị góc", PLL_CORNERS, last_layer_corners_permuted),
            ("PLL", "PLL 2/2 — hoán vị cạnh", PLL_EDGES, solved_up_to_auf),
        ]
    else:
        raise ValueError(f"unknown last-layer method {last_layer!r}")

    top = colour_of_face(current, "U")
    for stage, title, cases, goal in looks:
        match = recognise(CubieCube.from_cube(current), cases, goal)
        if match is None:
            steps.append(Step(stage, title, [], "Bước này đã xong sẵn — bỏ qua (skip)!", None, current))
            continue
        do = f"Xoay {match.auf} để đặt trường hợp đúng vị trí, rồi thực hiện" if match.auf else "Thực hiện"
        add(stage, f"{title}: {match.case.name}", match.moves,
            f"Trường hợp '{match.case.name}' (mặt trên màu {top}). Nhận diện: {match.case.hint} "
            f"{do} công thức {match.case.alg}.", match.case, current.apply(match.auf))

    # -- 5. AUF ---------------------------------------------------------------------------
    auf = final_auf(CubieCube.from_cube(current))
    if auf:
        add("AUF", "AUF — chỉnh lớp trên", parse(auf), f"Xoay {auf} để hoàn tất khối Rubik.")
    return CfopSolution(cube, steps)


def describe(solution: CfopSolution, color: bool = False) -> str:
    """A plain-text lesson for the whole solve (with case pictures for the last layer)."""
    lines = []
    for i, step in enumerate(solution.steps, start=1):
        lines.append(f"{i:2d}. [{step.stage}] {step.title}")
        if step.moves:
            lines.append(f"    Nước đi: {format_alg(step.moves)}")
        lines.append(f"    {step.explanation}")
        if step.case_view is not None:
            picture = top_view(step.case_view, color=color, letters="colors")
            lines.extend("        " + row for row in picture.splitlines())
    stats = ", ".join(f"{stage} {n}" for stage, n in solution.by_stage().items())
    lines.append(f"Tổng: {solution.move_count()} nước (HTM) — {stats}")
    return "\n".join(lines)
