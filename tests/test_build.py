"""Tests for the circuit builder: every gadget on every input of small sizes."""
import math
from fractions import Fraction

import pytest

from vqcc.build import Builder, _decimal
from vqcc.kmx import parse_lines, run


OUTCOMES = ("zero", "one", "random")


def trace(b: Builder, x: int, width: int, outcomes: str, seed: int = 0):
    """Trace one input; "random" draws each outcome from a seeded generator."""
    import random
    ops = parse_lines(b.to_kmx().splitlines())
    stats = {}
    q, phase, tof = run(ops, b.num_qubits, x, width=width, outcomes=outcomes, stats=stats,
                        rng=random.Random(seed * 7919 + x))
    return q, phase, tof, stats


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5])
@pytest.mark.parametrize("outcomes", OUTCOMES)
def test_add_is_exact_clean_and_costs_n_minus_1(n, outcomes):
    b = Builder()
    xa, xb = b.alloc(n), b.alloc(n)
    b.add(xa, xb)
    for va in range(1 << n):
        for vb in range(1 << n):
            x = va | (vb << n)
            q, phase, tof, _ = trace(b, x, 2 * n, outcomes)
            got_a = sum(q[xa[i]] << i for i in range(n))
            got_b = sum(q[xb[i]] << i for i in range(n))
            assert got_a == va and got_b == (va + vb) % (1 << n)
            assert phase % 2 == 0
            assert not any(q[2 * n:])
            assert tof == max(n - 1, 0)


@pytest.mark.parametrize("n", [1, 3, 4])
def test_sub(n):
    b = Builder()
    xa, xb = b.alloc(n), b.alloc(n)
    b.sub(xa, xb)
    for va in range(1 << n):
        for vb in range(1 << n):
            for outcomes in OUTCOMES:
                q, phase, _, _ = trace(b, va | (vb << n), 2 * n, outcomes)
                assert sum(q[xb[i]] << i for i in range(n)) == (vb - va) % (1 << n)
                assert phase % 2 == 0 and not any(q[2 * n:])


def test_and_and_unand_leave_no_phase():
    b = Builder()
    x = b.alloc(2)
    t = b.and_(x[0], x[1])
    b.z_pow(t, Fraction(1, 4))
    b.unand(t, x[0], x[1])
    for v in range(4):
        for outcomes in OUTCOMES:
            q, phase, tof, _ = trace(b, v, 2, outcomes)
            assert tof == 1 and not q[2]
            assert phase % 2 == (Fraction(1, 4) if v == 3 else 0)


def test_freed_qubits_are_reused():
    b = Builder()
    x = b.alloc(2)
    t = b.and_(x[0], x[1]); b.unand(t, x[0], x[1])
    u = b.and_(x[0], x[1]); b.unand(u, x[0], x[1])
    assert b.num_qubits == 3


def test_decimal_angles_are_exact():
    assert _decimal(Fraction(1, 2)) == "0.5"
    assert _decimal(Fraction(7, 4)) == "1.75"
    assert _decimal(Fraction(1, 1 << 20)) == "0.00000095367431640625"
    assert Fraction(_decimal(Fraction(3, 1 << 30))) == Fraction(3, 1 << 30)
    # kickmix requires a point and a digit after it (found on Kaggle: "1"
    # was refused as an angle).
    assert _decimal(Fraction(1)) == "1.0" and _decimal(Fraction(3, 2)) == "1.5"
    assert _decimal(Fraction(-3, 4)) == "-0.75"


KICKMIX_ANGLE = __import__("re").compile(r"[-+]?[0-9]+\.[0-9]+")


def test_every_angle_is_written_as_kickmix_reads_it():
    b = Builder()
    [q] = b.alloc(1)
    wanted = [Fraction(1)] + [Fraction(-1, 2 ** (k - 1)) for k in range(1, 40)]
    for angle in wanted:
        b.z_pow(q, angle)
    angles = [line.split()[2] for line in b.lines if line.startswith("Z_POW")]
    assert len(angles) == len(wanted)
    assert all(KICKMIX_ANGLE.fullmatch(a) for a in angles)
    assert [Fraction(a) for a in angles] == [w % 2 for w in wanted]


def test_registers_are_written():
    b = Builder()
    x = b.alloc(3)
    b.register("x", x)
    b.cx(x[0], x[1])
    text = b.to_kmx()
    assert text.startswith("APPEND_TO_REGISTER q0 r0\n") and 'REGISTER r0 "x"' in text


@pytest.mark.parametrize("n", [1, 2, 3])
def test_cadd_and_csub(n):
    for kind in ("cadd", "csub"):
        b = Builder()
        [c] = b.alloc(1)
        xa, xb = b.alloc(n), b.alloc(n)
        getattr(b, kind)(c, xa, xb)
        for cv in (0, 1):
            for va in range(1 << n):
                for vb in range(1 << n):
                    x = cv | (va << 1) | (vb << (n + 1))
                    for outcomes in OUTCOMES:
                        q, phase, _, _ = trace(b, x, 2 * n + 1, outcomes)
                        want = vb + (va if kind == "cadd" else -va) * cv
                        assert sum(q[xb[i]] << i for i in range(n)) == want % (1 << n)
                        assert sum(q[xa[i]] << i for i in range(n)) == va and q[c] == cv
                        assert phase % 2 == 0 and not any(q[2 * n + 1:])


def signed(v, bits):
    v &= (1 << bits) - 1
    return v - (1 << bits) if v >> (bits - 1) else v


@pytest.mark.parametrize("k", [1, 2, 3, 5])
def test_zero_flag(k):
    b = Builder()
    xs, [t] = b.alloc(k), b.alloc(1)
    b.zero_flag(xs, t)
    for v in range(1 << k):
        for outcomes in OUTCOMES:
            q, phase, tof, _ = trace(b, v, k, outcomes)
            assert q[t] == (v == 0) and sum(q[i] << i for i in range(k)) == v
            assert phase % 2 == 0 and not any(q[k + 1:]) and tof == k - 1


@pytest.mark.parametrize("w", [3, 4, 5])
def test_signed_digit_division_and_its_inverse(w):
    """K steps from R_0 = r0, with a distinct angle per digit: the phase
    must be the sum of the angles of the digits that are -1, and running
    the inverse steps must restore R_0 and every temporary."""
    K = 4
    angles = [None] + [Fraction(1, 2 ** (k + 3)) for k in range(1, K)]
    b = Builder()
    d, r, pads = b.alloc(w), b.alloc(w + 2), b.alloc(2)
    r = b.div_first(r, d, pads)
    for k in range(1, K):
        r = b.div_step(r, d, pads, angles[k])
    mid = list(r)
    b2 = Builder()
    d2, rr, pads2 = b2.alloc(w), b2.alloc(w + 2), b2.alloc(2)
    rr = b2.div_first(rr, d2, pads2)
    for k in range(1, K):
        rr = b2.div_step(rr, d2, pads2, angles[k])
    for k in range(K - 1, 0, -1):
        rr = b2.undiv_step(rr, d2, pads2)
    rr = b2.undiv_first(rr, d2, pads2)
    width = 2 * w + 2
    for dv in range(1, 1 << w, 2):
        for r0 in range(dv):
            R, want = r0, Fraction(0)
            for k in range(K):
                neg = R < 0
                if neg:
                    want += angles[k]
                R = 2 * R + dv if neg else 2 * R - dv
            x = dv | (r0 << w)
            for outcomes in OUTCOMES:
                q, phase, _, _ = trace(b, x, width, outcomes)
                assert signed(sum(q[mid[i]] << i for i in range(w + 2)), w + 2) == R
                assert sum(q[d[i]] << i for i in range(w)) == dv
                assert phase % 2 == want % 2 and not any(q[width:])
                q, phase, _, _ = trace(b2, x, width, outcomes)
                assert sum(q[rr[i]] << i for i in range(w + 2)) == r0
                assert phase % 2 == want % 2 and not any(q[width:])


@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_square_root_in_place(n):
    b = Builder()
    reg = b.alloc(2 * n) + b.alloc(2)
    [one, t1] = b.alloc(2)
    pads = b.alloc(2)
    b.x(one)
    rem, root = b.sqrt(reg, one, t1, pads)
    keep = list(rem), list(root)
    b2 = Builder()
    reg2 = b2.alloc(2 * n) + b2.alloc(2)
    [one2, t12] = b2.alloc(2)
    pads2 = b2.alloc(2)
    b2.x(one2)
    b2.sqrt(reg2, one2, t12, pads2)
    b2.unsqrt(reg2, one2, t12, pads2)
    b2.x(one2)
    for v in range(1 << (2 * n)):
        R, Q = 0, 0
        for i in range(n - 1, -1, -1):
            pair = (v >> (2 * i)) & 3
            R = 4 * R + pair - (4 * Q + 1) if R >= 0 else 4 * R + pair + (4 * Q + 3)
            Q = 2 * Q + (R >= 0)
        for outcomes in OUTCOMES:
            q, phase, _, _ = trace(b, v, 2 * n, outcomes)
            assert sum(q[keep[1][i]] << i for i in range(n)) == Q == math.isqrt(v)
            assert signed(sum(q[keep[0][i]] << i for i in range(n + 2)), n + 2) == R
            assert phase % 2 == 0 and q[one] == 1 and not q[t1] and not any(q[p] for p in pads)
            q, phase, _, _ = trace(b2, v, 2 * n, outcomes)
            assert sum(q[i] << i for i in range(2 * n)) == v
            assert phase % 2 == 0 and not any(q[2 * n:])


@pytest.mark.parametrize("w", range(2, 9))
def test_the_sign_decoding_identity(w):
    """For odd D and odd R with -D <= R < D, the step's sign is bit 1 of
    its result XOR bit 1 of D, in two's complement (only R mod 4 counts)."""
    for d in range(1, 1 << w, 2):
        for r in range(-d, d, 2):  # the odd remainders in [-D, D)
            neg = r < 0
            new = 2 * r + d if neg else 2 * r - d
            assert -d <= new < d and new % 2 == 1
            assert (((new >> 1) & 1) ^ ((d >> 1) & 1)) == neg


@pytest.mark.parametrize("n,size,width", [(0, 1, 3), (1, 1, 2), (1, 2, 3), (2, 3, 4), (3, 5, 3), (3, 8, 5), (4, 11, 4), (5, 32, 3),
                                            (2, 2, 3), (3, 4, 3), (4, 5, 2), (5, 3, 2)])  # the last four leave the top half empty
def test_qrom_xors_the_table_entry(n, size, width):
    import random
    rng = random.Random(n * 100 + size)
    table = [rng.randrange(1 << width) for _ in range(size)]
    b = Builder()
    sel, outs = b.alloc(n), b.alloc(width)
    b.qrom(sel, table, outs)
    for a in range(size):
        for z in range(1 << width):
            for outcomes in OUTCOMES:
                q, phase, tof, _ = trace(b, a | (z << n), n + width, outcomes)
                assert sum(q[sel[i]] << i for i in range(n)) == a
                assert sum(q[outs[j]] << j for j in range(width)) == z ^ table[a]
                assert phase % 2 == 0 and not any(q[n + width:])
                assert tof <= max(size - 2, 0)
    assert b.num_qubits <= n + width + max(n - 1, 0)
