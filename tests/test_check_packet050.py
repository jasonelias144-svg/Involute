"""Tests for the packet-independent parts of tools/check_packet050.py."""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import check_packet050 as C  # noqa: E402


def test_trace_is_the_u_coefficient():
    assert C.check_trace_formula()


def test_gf64_is_a_field_over_gf8():
    rng = random.Random(1)
    for _ in range(300):
        x, y, z = (rng.randrange(64) for _ in range(3))
        assert C.emul(x, y) == C.emul(y, x)
        assert C.emul(C.emul(x, y), z) == C.emul(x, C.emul(y, z))
        assert C.emul(x, y ^ z) == C.emul(x, y) ^ C.emul(x, z)
    assert all(any(C.emul(x, y) == 1 for y in range(1, 64)) for x in range(1, 64))


def test_psi_is_bilinear_and_its_basis_tensor_reproduces_it():
    T = C.map_tensor(C.psi, 6, 12)
    terms = [(1 << i, 1 << j, T[(i, j)]) for i in range(6) for j in range(12) if T[(i, j)]]
    rng = random.Random(2)
    for _ in range(200):
        x, yz = rng.randrange(64), rng.randrange(4096)
        acc = 0
        for a, b, c in terms:
            if C.par(a & x) and C.par(b & yz):
                acc ^= c
        assert acc == C.psi(x, yz)


def test_closed_form_is_the_query_at_h0():
    cf = C.closed_form_h0()
    rng = random.Random(3)
    for _ in range(100):
        H, N = rng.randrange(1 << 24), rng.randrange(1 << 24)
        acc = 0
        for (i, j), v in cf.items():
            if H >> i & 1 and N >> j & 1:
                acc ^= v
        d = C.lmul(H, N)
        z = C.lmul(H >> 12, C.lmul(N, N))
        assert acc == d | (z << 24)


def test_a_wrong_term_breaks_the_tensor():
    T = C.map_tensor(C.psi, 6, 12)
    terms = [(1 << i, 1 << j, T[(i, j)]) for i in range(6) for j in range(12) if T[(i, j)]]
    terms[0] = (terms[0][0], terms[0][1], terms[0][2] ^ 1)
    assert C.tensor(terms, 6, 12) != T
