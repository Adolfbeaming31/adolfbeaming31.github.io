# Bài 1 — Mô hình hoá trạng thái khối Rubik

> Mã nguồn: `src/rubik/geometry.py`, `cube.py`, `notation.py`, `cubie.py`, `coords.py`

Muốn máy tính "hiểu" khối Rubik, trước hết phải trả lời: **một trạng thái là gì,
và một nước đi là gì?** Dự án dùng ba mô hình, mỗi mô hình phục vụ một mục đích.

## 1. Mô hình facelet — 54 nhãn dán

Trạng thái là một chuỗi 54 ký tự, mỗi ký tự là màu của một nhãn dán, theo thứ tự mặt
`U R F D L B`, mỗi mặt đọc từ trái sang phải, trên xuống dưới:

```
                 U0 U1 U2
                 U3 U4 U5
                 U6 U7 U8
        L0 L1 L2 F0 F1 F2 R0 R1 R2 B0 B1 B2
        ...
```

Một nước đi **không đổi màu**, nó chỉ **di chuyển nhãn dán** → nước đi là một
*hoán vị* của 54 vị trí: `new[i] = old[p[i]]`.

**Ý tưởng chính của dự án:** không gõ tay bảng hoán vị nào cả. Mỗi nhãn dán có toạ độ
3D (vị trí khối con trong `{-1,0,1}³` + vector pháp tuyến). Một nước đi = "xoay -90°
quanh trục `a` các nhãn dán có `dot(vị trí, a)` thuộc tập lớp được chọn". Mọi loại nước
đi — mặt (`R`), lớp giữa (`M`), xoay rộng (`r`), xoay cả khối (`x`) — đều sinh ra từ
**một** hàm (`cube._quarter_turn`).

Làm sao biết mô hình đúng? Dùng **sự thật của lý thuyết nhóm** làm test:

| Sự thật | Test |
|---|---|
| Mọi nước đi có bậc 4 | `test_every_move_has_order_four` |
| `R U R' U'` có bậc 6 | `test_sexy_move_has_order_six` |
| `R U` có bậc 105 = 3·5·7 | `test_RU_has_order_105` |
| `M = R L' x'` | `test_slice_move_equals_outer_turns_and_rotation` |

Một hoán vị sai gần như chắc chắn phá vỡ ít nhất một điều trên.

## 2. Thuật toán là dữ liệu

`notation.py` coi mỗi nước là cặp `(lớp, số lần xoay 1/4 mod 4)`. Khi đó:

* **nghịch đảo** = đảo ngược danh sách và đổi dấu từng nước ("cởi giày trước, cởi tất sau");
* **rút gọn** = cộng số lần xoay của cùng một lớp; vì các nước quanh cùng một trục giao
  hoán (`R L = L R`), có thể "nhìn xuyên" qua chúng: `R L R → R2 L`;
* **đối xứng gương** = đổi `R↔L` và đảo chiều mọi nước, trừ các nước quanh trục x.

## 3. Mô hình cubie — 20 mảnh

Thay vì 54 màu, ta mô tả 8 góc và 12 cạnh: mảnh nào nằm ở vị trí nào (`cp`, `ep`) và
xoay/lật thế nào (`co`, `eo`). Mô hình này làm lộ ra **ba định luật** của khối Rubik:

1. tổng độ xoay góc ≡ 0 (mod 3);
2. tổng độ lật cạnh ≡ 0 (mod 2);
3. tính chẵn lẻ của hoán vị góc = của hoán vị cạnh.

Vì thế chỉ 1/12 số cách lắp ráp là giải được, và số trạng thái là
8!·3⁷·12!·2¹¹/2 = **43 252 003 274 489 856 000**. `CubieCube.verify()` kiểm tra ba định
luật để phát hiện khối nhập sai trước khi tốn công tìm kiếm.

## 4. Toạ độ — nén trạng thái thành số nguyên

Tìm kiếm cần hàng triệu phép "áp dụng nước đi". Toạ độ (`coords.py`) ánh xạ một *khía
cạnh* của trạng thái thành số nguyên nhỏ (ví dụ độ xoay góc → `0..2186`), dùng hai kỹ
thuật xếp hạng kinh điển: **hệ số tổ hợp** (chọn vị trí nào) và **mã Lehmer** (theo thứ
tự nào). Sau đó một nước đi chỉ là **một lần tra bảng** `table[toạ độ*18 + nước]`.

Tính chất then chốt được test: *đo rồi xoay = xoay rồi đo* (sơ đồ giao hoán).

**Bài tập:** viết toạ độ cho hoán vị của 4 cạnh lớp U và kiểm tra bằng test giao hoán.
