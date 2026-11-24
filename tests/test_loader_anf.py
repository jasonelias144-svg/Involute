"""Tests for vqcc/loader_anf.py, our generic table loader (written by Claude)."""
from itertools import combinations

import numpy as np
import pytest

from vqcc import loader_anf as L


def test_completion_keeps_the_rows_and_the_normal_form_inverts():
    rng = np.random.default_rng(1)
    for n, R in [(1, 1), (1, 2), (4, 11), (5, 32), (6, 37), (7, 100)]:
        t = rng.integers(0, 2, (R, 3)).astype(np.uint8)
        f = L.complete(t, n)
        assert f.shape == (1 << n, 3) and (f[:R] == t).all()
        assert (L.anf(L.anf(f)) == f).all()          # the Moebius transform is its own inverse


def test_completion_leaves_the_top_bit_out_when_it_is_never_set():
    t = np.random.default_rng(2).integers(0, 2, (16, 2)).astype(np.uint8)
    c = L.anf(L.complete(t, 6))                       # 16 rows use 4 of the 6 bits
    assert not c[16:].any()                           # no term has bit 4 or 5


@pytest.mark.parametrize("n,R,B", [(5, 23, 4), (6, 50, 7), (7, 90, 5)])
def test_every_split_simulates_correctly(n, R, B):
    t = np.random.default_rng(n).integers(0, 2, (R, B)).astype(np.uint8)
    coef = L.anf(L.complete(t, n))
    for l in range(1, min(n, 6) + 1):
        for low in combinations(range(n), l):
            p = L.plan(coef, n, tuple(b for b in range(n) if b not in low))
            assert L.simulate(t, n, p)["toffoli"] == p.toffoli


def test_linear_words_cost_nothing():
    addr = np.arange(100)
    words = np.stack([addr & 127, (addr ^ (addr >> 3)) & 127], axis=1)
    r = L.price(words, 7)
    assert r["toffoli"] == 0 and r["checked"]


def test_one_product_costs_one_toffoli():
    addr = np.arange(64)
    words = (((addr >> 1) & 1) & ((addr >> 5) & 1)).reshape(-1, 1)    # a1 * a5, one bit
    assert L.price(words, 1)["toffoli"] == 1


def test_a_wrong_plan_is_caught():
    t = np.random.default_rng(3).integers(0, 2, (40, 3)).astype(np.uint8)
    coef = L.anf(L.complete(t, 6))
    p = L.plan(coef, 6, (3, 4, 5))
    rows, base, expr = p.terms[max(p.terms)]
    p.terms[max(p.terms)] = (rows, base, [e ^ 1 for e in expr])      # break one fan-out
    with pytest.raises(AssertionError):
        L.simulate(t, 6, p)


def test_random_full_size_loader_within_the_cap():
    w = np.random.default_rng(4).integers(0, 128, (1220, 5))
    r = L.price(w, 7)
    assert r["checked"] and r["qubits"] <= 128
    assert r["unary_iteration"] == 1218 and r["toffoli"] < r["unary_iteration"]


def test_the_kaggle_script_loads_the_embedded_module(tmp_path):
    # Run the script's embedding block alone, as Kaggle runs it: the module is
    # executed from its text, not imported (its dataclasses must still work).
    import subprocess
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    run = subprocess.run([sys.executable, "tools/kaggle/embed.py", "tools/kaggle/stage6_price.py", "vqcc/loader_anf.py"],
                         capture_output=True, text=True, check=True, cwd=root).stdout
    block = run[:run.index('LOG["module_sha256"]')] + 'print(L.price(__import__("numpy").arange(40).reshape(-1, 1) % 7, 3)["checked"])\n'
    script = tmp_path / "block.py"
    script.write_text(block)
    out = subprocess.run([sys.executable, "-I", str(script)], capture_output=True, text=True, cwd=tmp_path)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "True"
