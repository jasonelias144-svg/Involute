"""Berlekamp-Massey for the `dqi` decoder, in the rescaled form that suits a
reversible circuit, and what it needs on the verifier's shots. Written by
Claude for Involute, from the equations of arXiv:2610.22367 (Supplementary
Information I.1); no code from that work was used.

The rounds (r = 1 .. n, syndromes S_1 .. S_n, with S_r = s[r - 1]):

    tau~ = z tau,    Delta = sum_i sigma_i S_(r - i)
    Delta = 0:             (sigma, tau, d) <- (sigma, tau~, d + 1)
    Delta != 0, d >= 0:    replace: (sigma, tau, d) <- (tau~ - sigma / alpha, sigma, -d)
    Delta != 0, d < 0:     retain:  (sigma, tau, d) <- (sigma - alpha tau~, tau~, d + 1)

with alpha = Delta * sigma_0. Textbook BM keeps the template's discrepancy
delta and uses alpha = Delta / delta; the rescaled form keeps sigma_0 * delta
= 1 instead, so delta is never stored, and its replace result is the
textbook one times -1/alpha (the same roots). A circuit can then run both
cases through one multiply-add after a controlled swap.

A circuit pays for each round over the coefficient range it touches, so we
record, per round, the range the round actually needs:

    need_r = deg sigma (before the round)                  if Delta = 0,
             max(deg sigma, deg tau~)                       otherwise,

and the retain rounds with Delta != 0, whose Delta a circuit must keep on a
stack (a replace round's Delta can be read back from sigma_0 = 1/Delta).
A circuit that updates only sigma_0 .. sigma_(k_r) in round r is right on
every shot with need_r <= k_r in every round.

tau in a circuit: a register of 36 words, with z * tau a relabelling of
its words (cyclic), cannot hold tau~ once its degree reaches 36, and on the
verifier's shots it does in almost every shot of weight 34 or less (tau~
reaches degree 70 - weight). The top word then wraps into slot 0. This is
harmless where it happens: in rounds with Delta = 0, where tau is not used,
and with the counter d positive after the round. But slot 0 is then not the
zero constant term the paper's argument assumes, so the reverse pass must
read a replace round as "slot 0 nonzero and d <= 0" (and not a retain), not
by slot 0 alone. `batch_rounds` records `misread`: a shot where that rule
would misread some round.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from vqcc.dqi_model import GF, N_DEFAULT, M_DEFAULT


def _deg(p: list[int]) -> int:
    d = len(p) - 1
    while d > 0 and p[d] == 0:
        d -= 1
    return d


@dataclass
class Rounds:
    sigma: list[int]          # the final locator, up to a nonzero factor
    need: list[int]           # need_r, r = 1 .. n
    case: list[str]           # "zero", "replace" or "retain"


def bm_rounds(gf: GF, s: np.ndarray, rescaled: bool = True) -> Rounds:
    """Run BM round by round (rescaled, or textbook with delta stored)."""
    n = len(s)
    width = n + 2
    sigma, tau = [1] + [0] * (width - 1), [1] + [0] * (width - 1)
    delta, d = 1, 0
    need, case = [], []
    for r in range(1, n + 1):
        tau_s = [0] + tau[:-1]
        dsig = _deg(sigma)
        disc = 0
        for i in range(min(dsig, r - 1) + 1):
            disc ^= gf.mul(sigma[i], int(s[r - 1 - i]))
        if disc == 0:
            need.append(dsig)
            case.append("zero")
            tau, d = tau_s, d + 1
            continue
        need.append(max(dsig, _deg(tau_s)))
        alpha = gf.mul(disc, sigma[0]) if rescaled else gf.mul(disc, gf.inv(delta))
        if d >= 0:
            case.append("replace")
            if rescaled:
                ia = gf.inv(alpha)
                new = [t ^ gf.mul(ia, x) for t, x in zip(tau_s, sigma)]
            else:
                new = [x ^ gf.mul(alpha, t) for x, t in zip(sigma, tau_s)]
                delta = disc
            sigma, tau, d = new, sigma, -d
        else:
            case.append("retain")
            sigma = [x ^ gf.mul(alpha, t) for x, t in zip(sigma, tau_s)]
            tau, d = tau_s, d + 1
    return Rounds(sigma[:_deg(sigma) + 1], need, case)


# ---------------------------------------------------------------- batches

def _vmul(gf: GF, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    out = gf.antilog[(gf.log[a] + gf.log[b]) % gf.order]
    return np.where((a == 0) | (b == 0), 0, out)


def _vinv(gf: GF, a: np.ndarray) -> np.ndarray:
    return gf.antilog[(-gf.log[a]) % gf.order]


def _degrees(p: np.ndarray) -> np.ndarray:
    nz = p != 0
    return p.shape[1] - 1 - np.argmax(nz[:, ::-1], axis=1)


def batch_syndromes(gf: GF, rng: np.random.Generator, weight: int, count: int,
                    m: int = M_DEFAULT, n: int = N_DEFAULT) -> np.ndarray:
    """count syndrome vectors (count x n) of random errors of one weight,
    drawn as the verifier draws them: distinct positions, nonzero values."""
    if weight == 0:
        return np.zeros((count, n), dtype=np.int64)
    pos = rng.integers(0, m, size=(count, weight))
    while True:
        srt = np.sort(pos, axis=1)
        bad = (srt[:, 1:] == srt[:, :-1]).any(axis=1)
        if not bad.any():
            break
        pos[bad] = rng.integers(0, m, size=(int(bad.sum()), weight))
    logv = gf.log[rng.integers(1, gf.order, size=(count, weight), endpoint=True)]
    s = np.zeros((count, n), dtype=np.int64)
    for i in range(n):
        terms = gf.antilog[(logv + (i + 1) * pos) % gf.order]
        s[:, i] = np.bitwise_xor.reduce(terms, axis=1)
    return s


@dataclass
class BatchRounds:
    need: np.ndarray          # count x n, int8
    retains: np.ndarray       # count: retain rounds with Delta != 0
    degree: np.ndarray        # count: the final locator's degree
    misread: np.ndarray       # count: the reverse pass's rule would misread a round


def batch_rounds(gf: GF, s: np.ndarray) -> BatchRounds:
    """The rescaled BM on many syndrome vectors at once (same rounds as
    bm_rounds(rescaled=True))."""
    count, n = s.shape
    width = n + 2
    sigma = np.zeros((count, width), dtype=np.int64)
    tau = np.zeros((count, width), dtype=np.int64)
    sigma[:, 0] = tau[:, 0] = 1
    d = np.zeros(count, dtype=np.int64)
    need = np.zeros((count, n), dtype=np.int8)
    retains = np.zeros(count, dtype=np.int64)
    misread = np.zeros(count, dtype=bool)
    for r in range(1, n + 1):
        tau = np.roll(tau, 1, axis=1)
        tau[:, 0] = 0
        dsig = _degrees(sigma)
        disc = np.zeros(count, dtype=np.int64)
        for i in range(min(r - 1, width - 1) + 1):
            use = dsig >= i
            disc ^= np.where(use, _vmul(gf, sigma[:, i], s[:, r - 1 - i]), 0)
        nz = disc != 0
        need[:, r - 1] = np.where(nz, np.maximum(dsig, _degrees(tau)), dsig)
        alpha = _vmul(gf, disc, sigma[:, 0])
        rep = nz & (d >= 0)
        ret = nz & (d < 0)
        if rep.any():
            ia = _vinv(gf, alpha[rep])[:, None]
            new = tau[rep] ^ _vmul(gf, np.broadcast_to(ia, sigma[rep].shape), sigma[rep])
            tau[rep], sigma[rep] = sigma[rep], new
        if ret.any():
            a = alpha[ret][:, None]
            sigma[ret] ^= _vmul(gf, np.broadcast_to(a, tau[ret].shape), tau[ret])
        retains += ret
        d = np.where(rep, -d, d + 1)
        # a 36-word cyclic tau's slot 0 after the round, and the reverse
        # pass's reading of the round (retain rounds are known from the stack)
        slot0 = tau[:, 0] ^ tau[:, 36]
        misread |= (~ret & (d <= 0) & (slot0 != 0)) != rep
    return BatchRounds(need, retains, _degrees(sigma), misread)
