"""A zero-error gauge rotation of a DF-THC factorization's weights, to lower
Lambda and so lambda_eff. Written by Claude for Involute, from Gemini's
Theorem 1 (the master engineering packet, 2026-11, shared by the founder).

For each group r, the verifier's two-body tensor is sum_c X_rc (x) X_rc with
X_rc = sum_b W[r, b, c] u_rb u_rb^T, and the one-body term is
h' = h_0 - sum_c omega[r, c] X_rc, with omega = H2_I. Replace, for one group,
W[r] by W[r] V and omega[r] by omega[r] V, with V an orthogonal C x C matrix.
Then sum_c X'_c (x) X'_c = sum_c X_c (x) X_c, sum_c omega'_c X'_c =
sum_c omega_c X_c and sum_c omega'_c^2 = sum_c omega_c^2: the two-body
tensor, h' and the gap are unchanged, so are error_1, error_2 and E_gap, and
the rows U (the angle words, the loaders) are not touched at all.

What changes is the l1 part of Lambda,

    Lambda = ||h'||_* + 1/4 sum_rc (|omega[r, c]| + sum_b |W[r, b, c]|)^2,

that is 1/4 sum_c ||M_r[:, c]||_1^2 with M_r the (B + 1) x C matrix whose
first row is omega[r] and whose other rows are W[r]. (Gemini's packet has
|omega + sum_b W| in place of |omega|. The verifier's own Lambda, before and
after one gauge of the sample's table, fits |omega| exactly: it fell by
12.98198 against 12.98198 predicted, and ||h'||_* came out 12.8802 both
times; the packet's form predicted 14.49 and a negative ||h'||_*.) M_r V is
M_r rotated the same way, so we lower sum_c ||(M_r V)[:, c]||_1^2 by Jacobi
sweeps of plane rotations. For one pair of columns (u, v), the objective
f(t) = ||u cos t + v sin t||_1^2 + ||-u sin t + v cos t||_1^2 has period
pi/2, and its minimum lies at one of the angles where an entry changes sign
(Gemini's claim; we checked it on random pairs, tests/test_dfthcsos_gauge.py).
Proved by Codex (meetings #7, 2026-11-30; checked by Claude): with
a = u cos t + v sin t and b = -u sin t + v cos t, a' = b and b' = -a. Where
no entry changes sign, A = |a|_1 = s.a and B = |b|_1 = r.b for fixed sign
vectors s, r, so A'' = -A, B'' = -B, and
(A^2 + B^2)''/2 = (s.b)^2 + (r.a)^2 - A^2 - B^2 <= 0, since |s.b| <= B and
|r.a| <= A. f is concave between sign changes, so an endpoint is a minimum.
So each pair is solved exactly by evaluating f at those angles. (A sweep
over all pairs is a coordinate descent; it is not claimed to reach the
global optimum.)

The verifier remains the judge: the Kaggle run that uses this checks that the
errors and the gap are unchanged and that Lambda falls by what this module
predicts.
"""
from __future__ import annotations

import numpy as np


def l1_term(W: np.ndarray, H2_I: np.ndarray) -> float:
    """1/4 sum_rc (|omega[r, c]| + sum_b |W[r, b, c]|)^2, the part of Lambda a gauge changes."""
    return 0.25 * float(np.sum((np.abs(H2_I) + np.abs(W).sum(axis=1)) ** 2))


def _pair_objective(u: np.ndarray, v: np.ndarray, t: np.ndarray) -> np.ndarray:
    c, s = np.cos(t)[:, None], np.sin(t)[:, None]
    return np.abs(u * c + v * s).sum(axis=1) ** 2 + np.abs(-u * s + v * c).sum(axis=1) ** 2


def best_angle(u: np.ndarray, v: np.ndarray) -> tuple[float, float, float]:
    """(t, f(t), f(0)) for the best plane rotation of columns u, v."""
    cand = np.concatenate([[0.0], np.mod(np.arctan2(v, u), np.pi / 2), np.mod(np.arctan2(-u, v), np.pi / 2)])
    f = _pair_objective(u, v, cand)
    k = int(np.argmin(f))
    return float(cand[k]), float(f[k]), float(f[0])


def gauge(W: np.ndarray, H2_I: np.ndarray, sweeps: int = 20, tol: float = 1e-12, log=None):
    """Rotated copies (W', H2_I') with a lower l1 term, and the sweep history.

    W has shape (R, B, C) and H2_I shape (R, C). Each accepted rotation lowers
    the pair's objective by more than `tol` times its value; sweeps stop when
    a whole sweep gains less than `tol` relative, or after `sweeps`.
    """
    W = np.array(W, dtype=np.float64)
    om = np.array(H2_I, dtype=np.float64)
    R, B, C = W.shape
    history = [l1_term(W, om)]
    for sweep in range(sweeps):
        for r in range(R):
            M = np.vstack([om[r], W[r]])  # (B + 1) x C
            for i in range(C - 1):
                for j in range(i + 1, C):
                    t, ft, f0 = best_angle(M[:, i], M[:, j])
                    if t == 0.0 or not ft < f0 * (1 - tol):
                        continue
                    c, s = np.cos(t), np.sin(t)
                    for A in (M, W[r]):
                        a, b = A[:, i].copy(), A[:, j].copy()
                        A[:, i], A[:, j] = a * c + b * s, -a * s + b * c
                    a, b = om[r, i], om[r, j]
                    om[r, i], om[r, j] = a * c + b * s, -a * s + b * c
        history.append(l1_term(W, om))
        if log:
            log(f"sweep {sweep + 1}: l1 term {history[-1]:.9f}")
        if history[-2] - history[-1] <= tol * history[-2]:
            break
    return W, om, history
