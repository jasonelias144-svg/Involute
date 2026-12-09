"""GF(2^12) circuits traced on basis states: exact, clean, phase-free, and at
the Toffoli price claimed."""
import random

import pytest

from vqcc.build import Builder
from vqcc.dqi_model import GF
from vqcc.gf_circuits import (const_matrix, const_mul_acc, linear_in_place, mul_acc,
                              product_formula, square_matrix)
from vqcc.kmx import parse_lines, run

OUTCOMES = ("zero", "one", "random")


@pytest.fixture(scope="module")
def gf():
    return GF()


def _word(q, reg):
    return sum(q[r] << i for i, r in enumerate(reg))


def test_the_formula_has_44_products_and_is_exact(gf):
    f = product_formula()
    assert len(f.u) == 44
    # a bilinear map is fixed by the basis pairs
    assert all(f.apply(1 << i, 1 << j) == gf.mul(1 << i, 1 << j) for i in range(12) for j in range(12))
    rng = random.Random(0)
    assert all(f.apply(a, b) == gf.mul(a, b)
               for a, b in ((rng.randrange(4096), rng.randrange(4096)) for _ in range(5000)))


@pytest.mark.parametrize("outcomes", OUTCOMES)
def test_mul_acc_is_exact_clean_and_costs_44(gf, outcomes):
    b = Builder()
    a, bb, c = b.alloc(12), b.alloc(12), b.alloc(12)
    mul_acc(b, a, bb, c)
    ops = parse_lines(b.to_kmx().splitlines())
    rng = random.Random(1)
    cases = [(1 << i, 1 << j, 0) for i in range(12) for j in range(12)]
    cases += [(rng.randrange(4096), rng.randrange(4096), rng.randrange(4096)) for _ in range(300)]
    for va, vb, vc in cases:
        x = va | (vb << 12) | (vc << 24)
        q, phase, tof = run(ops, b.num_qubits, x, width=36, outcomes=outcomes,
                            rng=random.Random(x))
        assert _word(q, a) == va and _word(q, bb) == vb
        assert _word(q, c) == vc ^ gf.mul(va, vb)
        assert not any(q[36:]) and phase % 2 == 0 and tof == 44
    assert b.num_qubits == 37          # one ancilla


def test_const_mul_acc_is_exact_with_no_toffolis(gf):
    for k in [1, 2, 0x800, 0xABC, 4095]:
        b = Builder()
        a, c = b.alloc(12), b.alloc(12)
        const_mul_acc(b, k, a, c, gf)
        ops = parse_lines(b.to_kmx().splitlines())
        for va in range(0, 4096, 7):
            q, phase, tof = run(ops, b.num_qubits, va | (5 << 12), width=24)
            assert _word(q, c) == 5 ^ gf.mul(k, va) and tof == 0


@pytest.mark.parametrize("kind", ["const", "square"])
def test_linear_in_place_on_every_input(gf, kind):
    cols = const_matrix(0x5A3, gf) if kind == "const" else square_matrix(gf)
    f = (lambda v: gf.mul(0x5A3, v)) if kind == "const" else (lambda v: gf.mul(v, v))
    b = Builder()
    r = b.alloc(12)
    linear_in_place(b, cols, r)
    ops = parse_lines(b.to_kmx().splitlines())
    for v in range(4096):
        q, phase, tof = run(ops, b.num_qubits, v, width=12)
        assert _word(q, r) == f(v) and tof == 0 and phase == 0


@pytest.mark.parametrize("outcomes", OUTCOMES)
def test_inverse_is_exact_clean_and_costs_220(gf, outcomes):
    from vqcc.gf_circuits import inverse_acc
    b = Builder()
    a, out = b.alloc(12), b.alloc(12)
    inverse_acc(b, a, out)
    ops = parse_lines(b.to_kmx().splitlines())
    rng = random.Random(2)
    values = range(4096) if outcomes == "random" else rng.sample(range(4096), 300)
    for va in values:
        vo = rng.randrange(4096)
        q, phase, tof = run(ops, b.num_qubits, va | (vo << 12), width=24, outcomes=outcomes,
                            rng=random.Random(va))
        expect = gf.inv(va) if va else 0
        assert _word(q, a) == va and _word(q, out) == vo ^ expect
        assert not any(q[24:]) and phase % 2 == 0 and tof == 220
    assert b.num_qubits == 85


def test_open_inverse_closes_clean(gf):
    from vqcc.gf_circuits import OpenInverse
    b = Builder()
    a, out, c = b.alloc(12), b.alloc(12), b.alloc(12)
    inv = OpenInverse(b, a, out)
    for i in range(12):                      # use the inverse while open: c ^= out
        b.cx(out[i], c[i])
    inv.close()
    ops = parse_lines(b.to_kmx().splitlines())
    rng = random.Random(3)
    for va, outcomes in [(v, o) for v in rng.sample(range(4096), 400) + [0, 1]
                         for o in ("random", "zero", "one")]:
        q, phase, tof = run(ops, b.num_qubits, va, width=36, outcomes=outcomes, rng=random.Random(va))
        assert _word(q, c) == (gf.inv(va) if va else 0)
        assert _word(q, out) == 0 and _word(q, a) == va
        assert not any(q[36:]) and phase % 2 == 0 and tof == 220


@pytest.mark.parametrize("outcomes", OUTCOMES)
def test_erase_sum_of_products_preserves_factors_and_phase(gf, outcomes):
    from vqcc.gf_circuits import unmul_sum

    b = Builder()
    pairs = [(b.alloc(12), b.alloc(12)) for _ in range(3)]
    result = b.alloc(12)
    unmul_sum(b, pairs, result)
    ops = parse_lines(b.lines)
    rng = random.Random(91)
    for _ in range(48):
        factors = [rng.randrange(4096) for _ in range(6)]
        total = gf.mul(*factors[0:2]) ^ gf.mul(*factors[2:4]) ^ gf.mul(*factors[4:6])
        initial = sum(a << (12 * i) for i, a in enumerate(factors))
        q, phase, cost = run(ops, b.num_qubits, initial | (total << 72),
                             width=84, outcomes=outcomes, rng=rng)
        assert sum(bit << i for i, bit in enumerate(q)) == initial
        assert phase % 2 == 0 and cost == 0
