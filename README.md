# rubik-tutor — học Rubik bằng code

Một bộ công cụ **mang tính giáo dục** cho khối Rubik 3×3, viết bằng Python thuần
(không phụ thuộc thư viện ngoài) để mọi thuật toán đều nằm ngay trong repo và đọc được.

Dự án phục vụ hai nhóm người học:

| Người học | Họ nhận được gì |
|-----------|-----------------|
| **Người chơi Rubik** | Gia sư CFOP: giải từng bước Cross → F2L → OLL → PLL kèm giải thích; gợi ý nước đi ngắn nhất; xem lời giải dạng 3D. |
| **Người học lập trình / thuật toán** | Mô hình hoá không gian trạng thái, BFS / IDDFS / IDA*, pattern database, thuật toán hai pha Kociemba, TDD, code sạch. |

## Lộ trình (mỗi bước là một commit có tính giáo dục)

1. Khung dự án + quy trình TDD
2. Mô hình hình học & mô hình facelet (54 nhãn dán)
3. Ký hiệu Singmaster, thuật toán (algorithm) là dữ liệu
4. Hiển thị trạng thái (terminal)
5. Mô hình cubie & các bất biến của nhóm Rubik
6. Máy tìm kiếm tổng quát: BFS, IDDFS, IDA*
7. Kociemba hai pha: toạ độ, bảng nước đi, bảng cắt tỉa
8. CFOP: Cross, F2L, OLL, PLL + gia sư giải thích
9. Trực quan hoá 3D (HTML) và giao diện dòng lệnh

## Quy trình làm việc: TDD

Mỗi tính năng được phát triển theo vòng **Red → Green → Refactor**:

1. **Red** — viết một test mô tả hành vi mong muốn; chạy và thấy nó *fail*.
2. **Green** — viết lượng code tối thiểu để test *pass*.
3. **Refactor** — làm sạch code khi test vẫn xanh.

```bash
uv venv .venv && uv pip install -e '.[dev]' --python .venv/bin/python
.venv/bin/python -m pytest              # toàn bộ test
.venv/bin/python -m pytest -m "not slow"  # bỏ qua test dựng bảng lớn
```
