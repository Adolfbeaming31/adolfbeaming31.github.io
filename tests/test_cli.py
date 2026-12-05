"""Tests for the command-line interface (thin layer over the library)."""

import pytest

from rubik.cli import main
from rubik.cube import Cube


def run(capsys, *argv):
    code = main(list(argv))
    out, err = capsys.readouterr()
    return code, out, err


def test_show_prints_a_net(capsys):
    code, out, _ = run(capsys, "show", "R", "--no-color")
    assert code == 0
    assert out.splitlines()[0] == "      U U F"


def test_scramble_is_reproducible(capsys):
    _, a, _ = run(capsys, "scramble", "--seed", "1", "--no-color")
    _, b, _ = run(capsys, "scramble", "--seed", "1", "--no-color")
    assert a == b and len(a.splitlines()[0].split()) == 25


def test_alg_analysis(capsys):
    code, out, _ = run(capsys, "alg", "R U R' U'", "--no-color")
    assert code == 0
    assert "Nghịch đảo    : U R U' R'" in out
    assert "Đối xứng gương: L' U' L U" in out
    assert "Bậc (lặp lại bao nhiêu lần thì về ban đầu): 6" in out


def test_invalid_input_returns_error_code(capsys):
    code, _, err = run(capsys, "show", "--facelets", "U" * 54)
    assert code == 2 and "Lỗi" in err


@pytest.mark.slow
def test_solve_optimal(capsys):
    code, out, _ = run(capsys, "solve", "R U R' U'", "--method", "optimal")
    assert code == 0 and "U R U' R'  (4 nước)" in out


@pytest.mark.slow
def test_solve_twophase(capsys):
    code, out, _ = run(capsys, "solve", "R U F D L B R2 U2", "--method", "twophase")
    assert code == 0 and "Pha 1" in out and "Pha 2" in out


@pytest.mark.slow
def test_solve_cfop_writes_html(capsys, tmp_path):
    target = tmp_path / "lesson.html"
    code, out, _ = run(capsys, "solve", "R U F' L2 D B R' U2 F", "--html", str(target), "--no-color")
    assert code == 0 and "Cross" in out and target.exists()


@pytest.mark.slow
def test_solve_with_facelets_input(capsys):
    facelets = Cube().apply("R U").facelets
    code, out, _ = run(capsys, "solve", "--facelets", facelets, "--method", "optimal")
    assert code == 0 and "U' R'" in out


@pytest.mark.slow
def test_hint(capsys):
    code, out, _ = run(capsys, "hint", "R U R'", "--no-color")
    assert code == 0 and "F2L" in out and "Các nước đầu tiên tối ưu" in out


def test_build_site_writes_a_static_site(capsys, tmp_path):
    code, out, _ = run(capsys, "build-site", str(tmp_path / "site"))
    assert code == 0 and "site" in out
    assert (tmp_path / "site" / "index.html").exists()
    assert (tmp_path / "site" / "static" / "engine" / "data.js").exists()
