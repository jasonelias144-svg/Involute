"""Gemini's Theorem 11-13 core (top-down Newton-Feistel contraction), S = 2, checked on
every input with ideal tables: is the residual as narrow as claimed, and does a purely
linear second stage reach the tolerance?"""
import numpy as np
from fractions import Fraction

N = 3_133_452
x = np.arange(1, N + 1, dtype=np.int64)
e = np.floor(np.log2(x.astype(np.float64))).astype(np.int64)
e -= (np.left_shift(np.int64(1), e) > x); e += (np.left_shift(np.int64(1), e + 1) <= x)
k = e // 2                                    # x = 4^k * m, m in [1, 4)
M = x << (20 - 2 * k)                         # M = 2^20 m, integer in [2^20, 2^22)
y = 2.0**10 / np.sqrt(M.astype(np.float64))   # y = 1/sqrt(m) in (1/2, 1]
TAU = 2.0**-24

for K1 in (12, 13, 14, 15):
    y1 = np.round(y * 2.0**K1) / 2.0**K1      # ideal stage 1: y rounded to K1 bits
    T1 = 2.0**20 / y1**2                      # 2^20 / y1^2 (exact in float64 to ~1e-16 rel)
    Mstar = np.floor(T1).astype(np.int64)
    R1 = Mstar - M                            # the residual left in M's wires
    width = int(np.ceil(np.log2(np.abs(R1).max() + 1))) + 1   # signed width
    r = T1 - M                                # exact residual incl. fraction
    eps = r / T1                              # relative residual
    lin = y1 * (1 + eps / 2)                  # purely linear stage 2
    quad = lin + y1 * 3 / 8 * eps**2
    err_lin = np.abs(lin - y) / y / TAU
    err_quad = np.abs(quad - y) / y / TAU
    print(f"K1 = {K1}: |R1| max {np.abs(R1).max():,} -> {width} signed bits "
          f"(claim for K1=14: 11); max |eps| = {np.abs(eps).max() / 2.0**-14:.3f} x 2^-14; "
          f"linear stage-2 error {err_lin.max():.4f} tau, with quadratic {err_quad.max():.6f} tau")
