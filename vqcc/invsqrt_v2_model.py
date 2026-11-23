"""An exact-integer model of invsqrt v2, to choose its parameters before
building it. Written by Claude for Involute.

v2 divides by a short divisor and puts the correction into the numerator:

    m = x * 4^s in [2^20, 2^22)       (normalised; s = 0 .. 10)
    Q = isqrt(m), D = 2Q + 1           (12 bits; v1's divisor has 26)
    e = 4m - D^2,  u = e / D^2         (|u| <= 2^-10)
    1/sqrt(x) = 2^(s+1) / sqrt(4m) = (2^(s+1) / D) * (1 + u)^(-1/2)
              ~ 2^(s+1) * (1 - G / 2^L) / D,   G ~ 2^L (u/2 - 3u^2/8)

G is computed as a circuit would: c ~ 2^P / (2 D^2) from a table on D's
top bits, linear in its low bits; the product e * c, with the partial
products below a cut dropped; and the square term from v's top bits only.
The division then gives N / D to K signed digits, with a centring
rotation: its error is at most 2^-(K+1) turn.

`evaluate` returns the worst error over the inputs as a fraction of the
verifier's tolerance (2^-24 / sqrt(x)), with the division's error taken at
its bound. It is a model, not the circuit: the circuit, once built, is
checked exactly by `vqcc.bitsim` like v1.

    python -m vqcc.invsqrt_v2_model     # the variants, on all 3,133,452 inputs (about 10 s each)
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

MAX_X = 3_133_452


@dataclass(frozen=True)
class Params:
    K: int = 35          # division steps
    L: int = 30          # G is in units of 2^-L
    P: int = 41          # c is in units of 2^-P; c has about P - 23 bits
    bins_bits: int = 7   # table address bits (D's bits 10 .. 11 - bins_bits)
    cut: int = 0         # partial products below 2^cut are dropped
    sq_shift: int = 12   # the square term uses v >> sq_shift


def normalise(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    bl = np.floor(np.log2(x.astype(np.float64))).astype(np.int64) + 1
    s = (22 - bl) // 2
    m = x << (2 * s)
    assert ((m >= 1 << 20) & (m < 1 << 22)).all()
    return s, m


def isqrt(m: np.ndarray) -> np.ndarray:
    q = np.floor(np.sqrt(m.astype(np.float64))).astype(np.int64)
    q -= q * q > m
    q += (q + 1) * (q + 1) <= m
    return q


def table(P: int, bins_bits: int) -> tuple[np.ndarray, np.ndarray]:
    """Integer A, B per bin with c(D) ~ A + B * delta, least squares."""
    lo = 11 - bins_bits
    n = 1 << lo
    A = np.zeros(1 << bins_bits, np.int64)
    B = np.zeros(1 << bins_bits, np.int64)
    delta = np.arange(n, dtype=np.float64)
    M = np.vstack([np.ones_like(delta), delta]).T
    for b in range(1 << bins_bits):
        D = (1 << 11) + (b << lo) + delta
        (a, slope), *_ = np.linalg.lstsq(M, 2.0 ** P / (2 * D * D), rcond=None)
        A[b], B[b] = round(a), round(slope)
    return A, B


def g_units(x: np.ndarray, p: Params) -> dict[str, np.ndarray]:
    """The model's intermediate values for inputs x."""
    s, m = normalise(x)
    D = 2 * isqrt(m) + 1
    e = 4 * m - D * D
    lo = 11 - p.bins_bits
    A, B = table(p.P, p.bins_bits)
    b = (D >> lo) & ((1 << p.bins_bits) - 1)
    c = A[b] + B[b] * (D & ((1 << lo) - 1))
    E = e & ((1 << 14) - 1)             # e in two's complement, 14 bits
    acc = np.zeros_like(e)
    for i in range(14):
        row = c << i
        if p.cut > i:
            row = (row >> p.cut) << p.cut
        acc += (-1 if i == 13 else 1) * ((E >> i) & 1) * row
    v = acc >> (p.P - p.L)              # ~ 2^L * u/2
    vt = v >> p.sq_shift
    sq = (3 * vt * vt << (2 * p.sq_shift)) >> (p.L + 1)
    return {"s": s, "m": m, "D": D, "e": e, "c": c, "v": v, "G": v - sq}


def evaluate(p: Params = Params(), x: np.ndarray | None = None) -> dict:
    if x is None:
        x = np.arange(1, MAX_X + 1, dtype=np.int64)
    w = g_units(x, p)
    ld = np.longdouble
    N = ld(2) ** (w["s"] + 1).astype(ld) * (1 - w["G"].astype(ld) / ld(2) ** p.L)
    target = 1 / np.sqrt(x.astype(ld))
    tol = ld(2) ** -24 * target
    corr = np.abs(N / w["D"].astype(ld) - target) / tol
    ratio = corr + ld(2) ** -(p.K + 1) / tol
    i = int(np.argmax(ratio))
    return {
        "worst": float(ratio[i]),
        "worst_x": int(x[i]),
        "correction_only": float(corr.max()),
        "bits": {k: int(np.abs(w[k]).max()).bit_length() for k in ("D", "e", "c", "v", "G")},
    }


VARIANTS = [
    ("chosen: 128 bins, c 18 bits, cut 11, square from 8 bits", Params(cut=11)),
    ("exact product", Params()),
    ("64 bins", Params(bins_bits=6, cut=11)),
    ("256 bins", Params(bins_bits=8, cut=11)),
    ("c 17 bits (P 40)", Params(P=40, cut=11)),
    ("cut 12", Params(cut=12)),
    ("34 steps", Params(K=34, cut=11)),
    ("36 steps", Params(K=36, cut=11)),
]


def main() -> None:
    for name, p in VARIANTS:
        r = evaluate(p)
        print(f"{name:<58} worst {r['worst']:.3f} at x = {r['worst_x']:,}"
              f" (correction alone {r['correction_only']:.3f}); bits {r['bits']}")


if __name__ == "__main__":
    main()
