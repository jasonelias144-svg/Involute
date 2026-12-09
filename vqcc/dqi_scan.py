"""Design A0's scan: the phase from the error values, one position at a
time. Written by Claude for Involute; traced against the classical model
(tests/test_dqi_scan.py).

The input state is what `dqi_stages` leaves:
- the normalised locator s_1 .. s_35 (s_0 = 1 is not stored);
- the evaluator omega_0 .. omega_34, each a 12-qubit word, bit i the
  coefficient of x^i;
- the classical masks M_0 .. M_4094.

At position j, beta = alpha^-j is a root of s exactly when j is an error
position. Then Forney gives e_j = omega(beta) / s'(beta).

**Rotated words (Chien's search).** The words are kept rotated:
r_k = s_k beta^k and w_k = omega_k beta^k. Moving to the next position
multiplies r_k and w_k by alpha^-k: k steps of x^-1, each three CNOTs and
a relabelling of the wires. With CNOTs only, three sums are formed in place:
- A = r_1 + ... + r_35 (so s(beta) = 1 + A), in r_2;
- D = r_1 + r_3 + ... + r_35 = beta s'(beta), in r_1;
- Omega = w_0 + ... + w_34 = omega(beta), in w_0.

**Then, at each position:**
1. f = [s(beta) = 0] = [A = 1], by a chain of 11 ANDs kept open.
2. D's inverse, kept open (`OpenInverse` without an output). Its last
   intermediate B = D^(2^11 - 1) has B^2 = 1/D. 220 Toffolis.
3. G = f AND Omega, bit by bit: 12 Toffolis. So G = Omega at a root and 0
   elsewhere.
4. The phase. At a root, e_j = Omega / s'(beta) = beta G B^2. The parity of
   M_j AND e_j is then sum over (a, b) of G_a B_b h_(a + 2b), with
   h_n = parity(M_j AND beta x^n).
   - That is a bilinear form in G and B, with classical coefficients.
   - 34 scratch bits h_n are set from M_j's bits: BIT_STORE0, then
     BIT_INVERT conditioned on each mask bit that counts.
   - The form is applied as 144 CZs conditioned on them. No Toffolis.
   - This is the construction of kickmix's own `gf2_phase_by_product`,
     with the scale beta and the square folded into the coefficients.
5. The clean-up:
   - G is erased by measurement, with CZ fix-ups on f and Omega.
   - Omega is unsummed.
   - The inverse is closed, with no Toffolis.
   - D is unsummed.
   - The chain is erased by measurement.
   - A is unsummed.

**Per position: 243 Toffolis.** After the last position, one more move
brings every word back to beta = 1, since alpha^(-4095 k) = 1. SWAPs then
undo the relabelling.

**Workspace:** at most 83 qubits and 34 scratch bits.
- The chain holds 11 qubits throughout.
- The open inverse peaks at 61 while it is built and holds 60 after.
- G adds 12 once the inverse is built: 11 + 60 + 12 = 83.

The measurement bits of each position are recycled.
"""
from __future__ import annotations

from functools import lru_cache

from vqcc.build import Builder
from vqcc.dqi_model import GF
from vqcc.gf_circuits import OpenInverse, linear_in_place

W = 12
POSITIONS = 4095
XINV_TAPS = (6, 4, 1)   # x^-1 = x^11 + x^5 + x^3 + 1: bit 0 feeds bits 6, 4, 1 before the shift
H_BITS = 34             # h_n for n = a + 2b, 0 <= a, b <= 11


@lru_cache(maxsize=1)
def _gf() -> GF:
    return GF()


def times_xinv(b: Builder, reg: list[int]) -> list[int]:
    """reg <- x^-1 * reg in place: three CNOTs and a relabelling. Returns
    the word's wires in their new order (bit i first)."""
    for t in XINV_TAPS:
        b.cx(reg[0], reg[t])
    return reg[1:] + reg[:1]


@lru_cache(maxsize=None)
def _matrix_cnots(n: int) -> int:
    """CNOTs `linear_in_place` spends on multiplication by alpha^-n."""
    probe = Builder()
    linear_in_place(probe, _cols(n), list(range(W)))
    return len(probe.lines)


@lru_cache(maxsize=None)
def _cols(n: int) -> list[int]:
    gf = _gf()
    c = int(gf.antilog[(-n) % gf.order])
    return [gf.mul(c, 1 << i) for i in range(W)]


def advance(b: Builder, reg: list[int], n: int) -> list[int]:
    """reg <- alpha^-n * reg in place, by n steps of x^-1 or by one
    elimination circuit, whichever has fewer CNOTs. Returns the new wire
    order."""
    n %= _gf().order
    if n == 0:
        return reg
    if 3 * n <= _matrix_cnots(n):
        for _ in range(n):
            reg = times_xinv(b, reg)
        return reg
    linear_in_place(b, _cols(n), reg)
    return reg


def _xor_into(b: Builder, src: list[int], dst: list[int]) -> None:
    for i in range(W):
        b.cx(src[i], dst[i])


def _restore_order(b: Builder, cur: list[int], orig: list[int]) -> None:
    """Move bit i of a word from wire cur[i] to wire orig[i], by SWAPs."""
    cur = list(cur)
    assert sorted(cur) == sorted(orig)
    for i in range(W):
        if cur[i] != orig[i]:
            p = cur.index(orig[i])          # wire orig[i] holds bit p now
            b.swap(cur[i], orig[i])
            cur[p], cur[i] = cur[i], orig[i]


def position(b: Builder, j: int, r: list[list[int] | None], w: list[list[int]],
             mask: list[int], h: list[int]) -> None:
    """The phase of position j, with r[k] = s_k beta^k (k = 1..35, r[0]
    unused) and w[k] = omega_k beta^k (k = 0..34) for beta = alpha^-j.
    Every word ends as it began."""
    gf = _gf()
    log, b.bit_log = b.bit_log, []
    odd = list(range(3, len(r), 2))
    rest = [k for k in range(1, len(r)) if k != 2]
    # A = r_1 + ... + r_35 in r_2 (it reads r_1 before D changes it)
    for k in rest:
        _xor_into(b, r[k], r[2])
    # D = r_1 + r_3 + ... + r_35 in r_1
    for k in odd:
        _xor_into(b, r[k], r[1])
    # 1. f = [A = 1]: z = (A_0, not A_1, .., not A_11), chain of ANDs
    A = r[2]
    for q in A[1:]:
        b.x(q)
    chain = [b.and_(A[0], A[1])]
    for q in A[2:]:
        chain.append(b.and_(chain[-1], q))
    f = chain[-1]
    # 2. D's inverse, open
    inv = OpenInverse(b, r[1], None)
    B = inv.last
    # 3. Omega in w_0, G = f AND Omega
    for k in range(1, len(w)):
        _xor_into(b, w[k], w[0])
    G = [b.and_(f, q) for q in w[0]]
    # 4. the phase: h_n = parity(M_j AND beta x^n), then CZ(G_a, B_b) if h_(a+2b)
    for n in range(H_BITS):
        v = int(gf.antilog[(n - j) % gf.order])
        b.bit_store0(h[n])
        for t in range(W):
            if (v >> t) & 1:
                b.bit_invert(h[n], cond=mask[t])
    for a in range(W):
        for c in range(W):
            b.cz(G[a], B[c], cond=h[a + 2 * c])
    # 5. undo, in reverse
    for t, q in zip(G, w[0]):
        m = b.hmr(t)
        b.cz(f, q, cond=m)
    b.release(G)
    for k in range(1, len(w)):
        _xor_into(b, w[k], w[0])
    inv.close()
    for k in odd:
        _xor_into(b, r[k], r[1])
    for i in range(len(chain) - 1, 0, -1):
        m = b.hmr(chain[i])
        b.cz(chain[i - 1], A[i + 1], cond=m)
    m = b.hmr(chain[0])
    b.cz(A[0], A[1], cond=m)
    b.release(chain)
    for q in A[1:]:
        b.x(q)
    for k in rest:
        _xor_into(b, r[k], r[2])
    b.release_bits(b.bit_log)
    b.bit_log = log


def _copy(b: Builder, src: list[int]) -> list[int]:
    out = b.alloc(len(src))
    for x, y in zip(src, out):
        b.cx(x, y)
    return out


def _uncopy(b: Builder, src: list[int], out: list[int]) -> None:
    for x, y in zip(src, out):
        b.cx(x, y)
    b.release(out)


def position_tower(b: Builder, j: int, r: list[list[int] | None], w: list[list[int]],
                   mask: list[int], h: list[int], inv8: str = "cube", k15: bool = False) -> None:
    """As `position`, with D's inverse through the tower GF(8) < GF(64) <
    GF(2^12) (`vqcc.gf_tower`): 92 Toffolis instead of 243.

    - D^-1 = conj(D) / N(D), with conj(D) = D^64 and N(D) = D^65 in GF(64).
    - N^-1 = N^8 / N2, with N2 = N^9 in GF(8), and N2^-1 = (N2^3)^2.
    - g = f AND N2^-1 (3 bits), W = N^8 g = f N^-1, Y = Omega W.
    - inv8="formula" (method "tower3"): N2^-1 in three products by
      `gf_tower.inv_l`, Gemini's explicit GF(8) inverter, in place of
      (N2^3)^2: 89 Toffolis a position.
    - k15=True as well (method "tower15"): the K-products of N(D) and of Y'
      in fifteen products each (`gf_tower.k15`) instead of eighteen: 80.

    At a root, e = Omega / s'(beta) = beta Omega D^-1 = beta Y D^64.
    Everywhere else Y = 0.

    The mask's parity is Tr(gamma_M e) for the linear functional's dual
    element gamma_M. A trace is unchanged by Frobenius, so
    Tr(gamma_M beta Y D^64) = Tr((gamma_M beta)^64 Y^64 D). The circuit
    forms Y' = Y^64 directly (`gf_tower.y_map`), so the parity is
    sum over (a, c) of Y'_a D_c h_(a+c), with
    h_n = Tr((gamma_M beta)^64 x^n) = parity(M_j AND beta x^(64 n)),
    n = 0 .. 22."""
    from vqcc import gf_tower as gt
    gf = _gf()
    log, b.bit_log = b.bit_log, []
    odd = list(range(3, len(r), 2))
    rest = [k for k in range(1, len(r)) if k != 2]
    for k in rest:
        _xor_into(b, r[k], r[2])
    for k in odd:
        _xor_into(b, r[k], r[1])
    A, D = r[2], r[1]
    for q in A[1:]:
        b.x(q)
    chain = [b.and_(A[0], A[1])]
    for q in A[2:]:
        chain.append(b.and_(chain[-1], q))
    f = chain[-1]
    NF, NK, CL, CM, YM = gt.norm_f(k15), gt.norm_k(), gt.cube_l(), gt.conj_mul(), gt.y_map(k15)
    Dc = _copy(b, D)
    Nr = b.alloc(6)
    NF.acc(b, D, Dc, Nr)                     # N = D conj(D), in GF(64)
    Nc = _copy(b, Nr)
    N2 = b.alloc(3)
    NK.acc(b, Nr, Nc, N2)                    # N2 = N^9, in GF(8)
    N2c = _copy(b, N2)
    C3 = b.alloc(3)
    if inv8 == "formula":
        IL = gt.inv_l()
        IL.acc(b, N2c, N2, C3)               # N2^-1, three products
    else:
        CL.acc(b, N2c, N2, C3)               # N2^3
        linear_in_place(b, gt.sq3_cols(), C3)    # (N2^3)^2 = N2^-1
    g = [b.and_(f, q) for q in C3]           # f N2^-1
    Wr = b.alloc(6)
    CM.acc(b, Nr, g, Wr)                     # W = N^8 f N2^-1 = f N^-1
    for k in range(1, len(w)):
        _xor_into(b, w[k], w[0])             # Omega
    Y = b.alloc(12)
    YM.acc(b, w[0], Wr, Y)                   # Y' = (Omega W)^64
    for n in range(23):
        v = int(gf.antilog[(64 * n - j) % gf.order])
        b.bit_store0(h[n])
        for t in range(W):
            if (v >> t) & 1:
                b.bit_invert(h[n], cond=mask[t])
    for a in range(W):
        for c in range(W):
            b.cz(Y[a], D[c], cond=h[a + c])
    YM.erase(b, w[0], Wr, Y)
    for k in range(1, len(w)):
        _xor_into(b, w[k], w[0])
    CM.erase(b, Nr, g, Wr)
    for t, q in zip(g, C3):
        b.unand(t, f, q)
    if inv8 == "formula":
        IL.erase(b, N2c, N2, C3)
    else:
        linear_in_place(b, gt.sq3_inv_cols(), C3)
        CL.erase(b, N2c, N2, C3)
    _uncopy(b, N2, N2c)
    NK.erase(b, Nr, Nc, N2)
    _uncopy(b, Nr, Nc)
    NF.erase(b, D, Dc, Nr)
    _uncopy(b, D, Dc)
    for i in range(len(chain) - 1, 0, -1):
        m = b.hmr(chain[i])
        b.cz(chain[i - 1], A[i + 1], cond=m)
    m = b.hmr(chain[0])
    b.cz(A[0], A[1], cond=m)
    b.release(chain)
    for q in A[1:]:
        b.x(q)
    for k in odd:
        _xor_into(b, r[k], r[1])
    for k in rest:
        _xor_into(b, r[k], r[2])
    b.release_bits(b.bit_log)
    b.bit_log = log


def scan(b: Builder, s: list[list[int]], omega: list[list[int]], masks: dict[int, list[int]],
         positions=None, method: str = "itoh-tsujii") -> None:
    """Apply (-1)^(popcount(M_j AND e_j)) for each position j in
    `positions` (default: all 4095, in order). s holds s_1..s_35, omega
    holds omega_0..omega_34, and masks[j] holds M_j's 12 bits. The words
    end as they began, on the same wires."""
    positions = range(POSITIONS) if positions is None else sorted(set(positions))
    r: list[list[int] | None] = [None] + [list(x) for x in s]
    w = [list(x) for x in omega]
    h = [b.bit() for _ in range(H_BITS)]
    at = 0
    for j in positions:
        for k in range(1, len(r)):
            r[k] = advance(b, r[k], k * (j - at))
        for k in range(len(w)):
            w[k] = advance(b, w[k], k * (j - at))
        at = j
        if method in ("tower", "tower3", "tower15", "tower42"):
            position_tower(b, j, r, w, masks[j], h, inv8="cube" if method == "tower" else "formula",
                           k15=method in ("tower15", "tower42"))
        else:
            position(b, j, r, w, masks[j], h)
    for k in range(1, len(r)):
        r[k] = advance(b, r[k], k * (POSITIONS - at))
        _restore_order(b, r[k], s[k - 1])
    for k in range(len(w)):
        w[k] = advance(b, w[k], k * (POSITIONS - at))
        _restore_order(b, w[k], omega[k])
    b.release_bits(h)
