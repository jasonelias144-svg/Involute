"""The rescaled Berlekamp-Massey as a reversible circuit (design A, forward
and reverse passes). Written by Claude for Involute; the algorithm is that of
`vqcc.dqi_bm` (from arXiv:2610.22367's equations), and each round is
checked against it by tracing (tests/test_dqi_bm_circuit.py).

Registers (12-qubit words unless said):
- S[0..69]: the syndromes S_1..S_70, read only here;
- sigma[0..35], tau[0..35]: the locator and its template. tau~ = z tau is
  a relabelling of tau's words (cyclic), so it costs no gates;
- d: the signed counter, 8 qubits, two's complement;
- a stack of two entries, each a discrepancy (12) and its round (7).

Round r over coefficients 0..k_r:
    Delta = sum_i sigma_i S_(r-i)                (k'+1 products)
    nz = [Delta != 0]; rep = nz and d >= 0; ret = nz and d < 0
    alpha = Delta sigma_0; inv = 1/alpha         (a product, an inverse)
    mult = rep ? inv : alpha                     (a controlled swap)
    if rep: swap sigma and tau~                  (controlled swaps)
    sigma ^= mult * tau                          (k+1 products)
    if ret: push (Delta, r)
    d = (rep ? ~d : d) + 1                       (-d under rep, two's complement; else d + 1)
The round's temporaries (Delta, alpha, inv, the flags) are then measured
out. Each measurement leaves a phase that depends on the measured value;
the reverse pass recomputes the same values and removes those phases
(`Deferred`), so no Toffoli is spent erasing them here.

Reverse round r reads the round's case from the state after it:
- retain iff a stack entry holds round r;
- otherwise replace iff d' <= 0 and tau's slot 0 is nonzero (a replace
  leaves tau = old sigma, whose constant term is never 0; trailing rounds
  with Delta = 0, where the cyclic tau can wrap into slot 0, have d' >= 1);
- otherwise Delta was 0.
Then Delta = 1/sigma'_0 (replace) or the stack's (retain), alpha and its
inverse are recomputed, the deferred phases removed, the round undone, and
the temporaries erased: Delta at the end by the convolution with the
restored sigma.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from vqcc.build import Builder
from vqcc.gf_circuits import OpenInverse, inverse_acc, mul_acc, unmul, unmul_sum

W = 12
D_BITS = 8
R_BITS = 7


def cutoff(r: int, extra: int = 1, *, early_degree: int = 0) -> int:
    """Highest coefficient updated in both directions of round r.

    Zero selects the original schedule. For an early-degree guard g, keep
    at least degrees 0..g once reachable, until the original range catches
    up. Neither polynomial can reach a degree above r after r shifts.
    """
    if not isinstance(early_degree, int) or not 0 <= early_degree <= 35:
        raise ValueError("early_degree must be in 0..35")
    original = min((r + 1) // 2 + extra, 35)
    if early_degree == 0:
        return original
    return min(r, max(original, early_degree))


@dataclass
class Deferred:
    """Measured temporaries whose phase fix-ups wait for the reverse pass:
    (name, outcome bits) per register, by round."""
    rounds: dict = field(default_factory=dict)


class _OwnedOpenInverse(OpenInverse):
    """An Itoh-Tsujii OpenInverse that releases its own output on close."""

    def __init__(self, b: Builder, a: list[int], out: list[int]):
        super().__init__(b, a, out)
        self._b, self.out = b, out

    def close(self) -> None:
        super().close()
        self._b.release(self.out)


@dataclass
class Layout:
    S: list[list[int]]
    sigma: list[list[int]]
    tau: list[list[int]]          # tau[i] is the register holding coefficient i now
    d: list[int]
    stack: list[tuple[list[int], list[int]]]
    inverse: str = "itoh-tsujii"      # or "tower" (vqcc.gf_tower)
    early_degree: int = 0

    def discrepancy_degree(self, r: int, extra: int) -> int:
        """sigma is read before this round writes it; only tau is rotated."""
        if self.early_degree == 0:
            return min(r - 1, cutoff(r, extra))
        return cutoff(r - 1, extra, early_degree=self.early_degree)

    def update_products(self, r: int, k: int) -> range:
        """Include the top swap, but omit its zero product in guarded prefix rounds.

        If a replace has already happened, tau has lost a shift and cannot
        reach degree r. Otherwise d >= 0. A zero discrepancy gives alpha=0,
        and a replace moves the old (zero) sigma[r] into tau[r].
        """
        if r <= self.early_degree and k == r:
            return range(r)
        return range(k + 1)

    def open_inverse(self, b: Builder, a: list[int], out: list[int] | None = None):
        """out=None: the inverse allocates its output itself, as `.out`, and
        releases it when it closes (the tower's lean form allocates it after
        erasing the middle of its chain, and releases it before remaking it,
        so the output never coexists with the whole chain: the reverse
        rounds' peak). With out given, the caller keeps it, as before."""
        if self.inverse == "tower":
            from vqcc.gf_tower import TowerInverse
            return TowerInverse(b, a, out, lean=True, alloc_out=out is None)
        if out is not None:
            return OpenInverse(b, a, out)
        return _OwnedOpenInverse(b, a, b.alloc(W))

    def inverse_acc(self, b: Builder, a: list[int], out: list[int]) -> None:
        if self.inverse == "tower":
            from vqcc.gf_tower import tower_inverse_acc
            tower_inverse_acc(b, a, out)
        else:
            inverse_acc(b, a, out)

    @classmethod
    def alloc(cls, b: Builder, S: list[list[int]], inverse: str = "itoh-tsujii",
              *, early_degree: int = 0) -> "Layout":
        sigma = [b.alloc(W) for _ in range(36)]
        tau = [b.alloc(W) for _ in range(36)]
        b.x(sigma[0][0])            # sigma = 1
        b.x(tau[0][0])              # tau = 1
        d = b.alloc(D_BITS)
        stack = [(b.alloc(W), b.alloc(R_BITS)) for _ in range(2)]
        return cls(S, sigma, tau, d, stack, inverse, early_degree)


def _measure_out(b: Builder, reg: list[int]) -> list[int]:
    bits = [b.hmr(q) for q in reg]
    b.release(reg)
    return bits


def _increment(b: Builder, reg: list[int]) -> None:
    one = b.alloc(len(reg))
    b.x(one[0])
    b.add(one, reg)
    b.x(one[0])
    b.release(one)


def _eq_const(b: Builder, reg: list[int], value: int, target: int) -> None:
    """target ^= [reg == value]."""
    ones = [q for i, q in enumerate(reg) if (value >> i) & 1]
    for q in ones:
        b.x(q)
    b.zero_flag(reg, target)
    for q in ones:
        b.x(q)


def _push(b: Builder, L: Layout, ret: int, delta: list[int], r: int) -> None:
    """If ret: write (delta, r) into the first free stack entry (a free entry
    has round 0). Overflow (both used) is a failure, not handled."""
    (d1, r1), (d2, r2) = L.stack
    z1 = b.alloc(1)[0]
    b.zero_flag(r1, z1)                      # z1 = entry 1 free
    g1 = b.and_(ret, z1)
    b.x(z1)
    g2 = b.and_(ret, z1)                     # ret and entry 1 used
    b.x(z1)
    for g, (dd, rr) in ((g1, (d1, r1)), (g2, (d2, r2))):
        for i in range(W):
            b.ccx(g, delta[i], dd[i])
        for i in range(R_BITS):
            if (r >> i) & 1:
                b.cx(g, rr[i])
    b.x(z1)
    b.unand(g2, ret, z1)
    b.x(z1)
    # g1 = ret and [entry 1 now holds round r]; z1 = [entry 1 now free] xor g1
    b.cx(g1, z1)
    b.zero_flag(r1, z1)                      # z1 = 0
    b.release([z1])
    h = b.alloc(1)[0]
    _eq_const(b, r1, r, h)
    b.unand(g1, ret, h)
    _eq_const(b, r1, r, h)
    b.release([h])


def forward_round(b: Builder, L: Layout, r: int, deferred: Deferred, extra: int = 1) -> None:
    k = cutoff(r, extra, early_degree=L.early_degree)
    L.tau = [L.tau[-1]] + L.tau[:-1]          # tau~ = z tau, by relabelling
    delta = b.alloc(W)
    for i in range(L.discrepancy_degree(r, extra) + 1):
        mul_acc(b, L.sigma[i], L.S[r - 1 - i], delta)
    nz = b.alloc(1)[0]
    b.zero_flag(delta, nz)
    b.x(nz)                                  # nz = [Delta != 0]
    sign = L.d[-1]
    b.x(sign)
    rep = b.and_(nz, sign)                   # nz and d >= 0
    b.x(sign)
    alpha = b.alloc(W)
    mul_acc(b, delta, L.sigma[0], alpha)
    # Delta's last uses are alpha and the push, so push now and measure
    # Delta out before the inverse: it never coexists with the inverse's
    # intermediates (the peak). ret, used only by the push, goes with it.
    # Their phases are repaid in the reverse round, where both are live.
    ret = b.and_(nz, sign)                   # nz and d < 0
    _push(b, L, ret, delta, r)
    m_delta = _measure_out(b, delta)
    m_ret = _measure_out(b, [ret])
    inv = b.alloc(W)
    L.inverse_acc(b, alpha, inv)
    for i in range(W):
        b.cswap(rep, alpha[i], inv[i])       # alpha now holds the multiplier
    for i in range(k + 1):
        for j in range(W):
            b.cswap(rep, L.sigma[i][j], L.tau[i][j])
    for i in L.update_products(r, k):
        mul_acc(b, alpha, L.tau[i], L.sigma[i])
    for q in L.d:
        b.cx(rep, q)
    _increment(b, L.d)
    deferred.rounds[r] = {
        "inv": _measure_out(b, inv),
        "alpha": _measure_out(b, alpha),
        "delta": m_delta,
        "rep": _measure_out(b, [rep]),
        "ret": m_ret,
        "nz": _measure_out(b, [nz]),
    }


def forward(b: Builder, L: Layout, rounds: int = 70, extra: int = 1) -> Deferred:
    deferred = Deferred()
    for r in range(1, rounds + 1):
        forward_round(b, L, r, deferred, extra)
    return deferred


def _decrement(b: Builder, reg: list[int]) -> None:
    one = b.alloc(len(reg))
    b.x(one[0])
    b.sub(one, reg)
    b.x(one[0])
    b.release(one)


def _fix(b: Builder, reg: list[int], bits: list[int]) -> None:
    """Remove a deferred measurement phase: Z on each qubit whose bit was 1."""
    for q, m in zip(reg, bits):
        b.z(q, cond=m)


def _pop(b: Builder, L: Layout, ret: int, delta: list[int], r: int) -> None:
    """Undo `_push`: clear the entry holding round r, then erase the push's
    flags from the restored stack."""
    (d1, r1), (d2, r2) = L.stack
    gs = []
    for rr in (r1, r2):
        h = b.alloc(1)[0]
        _eq_const(b, rr, r, h)
        gs.append(b.and_(ret, h))
        _eq_const(b, rr, r, h)
        b.release([h])
    for g, (dd, rr) in zip(gs, L.stack):
        for i in range(W):
            b.ccx(g, delta[i], dd[i])
        for i in range(R_BITS):
            if (r >> i) & 1:
                b.cx(g, rr[i])
    g1, g2 = gs
    z1 = b.alloc(1)[0]
    b.zero_flag(r1, z1)                      # entry 1 free, as before the push
    b.unand(g1, ret, z1)
    b.x(z1)
    b.unand(g2, ret, z1)
    b.x(z1)
    b.zero_flag(r1, z1)
    b.release([z1])


def reverse_round(b: Builder, L: Layout, r: int, deferred: Deferred, extra: int = 1) -> None:
    k = cutoff(r, extra, early_degree=L.early_degree)
    m = deferred.rounds.pop(r)
    sign = L.d[-1]
    (d1, r1), (d2, r2) = L.stack
    # the case, from the state after the round
    zf = b.alloc(1)[0]
    b.zero_flag(L.d, zf)                     # [d' == 0]
    b.x(sign)
    b.x(zf)
    pos = b.and_(sign, zf)                   # d' >= 1
    b.x(zf)
    b.x(sign)
    t0 = b.alloc(1)[0]
    b.zero_flag(L.tau[0], t0)
    b.x(t0)                                  # [tau'_0 != 0]
    hs = []
    for rr in (r1, r2):
        h = b.alloc(1)[0]
        _eq_const(b, rr, r, h)
        hs.append(h)
    ret = b.alloc(1)[0]
    b.cx(hs[0], ret)
    b.cx(hs[1], ret)
    b.x(pos)
    b.x(ret)
    g = b.and_(pos, ret)                     # d' <= 0 and not a retain
    b.x(ret)
    b.x(pos)
    rep = b.and_(g, t0)
    b.x(pos)
    b.x(ret)
    b.unand(g, pos, ret)
    b.x(ret)
    b.x(pos)
    b.x(t0)
    b.zero_flag(L.tau[0], t0)
    b.release([t0])
    b.x(sign)
    b.x(zf)
    b.unand(pos, sign, zf)
    b.x(zf)
    b.x(sign)
    b.zero_flag(L.d, zf)
    b.release([zf])
    nz = b.alloc(1)[0]
    b.cx(rep, nz)
    b.cx(ret, nz)
    # Delta: 1/sigma'_0 if replace, the stack's if retain
    oi = L.open_inverse(b, L.sigma[0])
    q = oi.out
    delta = b.alloc(W)
    for i in range(W):
        b.ccx(rep, q[i], delta[i])
    oi.close()                               # releases q
    for h, (dd, _) in zip(hs, L.stack):
        for i in range(W):
            b.ccx(h, dd[i], delta[i])
    for h, (_, rr) in zip(hs, L.stack):
        _eq_const(b, rr, r, h)
        b.release([h])
    # alpha = Delta * old sigma_0 (old sigma is tau' after a replace)
    for i in range(W):
        b.cswap(rep, L.sigma[0][i], L.tau[0][i])
    alpha = b.alloc(W)
    mul_acc(b, delta, L.sigma[0], alpha)
    for i in range(W):
        b.cswap(rep, L.sigma[0][i], L.tau[0][i])
    # Undo the counter and the stack before the inverse opens, so their
    # temporaries never coexist with its intermediates (the peak). They write
    # only d, the stack and their own temporaries, and read rep, ret, Delta
    # and r, only as controls. Between here and the old place come the open
    # inverse (reads alpha, writes inv), cswap(rep, alpha, inv) and the phase
    # fixes, Z gates on inv, alpha, Delta, rep and nz: none touches d
    # or the stack, and Z on a control commutes, so the order does not matter.
    _decrement(b, L.d)
    for q_ in L.d:
        b.cx(rep, q_)
    _pop(b, L, ret, delta, r)
    # The original sign is restored and ret has no further uses. Repay its
    # deferred phase before erasing it, so it need not survive the inverse.
    _fix(b, [ret], m["ret"])
    b.unand(ret, nz, sign)                   # ret = nz and d < 0
    oi2 = L.open_inverse(b, alpha)
    inv = oi2.out
    for i in range(W):
        b.cswap(rep, alpha[i], inv[i])       # as after the forward select
    for reg, name in ((inv, "inv"), (alpha, "alpha"), (delta, "delta"),
                      ([rep], "rep"), ([nz], "nz")):
        _fix(b, reg, m[name])
    # undo the round
    for i in L.update_products(r, k):
        mul_acc(b, alpha, L.tau[i], L.sigma[i])
    for i in range(k + 1):
        for j in range(W):
            b.cswap(rep, L.sigma[i][j], L.tau[i][j])
    # erase the temporaries
    if L.inverse == "tower":
        # The open tower retains a copy of alpha and its inverse norm.
        # Correct the selected words' measurement phases from those live
        # values instead of paying 12 CSWAPs to undo the selection.
        oi2.close_selected(rep)              # releases inv
    else:
        for i in range(W):
            b.cswap(rep, alpha[i], inv[i])
        oi2.close()                          # releases inv
    unmul(b, delta, L.sigma[0], alpha)
    b.x(sign)
    b.unand(rep, nz, sign)                   # rep = nz and d >= 0
    b.x(sign)
    b.x(nz)
    b.zero_flag(delta, nz)
    b.release([nz])
    pairs = [(L.sigma[i], L.S[r - 1 - i]) for i in range(L.discrepancy_degree(r, extra) + 1)]
    unmul_sum(b, pairs, delta)
    L.tau = L.tau[1:] + [L.tau[0]]


def reverse(b: Builder, L: Layout, deferred: Deferred, rounds: int = 70, extra: int = 1) -> None:
    for r in range(rounds, 0, -1):
        reverse_round(b, L, r, deferred, extra)
