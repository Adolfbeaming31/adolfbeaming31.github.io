"""Command-line interface: ``rubik <command> ...``

Commands
--------
``scramble``  generate a scramble (random moves or a uniformly random state)
``show``      draw the cube after a scramble / algorithm
``solve``     solve with CFOP (explained), two-phase (near-optimal) or optimal IDA*
``hint``      "what next?" — the shortest solution and the next CFOP step
``alg``       study an algorithm: inverse, mirror, simplification, metrics, order

The cube can be given as a scramble (applied to a solved cube) or, for a real cube
in your hands, as 54 facelet letters with ``--facelets`` (order U R F D L B, each face
read row by row — see :mod:`rubik.geometry`).

The CLI is a thin layer: parse arguments, call the library, print. Keeping logic out
of the CLI is what makes the library testable.
"""

from __future__ import annotations

import argparse
import sys
import time

from .cube import Cube
from .cubie import CubieCube, InvalidCube
from .notation import format_alg, invert, mirror, move_count, parse, random_scramble, simplify
from .render import net


def _cube_from(args: argparse.Namespace) -> tuple[Cube, list[str] | None]:
    if getattr(args, "facelets", None):
        return Cube(args.facelets.strip()), None
    scramble = parse(args.scramble or "")
    return Cube().apply(scramble), scramble


def _add_cube_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("scramble", nargs="?", default="", help='scramble, e.g. "R U R\' U\'"')
    p.add_argument("--facelets", help="54 facelet letters (URFDLB order) instead of a scramble")
    p.add_argument("--no-color", action="store_true", help="print letters instead of ANSI colours")


def cmd_scramble(args: argparse.Namespace) -> int:
    if args.random_state:
        import random

        from .twophase import solve

        state = CubieCube.random(random.Random(args.seed))
        # A random-state scramble = the inverse of a solution of a random state.
        moves = invert(solve(state, timeout=args.timeout).moves)
    else:
        moves = random_scramble(args.length, seed=args.seed)
    print(format_alg(moves))
    print(net(Cube().apply(moves), color=not args.no_color))
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    cube, _ = _cube_from(args)
    print(net(cube, color=not args.no_color))
    return 0


def cmd_solve(args: argparse.Namespace) -> int:
    cube, scramble = _cube_from(args)
    start = time.perf_counter()
    if args.method == "cfop":
        from .cfop.solver import describe, solve_cfop

        solution = solve_cfop(cube, cross_face=args.cross, last_layer=args.ll)
        print(describe(solution, color=not args.no_color))
        moves = solution.moves
        if args.html:
            from .visual import cfop_html, write

            print(f"Đã ghi trang 3D: {write(args.html, cfop_html(solution, scramble))}")
    else:
        from .twophase import optimal_solve, solve

        if args.method == "optimal":
            found = optimal_solve(cube, max_depth=args.max_depth)
            if found is None:
                print(f"Không có lời giải trong {args.max_depth} nước (thử --method twophase).")
                return 1
            moves, label = found, "tối ưu"
        else:
            result = solve(cube, target_length=args.target, timeout=args.timeout)
            moves, label = result.moves, "hai pha"
            print(f"Pha 1 (vào G1): {format_alg(result.phase1)}")
            print(f"Pha 2 (trong G1): {format_alg(result.phase2)}")
        print(f"Lời giải {label}: {format_alg(moves)}  ({len(moves)} nước)")
        if args.html:
            from .visual import moves_html, write

            print(f"Đã ghi trang 3D: {write(args.html, moves_html(cube, moves, f'Lời giải {label}'))}")
    print(f"Thời gian: {time.perf_counter() - start:.2f}s")
    return 0


def cmd_hint(args: argparse.Namespace) -> int:
    from .tutor import best_first_moves, hint

    cube, _ = _cube_from(args)
    print(net(cube, color=not args.no_color))
    print(hint(cube, cross_face=args.cross).text())
    distance, moves = best_first_moves(cube, max_depth=7)
    if distance > 0:
        print(f"Còn đúng {distance} nước tới đích. Các nước đầu tiên tối ưu: {', '.join(moves)}")
    return 0


def _order(alg: list[str]) -> int:
    """How many repetitions of ``alg`` bring a solved cube back (its order in the group)."""
    cube = Cube().apply(alg)
    n = 1
    while cube != Cube():
        cube = cube.apply(alg)
        n += 1
    return n


def cmd_alg(args: argparse.Namespace) -> int:
    alg = parse(args.alg)
    print(f"Công thức     : {format_alg(alg)}")
    print(f"Rút gọn       : {format_alg(simplify(alg))}")
    print(f"Nghịch đảo    : {format_alg(invert(alg))}")
    print(f"Đối xứng gương: {format_alg(mirror(alg))}")
    print(f"Độ dài        : HTM {move_count(alg, 'HTM')}, QTM {move_count(alg, 'QTM')}, STM {move_count(alg, 'STM')}")
    print(f"Bậc (lặp lại bao nhiêu lần thì về ban đầu): {_order(alg)}")
    print(net(Cube().apply(alg), color=not args.no_color))
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    from .server import serve

    serve(args.host, args.port, warm=not args.no_warm)
    return 0


def cmd_build_site(args: argparse.Namespace) -> int:
    from .site import build_site

    files = build_site(args.out)
    print(f"Đã ghi {len(files)} tệp vào {args.out}.")
    print(f"Thử trên máy: python -m http.server -d {args.out}  (rồi mở http://localhost:8000)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="rubik", description="Gia sư Rubik: CFOP, tìm kiếm, trực quan hoá")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("scramble", help="tạo một lần xáo trộn")
    p.add_argument("--length", type=int, default=25)
    p.add_argument("--seed", type=int)
    p.add_argument("--random-state", action="store_true", help="trạng thái ngẫu nhiên đều (như WCA)")
    p.add_argument("--timeout", type=float, default=3.0)
    p.add_argument("--no-color", action="store_true")
    p.set_defaults(func=cmd_scramble)

    p = sub.add_parser("show", help="vẽ khối Rubik")
    _add_cube_args(p)
    p.set_defaults(func=cmd_show)

    p = sub.add_parser("solve", help="giải khối Rubik")
    _add_cube_args(p)
    p.add_argument("--method", choices=["cfop", "twophase", "optimal"], default="cfop")
    p.add_argument("--cross", choices=list("URFDLB"), default="U",
                   help="mặt có màu làm cross; mặc định U = trắng (khối được xoay để màu đó ở dưới)")
    p.add_argument("--ll", choices=["4LLL", "full-pll"], default="4LLL", help="cách giải lớp cuối (CFOP)")
    p.add_argument("--target", type=int, default=20, help="độ dài mục tiêu (hai pha)")
    p.add_argument("--timeout", type=float, default=3.0)
    p.add_argument("--max-depth", type=int, default=11, help="độ sâu tối đa (tối ưu)")
    p.add_argument("--html", help="ghi trang HTML 3D ra file này")
    p.set_defaults(func=cmd_solve)

    p = sub.add_parser("hint", help="gợi ý nước tiếp theo")
    _add_cube_args(p)
    p.add_argument("--cross", choices=list("URFDLB"), default="D",
                   help="mặt đang chứa cross của bạn (mặc định D: bạn đang cầm cross ở dưới)")
    p.set_defaults(func=cmd_hint)

    p = sub.add_parser("serve", help="chạy ứng dụng web")
    p.add_argument("--host", default="127.0.0.1", help="địa chỉ lắng nghe (mặc định chỉ máy này)")
    p.add_argument("--port", type=int, default=8447)
    p.add_argument("--no-warm", action="store_true", help="không nạp trước bảng tra")
    p.set_defaults(func=cmd_serve)

    p = sub.add_parser("build-site", help="xuất trang web tĩnh (GitHub Pages), bộ giải chạy trên trình duyệt")
    p.add_argument("out", nargs="?", default="_site", help="thư mục đích (mặc định _site)")
    p.set_defaults(func=cmd_build_site)

    p = sub.add_parser("alg", help="phân tích một công thức")
    p.add_argument("alg")
    p.add_argument("--no-color", action="store_true")
    p.set_defaults(func=cmd_alg)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (InvalidCube, ValueError) as error:
        print(f"Lỗi: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
