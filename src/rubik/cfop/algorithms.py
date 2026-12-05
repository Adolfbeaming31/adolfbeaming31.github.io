"""Last-layer algorithm sets: data, not code.

After F2L only the U layer is unsolved. There are 57 OLL cases and 21 PLL cases, so
CFOP learners usually start with **4-look last layer (4LLL)**:

1. OLL edges   — 3 algorithms: make a cross of the top colour
2. OLL corners — 7 algorithms: finish the top face
3. PLL corners — 2 algorithms: put the corners in place
4. PLL edges   — 4 algorithms: put the edges in place

and later learn the full PLL set (21 algorithms, one look).

Each case carries a Vietnamese *recognition hint*. The tutor does not need the hints
to recognise a case (it tries every algorithm with every U adjustment, see
:mod:`.last_layer`), but humans do.

Every algorithm here is *verified by the test suite*: it must keep F2L solved, OLL
algorithms must reach their goal for some case, every PLL must permute only the last
layer, and together the sets must cover every possible last-layer state.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    name: str
    alg: str
    hint: str  # how to recognise the case (Vietnamese)


OLL_EDGES: tuple[Case, ...] = (
    Case("Line", "F R U R' U' F'",
         "Hai cạnh đối diện đã đúng màu, tạo thành một đường thẳng ngang (cầm đường nằm ngang)."),
    Case("L-shape", "f R U R' U' f'",
         "Hai cạnh kề nhau đã đúng màu, tạo hình chữ L (cầm chữ L ở góc sau-trái)."),
    Case("Dot", "F R U R' U' F' f R U R' U' f'",
         "Chỉ có tâm đúng màu, không cạnh nào đúng: làm 'Line' rồi 'L-shape'."),
)

# Corner hints describe the *pattern*, not a hand position: the tutor prints a
# top-view picture of the case already turned into the position the algorithm expects.
OLL_CORNERS: tuple[Case, ...] = (
    Case("Sune", "R U R' U R U2 R'",
         "Đúng một góc đã đúng màu; ba góc còn lại cần xoay cùng một chiều (hình 'con cá')."),
    Case("Antisune", "R U2 R' U' R U' R'",
         "Đúng một góc đã đúng màu; ba góc còn lại xoay theo chiều ngược với Sune."),
    Case("H", "R U R' U R U' R' U R U2 R'",
         "Không góc nào đúng màu; hai cặp 'đèn pha' nằm ở hai mặt đối diện."),
    Case("Pi", "R U2 R2 U' R2 U' R2 U2 R",
         "Không góc nào đúng màu; chỉ có một cặp đèn pha."),
    Case("Headlights", "R2 D R' U2 R D' R' U2 R'",
         "Hai góc kề nhau đúng màu; hai góc kia tạo thành một cặp đèn pha."),
    Case("T", "r U R' U' r' F R F'",
         "Hai góc kề nhau đúng màu; hai góc kia nhìn ra hai mặt đối diện (hình chữ T)."),
    Case("Bowtie", "F' r U R' U' r' F R",
         "Hai góc chéo nhau đúng màu (hình chiếc nơ)."),
)

# PLL hints describe *what the case swaps* (accurate for every orientation); the tutor
# additionally prints the exact piece cycles it computed for the cube in hand.
PLL: tuple[Case, ...] = (
    Case("Aa", "x R' U R' D2 R U' R' D2 R2 x'", "Ba góc xoay vòng, cạnh đã đúng (có một cặp đèn pha)."),
    Case("Ab", "x R2 D2 R U R' D2 R U' R x'", "Ba góc xoay vòng theo chiều ngược Aa, cạnh đã đúng."),
    Case("E", "x' R U' R' D R U R' D' R U R' D R U' R' D' x", "Hai cặp góc đổi chỗ, cạnh đã đúng: không có đèn pha nào."),
    Case("F", "R' U' F' R U R' U' R' F R2 U' R' U' R U R' U R", "Đổi hai góc kề nhau và hai cạnh đối diện; một mặt có thanh 1×3 liền."),
    Case("Ga", "R2 U R' U R' U' R U' R2 U' D R' U R D'", "Ba góc và ba cạnh cùng xoay vòng (họ G)."),
    Case("Gb", "R' U' R U D' R2 U R' U R U' R U' R2 D", "Ba góc và ba cạnh cùng xoay vòng (họ G)."),
    Case("Gc", "R2 U' R U' R U R' U R2 U D' R U' R' D", "Ba góc và ba cạnh cùng xoay vòng (họ G)."),
    Case("Gd", "R U R' U' D R2 U' R U' R' U R' U R2 D'", "Ba góc và ba cạnh cùng xoay vòng (họ G)."),
    Case("H", "M2 U M2 U2 M2 U M2", "Góc đã đúng; hai cặp cạnh đối diện đổi chỗ."),
    Case("Ja", "R' U L' U2 R U' R' U2 R L", "Đổi hai góc kề và hai cạnh kề; có một khối 1×3 liền màu."),
    Case("Jb", "R U R' F' R U R' U' R' F R2 U' R'", "Đổi hai góc kề và hai cạnh kề; có một khối 1×3 liền màu."),
    Case("Na", "R U R' U R U R' F' R U R' U' R' F R2 U' R' U2 R U' R'", "Đổi hai góc chéo và hai cạnh đối diện (họ N)."),
    Case("Nb", "R' U R U' R' F' U' F R U R' F R' F' R U' R", "Đổi hai góc chéo và hai cạnh đối diện (họ N, chiều ngược)."),
    Case("Ra", "R U' R' U' R U R D R' U' R D' R' U2 R'", "Đổi hai góc kề và hai cạnh kề; có đèn pha (họ R)."),
    Case("Rb", "R2 F R U R U' R' F' R U2 R' U2 R", "Đổi hai góc kề và hai cạnh kề; có đèn pha (họ R, chiều ngược)."),
    Case("T", "R U R' U' R' F R2 U' R' U' R U R' F'", "Đổi hai góc kề và hai cạnh đối diện; đèn pha hai bên tạo chữ T."),
    Case("Ua", "R U' R U R U R U' R' U' R2", "Góc đã đúng; ba cạnh xoay vòng (một mặt đã hoàn chỉnh, cầm ở sau)."),
    Case("Ub", "R2 U R U R' U' R' U' R' U R'", "Góc đã đúng; ba cạnh xoay vòng theo chiều ngược Ua."),
    Case("V", "R' U R' U' y R' F' R2 U' R' U R' F R F", "Đổi hai góc chéo và hai cạnh kề; có khối 2×2 liền màu."),
    Case("Y", "F R U' R' U' R U R' F' R U R' U' R' F R F'", "Đổi hai góc chéo và hai cạnh kề."),
    Case("Z", "M' U M2 U M2 U M' U2 M2", "Góc đã đúng; hai cặp cạnh kề đổi chỗ."),
)

_PLL_BY_NAME = {case.name: case for case in PLL}

#: 2-look PLL uses a subset of the full PLL set.
PLL_CORNERS: tuple[Case, ...] = (
    Case("T", _PLL_BY_NAME["T"].alg, "Đèn pha trên một mặt: hai góc kề nhau cần đổi chỗ (cầm đèn pha ở bên trái)."),
    Case("Y", _PLL_BY_NAME["Y"].alg, "Không có đèn pha: hai góc chéo nhau cần đổi chỗ."),
)
PLL_EDGES: tuple[Case, ...] = tuple(_PLL_BY_NAME[n] for n in ("Ua", "Ub", "H", "Z"))
