import random

from vqcc import gf_circuits
from vqcc.build import Builder
from vqcc.dqi_model import GF
from vqcc.kmx import parse_lines, run


def test_crt42_is_the_field_product_with_42_products():
    f = gf_circuits.crt42_formula()
    assert len(f.u) == 42
    gf = GF()
    rng = random.Random(12)
    for _ in range(3000):
        a, b = rng.randrange(4096), rng.randrange(4096)
        assert f.apply(a, b) == gf.mul(a, b)


def test_mul_acc_under_crt42_is_exact_clean_and_costs_42():
    gf = GF()
    with gf_circuits.formula("crt42"):
        b = Builder()
        a, bb, c = b.alloc(12), b.alloc(12), b.alloc(12)
        gf_circuits.mul_acc(b, a, bb, c)
    assert gf_circuits.current_formula() is gf_circuits.product_formula()   # the default is back
    ops = parse_lines(b.to_kmx().splitlines())
    rng = random.Random(1)
    cases = [(1 << i, 1 << j, 0) for i in range(12) for j in range(12)]
    cases += [(rng.randrange(4096), rng.randrange(4096), rng.randrange(4096)) for _ in range(200)]
    word = lambda q, reg: sum(q[k] << i for i, k in enumerate(reg))
    for outcomes in ("zero", "random"):
        for va, vb, vc in cases:
            x = va | (vb << 12) | (vc << 24)
            q, phase, tof = run(ops, b.num_qubits, x, width=36, outcomes=outcomes, rng=random.Random(x))
            assert word(q, a) == va and word(q, bb) == vb and word(q, c) == vc ^ gf.mul(va, vb)
            assert not any(q[36:]) and phase % 2 == 0 and tof == 42
    assert b.num_qubits == 37
