"""Ví dụ 2 — So sánh BFS, IDDFS và IDA* trên cùng một bài toán.

Chạy:  .venv/bin/python examples/compare_search.py

Thước đo công bằng là *số nút được mở rộng*, không phải thời gian (thời gian phụ thuộc
máy). Heuristic tốt (pattern database) giảm số nút hàng nghìn lần.
"""

import time

from rubik.cube import FACE_TURNS, MOVES, SOLVED, Cube
from rubik.cubie import CubieCube
from rubik.search import bfs, ida_star, iddfs, misplaced_pieces_heuristic
from rubik.twophase import optimal_solve


def apply(state: str, move: str) -> str:
    return "".join([state[i] for i in MOVES[move]])


def is_solved(state: str) -> bool:
    return state == SOLVED


if __name__ == "__main__":
    scramble = "R U F' L D2"
    start = Cube().apply(scramble).facelets
    h = lambda s: misplaced_pieces_heuristic(CubieCube.from_cube(Cube(s)))
    print(f"Xáo trộn: {scramble}\n")
    for name, run in [
        ("BFS", lambda: bfs(start, is_solved, FACE_TURNS, apply)),
        ("IDDFS", lambda: iddfs(start, is_solved, FACE_TURNS, apply)),
        ("IDA* (đếm mảnh sai chỗ)", lambda: ida_star(start, is_solved, FACE_TURNS, apply, h)),
    ]:
        t = time.perf_counter()
        result = run()
        print(f"{name:<26} lời giải {' '.join(result.path):<18} nút: {result.nodes:>8}  ({time.perf_counter() - t:.2f}s)")
    t = time.perf_counter()
    moves = optimal_solve(Cube().apply(scramble))
    print(f"{'IDA* + pattern database':<26} lời giải {' '.join(moves):<18} (bảng tra dựng sẵn, {time.perf_counter() - t:.2f}s)")
