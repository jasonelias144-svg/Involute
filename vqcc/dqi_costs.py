"""A cost model of `dqi` decoder designs, before any circuit is written.
Written by Claude for Involute.

Score: R * Q^2 * T (R about 1.191 with no failures), against the
reference's 1,893 qubits and 5,725,108 Toffolis (2.444e13).

Design A follows the ideas of arXiv:2610.22367 (Supplementary Information
I.1), with our own choices and prices; no code from that work was used:
- the locator sigma by the rescaled Berlekamp-Massey (`vqcc/dqi_bm.py`),
  sigma and its template tau in their own registers of 36 words, each round
  over the coefficient range k_r = min(ceil(r/2) + extra, 35);
- sigma normalised (sigma_0 = 1), then the evaluator in place: the 70
  syndrome words become omega_0..omega_34 and 35 zero words;
- Psi = 1/sigma' at the roots, from an extended Euclid on the half-degree
  pair (E, O), sigma = E^2 + z O^2, kept in the zero words;
- a scan of the 4,024 positions the mask does not cancel: an 11-Toffoli zero
  test of sigma(beta) and 12 products for the phase bit;
- everything undone in reverse.

Prices (Toffolis):
- M, a product c ^= a * b in GF(2^12): one temporary AND per bilinear
  product, erased by measurement; about 45 with a CRT-based bilinear formula
  (54 by three levels of Karatsuba, 144 schoolbook);
- an inverse by Itoh-Tsujii, a^(2^12 - 2): five products (squarings are
  linear); its intermediates erased by measurement while their factors live;
- a zero test of 12 bits: 11; a controlled swap: one per bit.
Where an erasure would need a later phase fix-up we do not yet have, the
model pays for running the computation backwards (`undo_inverses`).
"""
from __future__ import annotations

from dataclasses import dataclass, field

REFERENCE_COST = 2.444e13
R_NO_FAILURES = 1.1913
WORD = 12
SYNDROME_WORDS = 70
POSITIONS_SCANNED = 4024


def cutoffs(extra: int) -> list[int]:
    """k_r, r = 1 .. 70: the highest coefficient index round r touches."""
    return [min((r + 1) // 2 + extra, 35) for r in range(1, 71)]


@dataclass
class DesignA:
    mult: int = 45              # M: Toffolis per GF(2^12) product
    extra: int = 1              # cutoffs ceil(r/2) + extra
    stack: int = 2              # discrepancy stack entries (19 qubits each)
    undo_inverses: bool = True  # pay inverses again to erase them
    zero_test: int = 11
    counter: int = 20           # the signed counter d, per round
    stages: dict = field(default_factory=dict)

    @property
    def inverse(self) -> int:
        return 5 * self.mult

    def bm_forward(self) -> int:
        M, I, t = self.mult, self.inverse, 0
        for r, k in enumerate(cutoffs(self.extra), start=1):
            disc = (min(k, r - 1) + 1) * M          # Delta = sum sigma_i S_(r-i)
            t += disc + M + I * (2 if self.undo_inverses else 1)  # alpha, alpha^-1
            t += self.zero_test + 2 + WORD          # flags, select alpha or 1/alpha
            t += WORD * (k + 1) + (k + 1) * M       # swap sigma/tau~, multiply-add
            t += self.counter + WORD * self.stack + 2
        return t

    def bm_reverse(self) -> int:
        M, I, t = self.mult, self.inverse, 0
        for r, k in enumerate(cutoffs(self.extra), start=1):
            t += self.zero_test + 6 * self.stack    # replace? retain (stack round = r)?
            t += I * (4 if self.undo_inverses else 2)  # Delta = 1/sigma_0', 1/alpha
            t += 3 * WORD + M                       # selects; alpha = Delta * old sigma_0
            t += (k + 1) * M + WORD * (k + 1)       # undo the multiply-add and the swap
            t += self.counter + WORD * self.stack + 2
        return t

    def normalise(self) -> int:
        return 2 * (self.inverse + 36 * 2 * self.mult)       # there and back

    def omega(self) -> int:
        products = sum(min(i, 35) for i in range(SYNDROME_WORDS))   # 1,820
        return 2 * products * self.mult

    def psi(self) -> int:
        # 17 elimination blocks on degree-17 operands, each an inverse of the
        # leading coefficient and about 54 products (both remainders and
        # cofactors), with a swap; there and back
        block = self.inverse + 54 * self.mult + WORD * 54
        return 2 * 17 * block

    def scan(self) -> int:
        return POSITIONS_SCANNED * (self.zero_test + WORD)

    def toffolis(self) -> int:
        self.stages = {"bm_forward": self.bm_forward(), "bm_reverse": self.bm_reverse(),
                       "normalise": self.normalise(), "omega": self.omega(),
                       "psi": self.psi(), "scan": self.scan()}
        return sum(self.stages.values())

    def qubits(self) -> int:
        regs = SYNDROME_WORDS * WORD + 2 * 36 * WORD     # S, sigma, tau
        temps = 3 * WORD + 4 * WORD + 8 + 3 + 19 * self.stack + 1
        return regs + temps

    def ratio(self, r: float = R_NO_FAILURES) -> float:
        return REFERENCE_COST / (r * self.qubits() ** 2 * self.toffolis())
