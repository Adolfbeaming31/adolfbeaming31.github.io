"""Ví dụ 1 — Không gian trạng thái bùng nổ nhanh thế nào?

Chạy:  .venv/bin/python examples/state_space.py

In ra số trạng thái *khác nhau* ở khoảng cách 0, 1, 2, ... nước từ khối đã giải,
so sánh với 18^d (nếu không loại các chuỗi nước thừa) và với số chuỗi sau khi
cắt tỉa (cấm xoay cùng một mặt hai lần liên tiếp, cố định thứ tự hai mặt đối diện).
"""

from rubik.cube import FACE_TURNS, MOVES, SOLVED
from rubik.search import count_states_by_depth, is_redundant


def apply(state: str, move: str) -> str:
    return "".join([state[i] for i in MOVES[move]])


def pruned_sequences(depth: int) -> int:
    """Đếm chuỗi nước đi không thừa có độ dài ``depth`` (quy hoạch động theo nước cuối)."""
    counts = {None: 1}
    for _ in range(depth):
        nxt: dict = {}
        for last, n in counts.items():
            for m in FACE_TURNS:
                if not is_redundant(last, m):
                    nxt[m] = nxt.get(m, 0) + n
        counts = nxt
    return sum(counts.values())


if __name__ == "__main__":
    depth = 4
    print(f"{'d':>2} {'18^d':>10} {'chuỗi đã cắt tỉa':>18} {'trạng thái khác nhau':>22}")
    for d, distinct in enumerate(count_states_by_depth(SOLVED, FACE_TURNS, apply, depth)):
        print(f"{d:>2} {18 ** d:>10} {pruned_sequences(d):>18} {distinct:>22}")
    print("\nNhận xét: cắt tỉa gần như loại hết trùng lặp ở độ sâu nhỏ; hệ số nhánh ≈ 13.35.")
