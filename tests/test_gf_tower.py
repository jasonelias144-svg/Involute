"""The tower GF(8) < GF(64) < GF(2^12): every map exact on every input, and
each map's circuit (product into a register, then erased by measurement)
exact and clean."""
import contextlib
import random

import pytest

from vqcc import gf_tower as gt
from vqcc.build import Builder
from vqcc.kmx import parse_lines, run


def test_tower_constants():
    T = gt.tower()
    assert len(T.L_of) == 8 and len(T.K_of) == 64 and len(T.F_of) == 4096
    assert gt.pw(T.lam, 3) == T.lam ^ 1
    assert T.t2 in T.L_of and T.n2 in T.L_of and T.t in T.K_of and T.n in T.K_of


def test_maps_exact_on_every_input():
    T = gt.tower()
    assert all(gt.norm_f().apply(d, d) == T.K_of[gt.mul(d, gt.pw(d, 64))] for d in range(4096))
    assert all(gt.norm_k().apply(c, c) == T.L_of[gt.pw(gt.K_val(c), 9)] for c in range(64))
    assert all(gt.cube_l().apply(d, d) == T.L_of[gt.pw(gt.L_val(d), 3)] for d in range(8))
    assert all(gt.conj_mul().apply(c, g) == T.K_of[gt.mul(gt.pw(gt.K_val(c), 8), gt.L_val(g))]
               for c in range(64) for g in range(8))


def _all_pairs(f, target):
    """f on all 2^na x 2^nb input pairs, as matrix products over GF(2),
    against target; the matrix form is tied to f.apply on random pairs."""
    import numpy as np
    par = np.array([bin(i).count("1") & 1 for i in range(1 << max(f.na, f.nb))], dtype=np.int64)
    A, B = np.arange(1 << f.na), np.arange(1 << f.nb)
    PA = np.stack([par[A & u] for u, _ in f.prods], axis=1)
    PB = np.stack([par[B & v] for _, v in f.prods], axis=1)
    out = np.zeros((len(A), len(B)), dtype=np.int64)
    for k in range(f.no):
        w = np.array([(f.W[k] >> t) & 1 for t in range(len(f.prods))], dtype=np.int64)
        bit = (PA * w) @ PB.T % 2
        if f.lin:
            bit ^= par[A & f.lin[k]][:, None]
        out |= bit << k
    want = np.array([[target(a, b) for b in range(len(B))] for a in range(len(A))], dtype=np.int64)
    assert (out == want).all()
    rng = random.Random(3)
    for _ in range(200):
        a, b = rng.randrange(len(A)), rng.randrange(len(B))
        assert f.apply(a, b) == out[a, b]


def test_y_map_and_conj_f_mul_on_every_pair():
    """Both 12 x 6-bit maps on all 4,096 x 64 input pairs."""
    _all_pairs(gt.y_map(), lambda a, w: gt.pw(gt.mul(a, gt.K_val(w)), 64))
    _all_pairs(gt.conj_f_mul(), lambda a, w: gt.mul(gt.pw(a, 64), gt.K_val(w)))


def test_inverse_chain_identity():
    """D^-1 = conj(D) N^8 N2^-1 with N = N(D), N2 = N^9, on every nonzero D."""
    gf = gt.gf()
    for d in range(1, 4096):
        N = gt.pw(d, 65)
        inv = gt.mul(gt.pw(d, 64), gt.mul(gt.pw(N, 8), gt.pw(gt.pw(N, 9), 6)))
        assert inv == gf.inv(d)


def _circuit_check(f, inputs, same_register=False):
    b = Builder()
    A = b.alloc(f.na)
    B = A if same_register else b.alloc(f.nb)
    Bc = None
    if same_register:
        Bc = b.alloc(f.na)
        for x, y in zip(A, Bc):
            b.cx(x, y)
    out = b.alloc(f.no)
    f.acc(b, A, Bc if same_register else B, out)
    mid = len(b.lines)
    f.erase(b, A, Bc if same_register else B, out)
    if same_register:
        for x, y in zip(A, Bc):
            b.cx(x, y)
    ops_mid = parse_lines(b.lines[:mid])
    ops = parse_lines(b.lines)
    for a, bb in inputs:
        x = sum(((a >> i) & 1) << q for i, q in enumerate(A))
        if not same_register:
            x |= sum(((bb >> i) & 1) << q for i, q in enumerate(B))
        q, phase, tof = run(ops_mid, b.num_qubits, x, width=b.num_qubits)
        got = sum(q[o] << k for k, o in enumerate(out))
        assert got == f.apply(a, a if same_register else bb)
        assert tof == len(f.prods)
        for outcomes in ("zero", "one", "random"):
            q, phase, _ = run(ops, b.num_qubits, x, width=b.num_qubits, outcomes=outcomes,
                              rng=random.Random(a))
            assert phase % 2 == 0
            assert sum(q[i] << i for i in range(len(q))) == x


def test_map_circuits_exact_and_clean():
    _circuit_check(gt.norm_k(), [(c, c) for c in range(64)], same_register=True)
    _circuit_check(gt.conj_mul(), [(c, g) for c in range(64) for g in range(8)])
    rng = random.Random(9)
    _circuit_check(gt.norm_f(), [(d, d) for d in rng.sample(range(4096), 150)], same_register=True)
    _circuit_check(gt.y_map(), [(rng.randrange(4096), rng.randrange(64)) for _ in range(150)])


def test_tower_inverse_gadgets_on_every_input():
    """tower_inverse_acc leaves a^-1 (0 for 0) and nothing else; TowerInverse
    holds it open and closes clean. 78 Toffolis, 40 ancillas, on all 4,096
    inputs, with random measurement outcomes."""
    gf = gt.gf()
    for mode in ("acc", "open"):
        b = Builder()
        a = b.alloc(12)
        out = b.alloc(12)
        if mode == "acc":
            gt.tower_inverse_acc(b, a, out)
            mid = len(b.lines)
        else:
            ti = gt.TowerInverse(b, a, out)
            mid = len(b.lines)
            ti.close()
        assert b.num_qubits == 24 + 40
        ops_mid, ops = parse_lines(b.lines[:mid]), parse_lines(b.lines)
        for v in range(4096):
            x = sum(((v >> i) & 1) << q for i, q in enumerate(a))
            q, phase, tof = run(ops_mid, b.num_qubits, x, width=b.num_qubits, outcomes="random",
                                rng=random.Random(v))
            assert sum(q[o] << k for k, o in enumerate(out)) == (gf.inv(v) if v else 0)
            assert tof == 78
            if mode == "acc":
                assert phase % 2 == 0
                assert not any(q[k] for k in range(b.num_qubits) if k not in a and k not in out)
            else:
                q, phase, tof = run(ops, b.num_qubits, x, width=b.num_qubits, outcomes="random",
                                    rng=random.Random(v + 1))
                assert phase % 2 == 0 and tof == 78
                assert not any(q[k] for k in range(b.num_qubits) if k not in a)


def test_tower_inverse_66_on_every_input():
    """Under inverse66: the same gadgets in 66 Toffolis, on all 4,096 inputs
    with random outcomes; the default is back to 78 afterwards."""
    gf = gt.gf()
    for mode in ("acc", "open"):
        with gt.inverse66():
            b = Builder()
            a = b.alloc(12)
            out = b.alloc(12)
            if mode == "acc":
                gt.tower_inverse_acc(b, a, out)
                mid = len(b.lines)
            else:
                ti = gt.TowerInverse(b, a, out)
                mid = len(b.lines)
                ti.close()
        assert b.num_qubits <= 24 + 40
        ops_mid, ops = parse_lines(b.lines[:mid]), parse_lines(b.lines)
        for v in range(4096):
            x = sum(((v >> i) & 1) << q for i, q in enumerate(a))
            q, phase, tof = run(ops_mid, b.num_qubits, x, width=b.num_qubits, outcomes="random",
                                rng=random.Random(v))
            assert sum(q[o] << k for k, o in enumerate(out)) == (gf.inv(v) if v else 0)
            assert tof == 66
            if mode == "acc":
                assert phase % 2 == 0
                assert not any(q[k] for k in range(b.num_qubits) if k not in a and k not in out)
            else:
                q, phase, tof = run(ops, b.num_qubits, x, width=b.num_qubits, outcomes="random",
                                    rng=random.Random(v + 1))
                assert phase % 2 == 0 and tof == 66
                assert not any(q[k] for k in range(b.num_qubits) if k not in a)
    b = Builder()
    a, out = b.alloc(12), b.alloc(12)
    gt.tower_inverse_acc(b, a, out)
    assert sum(1 for line in b.lines if line.startswith("CCX")) == 78


@pytest.mark.parametrize("fast", [False, True])
def test_lean_tower_inverse_on_every_input(fast):
    """The lean form with its own output (the decoder's reverse rounds):
    out = a^-1 (0 for 0) on all 4,096 inputs; close and close_selected (after
    a CSWAP with the control 0 or 1) leave a restored and every other qubit
    at 0 with no phase, under random outcomes, and under all-zero and all-one
    outcomes on a sample. The chain's middle is remade on closing, 12
    Toffolis (9 under inverse66); the width never exceeds a's 12 plus 40."""
    gf = gt.gf()
    opened, remade = (66, 9) if fast else (78, 12)
    for how in ("close", "selected0", "selected1"):
        with gt.inverse66() if fast else contextlib.nullcontext():
            b = Builder()
            a = b.alloc(12)
            c = b.alloc(1)[0]
            if how == "selected1":
                b.x(c)
            ti = gt.TowerInverse(b, a, None, lean=True, alloc_out=True)
            out = ti.out
            mid = len(b.lines)
            if how == "close":
                ti.close()
            else:
                for x, y in zip(a, out):
                    b.cswap(c, x, y)
                ti.close_selected(c)
            if how == "selected1":
                b.x(c)
        assert b.num_qubits <= 13 + 40
        ops_mid, ops = parse_lines(b.lines[:mid]), parse_lines(b.lines)
        for v in range(4096):
            x = sum(((v >> i) & 1) << q for i, q in enumerate(a))
            q, phase, tof = run(ops_mid, b.num_qubits, x, width=b.num_qubits, outcomes="random",
                                rng=random.Random(v))
            assert sum(q[o] << k for k, o in enumerate(out)) == (gf.inv(v) if v else 0)
            assert tof == opened
            for outcomes in (("random", "zero", "one") if v % 257 == 0 else ("random",)):
                q, phase, tof = run(ops, b.num_qubits, x, width=b.num_qubits, outcomes=outcomes,
                                    rng=random.Random(v + 1))
                swaps = 0 if how == "close" else 12   # the test's own CSWAPs
                assert phase % 2 == 0 and tof == opened + remade + swaps
                assert sum(q[k] << i for i, k in enumerate(a)) == v
                assert not any(q[k] for k in range(b.num_qubits) if k not in a)
