"""Design A's stages after the locator: sigma normalised, and the evaluator
written over the syndromes. Written by Claude for Involute; each stage is
traced against the classical model (tests/test_dqi_stages.py).

- `normalise`: sigma_i <- sigma_i / sigma_0 for i >= 1, with sigma_0 itself
  kept as the scale (so the map stays reversible). Per word, y = c sigma_i
  then sigma_i ^= sigma_0 y, which clears it, with c = 1/sigma_0 held open:
  two products a word and one inverse, about 3,300 Toffolis.
- `omega`: S_(i+1) <- S_(i+1) + sum_(j=1..i) s_j S_(i+1-j) for i = 69 down
  to 0, with s the normalised sigma (s_0 = 1). Top down, every syndrome read
  is still the original. On a correct decode the first 35 words then hold
  omega_0..omega_34 and the last 35 are zero (the key equation). 1,820
  products, about 80,000 Toffolis. Design A passes only S[:35], the words
  the scan reads: 595 products, and the last 35 syndromes stay as they
  are. (Zeroing them freed room for a half-degree Euclid that design A
  dropped; since then nothing used it, 2026-11-30.)
Each has an exact reverse.
"""
from __future__ import annotations

from vqcc.build import Builder
from vqcc.gf_circuits import OpenInverse, mul_acc

W = 12


def normalise(b: Builder, sigma: list[list[int]], open_inverse=OpenInverse) -> list[list[int]]:
    """Return the new sigma register list (sigma_0 unchanged as the scale).
    `open_inverse` is the inverse gadget: `OpenInverse` (Itoh-Tsujii) or
    `gf_tower.TowerInverse`, which share an interface."""
    c = b.alloc(W)
    oi = open_inverse(b, sigma[0], c)
    out = [sigma[0]]
    for reg in sigma[1:]:
        y = b.alloc(W)
        mul_acc(b, c, reg, y)
        mul_acc(b, sigma[0], y, reg)        # reg ^= sigma_0 * c * reg = reg: now 0
        b.release(reg)
        out.append(y)
    oi.close()
    b.release(c)
    return out


def unnormalise(b: Builder, sigma: list[list[int]], open_inverse=OpenInverse) -> list[list[int]]:
    c = b.alloc(W)
    oi = open_inverse(b, sigma[0], c)
    out = [sigma[0]]
    for reg in sigma[1:]:
        x = b.alloc(W)
        mul_acc(b, sigma[0], reg, x)        # x = sigma_0 * s_i = sigma_i
        mul_acc(b, c, x, reg)               # reg ^= c * sigma_i = s_i: now 0
        b.release(reg)
        out.append(x)
    oi.close()
    b.release(c)
    return out


def omega(b: Builder, s: list[list[int]], S: list[list[int]], top: int = 35) -> None:
    """S <- (omega_0..omega_34, 0, .., 0) in place, s normalised (s_0 = 1)."""
    for i in range(len(S) - 1, -1, -1):
        for j in range(1, min(i, top) + 1):
            mul_acc(b, s[j], S[i - j], S[i])


def unomega(b: Builder, s: list[list[int]], S: list[list[int]], top: int = 35) -> None:
    for i in range(len(S)):
        for j in range(min(i, top), 0, -1):
            mul_acc(b, s[j], S[i - j], S[i])
