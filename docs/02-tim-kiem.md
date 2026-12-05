# Bài 2 — Máy tìm kiếm: từ BFS đến thuật toán hai pha Kociemba

> Mã nguồn: `src/rubik/search.py`, `tables.py`, `twophase.py` · Ví dụ: `examples/`

## Khối Rubik là một đồ thị ngầm

* **đỉnh** = trạng thái, **cạnh** = nước đi, **đích** = vị từ `is_goal(state)`;
* đồ thị có 4,3·10¹⁹ đỉnh nên **không bao giờ được lưu** — láng giềng được sinh khi cần.

Các máy tìm kiếm trong `search.py` không biết gì về khối Rubik: chúng nhận
`start, is_goal, moves, apply`. Nhờ vậy cùng một đoạn code giải cả khối, chỉ phần
cross, hay chỉ một cặp F2L.

## Ba thuật toán kinh điển

| Thuật toán | Ý tưởng | Bộ nhớ | Tối ưu? |
|---|---|---|---|
| BFS | duyệt theo từng lớp độ sâu | mọi trạng thái đã thăm | có |
| IDDFS | DFS giới hạn độ sâu 0, 1, 2, … | chỉ đường đi hiện tại | có |
| IDA* | IDDFS + cắt nhánh khi `g + h > giới hạn` | chỉ đường đi hiện tại | có, nếu `h` chấp nhận được |

`h` **chấp nhận được** (admissible) nếu không bao giờ ước lượng quá khoảng cách thật.

Chạy `examples/compare_search.py`: với cùng một xáo trộn 5 nước, BFS/IDDFS mở rộng
~30 000 nút, IDA* với heuristic đơn giản chỉ ~200 nút.

## Cắt tỉa nước đi thừa

`R R2` có thể gộp; `L R = R L`. Cấm xoay một mặt hai lần liên tiếp và cố định thứ tự hai
mặt đối diện → hệ số nhánh giảm từ 18 xuống ≈ 13,35. Kiểm chứng bất ngờ: số chuỗi 2 nước
còn lại là **243 — đúng bằng số trạng thái ở khoảng cách 2** (`examples/state_space.py`).

## Pattern database (bảng cắt tỉa)

Chọn một *trừu tượng* nhỏ của trạng thái (ví dụ cặp toạ độ `(slice, twist)`: 495 × 2187
trạng thái), chạy BFS **ngược từ đích** trên không gian nhỏ đó và lưu khoảng cách chính
xác. Khoảng cách trong không gian trừu tượng ≤ khoảng cách thật ⇒ heuristic chấp nhận
được và rất mạnh. Lấy `max` của nhiều bảng vẫn chấp nhận được.

Đánh đổi kinh điển **thời gian ↔ bộ nhớ**: dựng bảng mất ~30 giây (Python thuần), sau
đó được lưu đệm trong `~/.cache/rubik-tutor` và tải trong vài mili-giây.

## Thuật toán hai pha (Kociemba, 1992)

Đi qua nhóm con `G1 = <U, D, R2, L2, F2, B2>` (không xoay góc, không lật cạnh, 4 cạnh lớp
giữa nằm ở lớp giữa):

1. **Pha 1** — đưa khối vào G1 bằng 18 nước (≤ 12 nước).
2. **Pha 2** — giải xong chỉ bằng 10 nước của G1 (≤ 18 nước).

Mỗi pha là một IDA* với pattern database riêng. Sau lời giải đầu tiên, thuật toán **tiếp
tục thử pha 1 dài hơn**, vì pha 1 dài hơn một chút có thể cho pha 2 ngắn hơn nhiều —
một *anytime algorithm*: càng chạy lâu, lời giải càng ngắn (Python: ~21 nước sau ~1 giây).

## Tối ưu thật sự

`twophase.optimal_solve` là một IDA* duy nhất trên toàn khối với heuristic
`max(phase1_twist, phase1_flip, corners)`. Nó chứng minh được lời giải ngắn nhất, nhưng
trong Python chỉ thực tế tới ~11–12 nước. Bộ gợi ý (`tutor.py`) kết hợp: tối ưu khi gần
đích, hai pha khi xa. Số của Chúa (God's number) là **20**: mọi trạng thái giải được trong
≤ 20 nước (Rokicki, Kociemba, Davidson, Dethridge, 2010).

**Bài tập:** thêm bảng `(corners, twist)` (40320 × 2187 ≈ 88 triệu ô) vào heuristic tối ưu
và đo số nút giảm bao nhiêu. Bộ nhớ có đủ không?
