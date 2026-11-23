"""Angle words for `dfthcsos` rows, and a word optimizer for the one-body
rows. Written by Claude for Involute.

The verifier's contract (its scoring notes): each row of the angle-word
table is a unit vector prepared from e_0 by N - 1 Givens rotations on a tree,
edge t rotating (parent, child) by theta_t, with theta / pi = word / 2^(brot-1).
`decode` restates that map; `encode` inverts it and rounds to the nearest word.

error_1 depends on the N one-body rows only, once h1' is fixed (it is built
from the decoded two-body rows): each row is paired with an exact eigenvector
of h1' by a one-to-one assignment on |overlap|, takes its eigenvalue, and

    error_1 = || sum_j lambda_j v_j v_j^T - h1' ||_F.

Rounding each eigenvector to the nearest words ignores how the rows' errors
combine. `optimize_one_body` moves single words by +-1 while error_1 falls:
for row j and a trial row v', with E the current residual,

    new error^2 - error^2 = 2 lambda_j (v'^T E v' - v^T E v) + 2 lambda_j^2 (1 - (v' . v)^2),

so all 2 (N - 1) moves of a row are scored at once.
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import linear_sum_assignment


def log_depth_tree(n: int) -> np.ndarray:
    """The binary tree the reference uses: at depth l, node j has children
    j and j + 2^l; edges in breadth-first order (for n = 8: (0,1), (0,2),
    (1,3), (0,4), (2,6), (1,5), (3,7))."""
    edges, level, depth = [], [0], 0
    while len(edges) < n - 1:
        nxt = []
        for j in level:
            nxt.append(j)
            if j + (1 << depth) < n:
                edges.append((j, j + (1 << depth)))
                nxt.append(j + (1 << depth))
        level, depth = nxt, depth + 1
    return np.asarray(edges, dtype=np.int64)


def decode(words: np.ndarray, tree: np.ndarray, brot: int) -> np.ndarray:
    """Rows of words (..., N - 1) to unit vectors (..., N)."""
    words = np.asarray(words)
    theta = np.pi * words.astype(np.float64) / (1 << (brot - 1))
    c, s = np.cos(theta), np.sin(theta)
    v = np.zeros(words.shape[:-1] + (words.shape[-1] + 1,))
    v[..., 0] = 1.0
    for t, (p, q) in enumerate(tree):
        vp, vq = v[..., p].copy(), v[..., q]
        v[..., p] = c[..., t] * vp - s[..., t] * vq
        v[..., q] = s[..., t] * vp + c[..., t] * vq
    return v


def angles(vectors: np.ndarray, tree: np.ndarray) -> np.ndarray:
    """Unit vectors (M, N) to their exact angles theta / pi in [0, 2), (M, N - 1):
    the tree's rotations undone from the last edge to the first."""
    u = np.array(vectors, dtype=np.float64, ndmin=2)
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    theta = np.zeros((u.shape[0], u.shape[1] - 1))
    for t in range(len(tree) - 1, -1, -1):
        p, q = tree[t]
        theta[:, t] = np.arctan2(u[:, q], u[:, p])
        u[:, p] = np.hypot(u[:, p], u[:, q])
        u[:, q] = 0.0
    return np.mod(theta / np.pi, 2.0)


def encode(vectors: np.ndarray, tree: np.ndarray, brot: int) -> np.ndarray:
    """Unit vectors (M, N) to their nearest words (M, N - 1)."""
    x = angles(vectors, tree) * (1 << (brot - 1))
    return np.floor(x + 0.5).astype(np.int64) % (1 << brot)


def error_1(words: np.ndarray, h1p: np.ndarray, tree: np.ndarray, brot: int) -> float:
    """The verifier's error_1 for one-body rows `words`, given h1'."""
    v = decode(words, tree, brot)
    lam, V = np.linalg.eigh(h1p)
    rows, cols = linear_sum_assignment(-np.abs(v @ V))
    matched = np.empty_like(lam)
    matched[rows] = lam[cols]
    return float(np.linalg.norm(np.einsum("j,jp,jq->pq", matched, v, v) - h1p))


def optimize_one_body(h1p: np.ndarray, tree: np.ndarray, brot: int, sweeps: int = 20,
                      words: np.ndarray | None = None) -> tuple[np.ndarray, list[float]]:
    """Words for the N one-body rows with a small error_1, and its history
    (the error under the eigenvector pairing fixed at the start; `error_1`
    gives the verifier's figure). Row j is paired with the j-th eigenvector
    of np.linalg.eigh(h1p) throughout, so `words`, if given, must be in that
    order (as `encode` of eigh's eigenvectors gives them)."""
    lam, V = np.linalg.eigh(h1p)
    n = len(lam)
    W = encode(V.T, tree, brot) if words is None else np.array(words, dtype=np.int64)
    mod = 1 << brot
    v = decode(W, tree, brot)
    E = np.einsum("j,jp,jq->pq", lam, v, v) - h1p
    err2 = float(np.sum(E * E))
    history = [err2 ** 0.5]
    steps = np.concatenate([np.eye(n - 1, dtype=np.int64), -np.eye(n - 1, dtype=np.int64)])
    for _ in range(sweeps):
        improved = False
        for j in np.argsort(-np.abs(lam)):
            trials = (W[j][None, :] + steps) % mod
            vt = decode(trials, tree, brot)
            base = v[j] @ E @ v[j]
            gain = (2 * lam[j] * (np.einsum("kp,pq,kq->k", vt, E, vt) - base)
                    + 2 * lam[j] ** 2 * (1 - (vt @ v[j]) ** 2))
            k = int(np.argmin(gain))
            if gain[k] < -1e-15:
                E += lam[j] * (np.outer(vt[k], vt[k]) - np.outer(v[j], v[j]))
                W[j], v[j] = trials[k], vt[k]
                err2 = float(np.sum(E * E))
                improved = True
        history.append(err2 ** 0.5)
        if not improved:
            break
    return W, history
