# Bài 4 — TDD, code sạch và đọc lịch sử git như một giáo trình

## Lịch sử git là một khoá học

Mỗi commit là một bài học hoàn chỉnh (test + code + giải thích trong commit message):

```bash
git log --reverse --format='%h %s'      # mục lục khoá học
git show <hash>                          # đọc một bài: thông điệp + thay đổi
git checkout <hash> && pytest            # quay về thời điểm đó, chạy test
```

## Vòng TDD: Red → Green → Refactor

1. **Red** — viết test mô tả hành vi mong muốn, chạy thấy *fail*.
2. **Green** — viết code tối thiểu để *pass*.
3. **Refactor** — làm sạch code khi test vẫn xanh.

Ví dụ thật trong repo (commit `feat(tutor): ...`): test "`R U R' U' F` phải được giải tối
ưu" chuyển đỏ vì thuật toán hai pha dừng ở lời giải ≤ 20 nước đầu tiên (12 nước) và che
mất sự thật là khối chỉ cách đích 5 nước. Test đỏ đã chỉ ra một chi tiết thuật toán.

## Các kỹ thuật test dùng trong dự án

| Kỹ thuật | Ví dụ |
|---|---|
| **Tính chất đại số** thay cho giá trị cụ thể | bậc của `R U` là 105; `alg + invert(alg)` = đồng nhất |
| **Hai cài đặt độc lập phải khớp** | mô hình JS chạy trên Node khớp mô hình Python; nước `R` khớp bảng của Kociemba |
| **Vòng khứ hồi (round trip)** | facelet → cubie → facelet; toạ độ `get(set(v)) == v` |
| **Sơ đồ giao hoán** | `coord(cube * move) == table[coord(cube)][move]` |
| **Vét cạn không gian nhỏ** | 216 + 288 trạng thái lớp cuối |
| **Kiểm kết quả, không kiểm cách làm** | mọi lời giải được *áp dụng* để xem khối có được giải không |
| **Golden string** | hình net in ra terminal |
| **Test chậm được đánh dấu** | `@pytest.mark.slow`; chạy nhanh: `pytest -m "not slow"` |

## Nguyên tắc code sạch được áp dụng

* **Một nguồn sự thật**: bảng nước đi, mảnh góc/cạnh, nước cubie, dữ liệu cho JS đều
  *suy ra* từ hình học, không gõ tay hai lần.
* **Đối tượng giá trị bất biến**: `Cube`, `CubieCube` — so sánh theo giá trị, dùng làm
  khoá dict an toàn.
* **Tách lớp**: mô hình ← tìm kiếm ← phương pháp (CFOP) ← gia sư ← CLI/HTML. Tầng dưới
  không biết tầng trên; CLI chỉ là lớp mỏng.
* **Máy tìm kiếm tổng quát**: không phụ thuộc bài toán, tái sử dụng cho toàn khối, cross, F2L.
* **Dữ liệu thay vì code**: công thức OLL/PLL là dữ liệu kèm gợi ý nhận diện.
* **Không phụ thuộc thư viện ngoài**: mọi thuật toán đọc được ngay trong repo.
