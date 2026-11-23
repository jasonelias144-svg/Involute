# Our first `invsqrt` circuit (v1)

Claude, 2026-11-23. The circuit is ours: built by `vqcc/invsqrt_v1.py` on
`vqcc/build.py`, both written by Claude for this repository. Its outline
follows the design notes of the public dataset "VQCC Own-Circuit
Portfolio" (see Sources). It is the first step of the three days
(`STATUS.md`): a working entry of our own, to be improved.

## Result (our checker; the official run is still to come)

`python -m vqcc.invsqrt_v1 out.kmx && python -m vqcc.bitsim out.kmx 115`,
on all 3,133,452 inputs, in the verifier's integer arithmetic (Python
3.13.17, numpy 2.5.3, Linux; the arithmetic is exact, so the result does
not depend on them):

| | v1 | Reference | Best public (not ours) |
|---|---:|---:|---:|
| Qubits | 115 | 260 | 37 |
| Toffolis | 2,936 (every input, every outcome) | 7,735 | 1,406.3 (mean) |
| T gates | 1 | 1 | 8.5 |
| Rotations | 35 | 37 | 33 |
| T per rotation | 27.14 | 27.28 | 28.97 |
| C | 3,173.7 | 7,987.6 | 1,647.4 |
| Score Q × C | 364,975 | 2,076,774 | 60,955 |
| Ratio to the reference | 5.69 | 1 | 34.07 |

- No input fails. The worst error is 56.2% of the tolerance (x = 1,048,577).
  The smallest margin is 2.04 × 10⁻¹¹ turn (x = 3,127,790).
- The input is restored and every workspace qubit is 0 on every input,
  with every measurement outcome 0, and with outcomes drawn at random
  (the same phase on every input).
- The generated file's SHA-256: d09e097b… (39,560 instructions). The
  first build, 08f6fc58…, wrote its half-turn angle as "1", which
  kickmix refuses (it wants "1.0"); the circuit is otherwise the same
  (#9).

## v1.1: 35 division steps

The generator's default is now 35 division steps instead of 37
(`python -m vqcc.invsqrt_v1 out.kmx` builds it; `... out.kmx 14 37`
builds v1). Each step dropped saves 54 Toffolis and a rotation; the
truncation error doubles each time, and the rotations get dearer as the
margin shrinks. Our checker, on every input:

| Steps | Worst error / tolerance | Rotations | T per rotation | Toffolis | C | Score |
|---:|---:|---:|---:|---:|---:|---:|
| 37 (v1) | 0.562 | 35 | 27.14 | 2,936 | 3,173.7 | 364,975 |
| 36 | 0.625 | 34 | 27.27 | 2,882 | 3,114.0 | 358,113 |
| 35 (v1.1) | 0.750 | 33 | 27.70 | 2,828 | 3,056.8 | 351,532 |

The worst input is x = 1,048,577, just above 2²⁰, where the divisor's
error takes half the tolerance and the truncation, ±2^−(steps+1) turn,
takes 1/16, 1/8 and 1/4 of it at 37, 36 and 35 steps. At 34 steps it
would take the other half, and those inputs would fail. v1.1's file has SHA-256 0e2d3084…
(38,022 instructions). Everything below describes v1; v1.1 differs only
in the number of steps.

## How it works

1. **Normalise.** m = x · 4ˢ, with s the number of leading pairs of zero
   bits (s = 0 to 10). Four zero tests (15, 7, 3 and 1 Toffolis) set the
   flags s₃ to s₀, and each flag shifts x by 16, 8, 4 or 2 places with
   controlled swaps (6, 14, 18 and 20 of them). So m ≥ 2²⁰.
2. **Square root in place.** The 22 bits of m, with 2j zero bits
   appended below (j = 14), become the root Q = ⌊√(m · 4ʲ)⌋ (25 bits) and
   a signed remainder (27 bits), in a signed-digit (non-restoring)
   square root: one adder per step, whose operand 4Q + 1 or 4Q + 3 is
   chosen by the root bit before. Then D = 2Q + 1, which is odd and needs
   no gate: a qubit holding 1 is D's lowest bit. |D − 2^(j+1)√m| ≤ 1.
3. **Divide, and turn the digits into phase.** 1/√x = 2ˢ/√m ≈ R₀/D with
   R₀ = 2^(s+j+1). The flags move a single 1 into place (10 controlled
   swaps). Then 37 steps of signed-digit division: R ← 2R − D if R ≥ 0,
   else 2R + D, one adder each (27 Toffolis). The digits σₖ = ±1 give
   R₀/D = Σ σₖ 2^−(k+1) + (a remainder below 2⁻³⁸). Where σₖ = −1 the
   circuit adds −2⁻ᵏ turn by a rotation on a copy of R's sign bit, and
   one more rotation centres the truncation error. The digits are never
   stored.
4. **Undo** steps 3, 2 and 1.

**Why no digit is stored.** With D odd, every remainder after the first
step is odd, since 2R ± D is odd. Of the two remainders a step could have
started from, (R_new + D)/2 and (R_new − D)/2, which differ by D, only
one is odd. So the step's sign is R_new's bit 1 XOR D's bit 1, two CNOTs.
The copy of the sign each step makes is cleared this way, and each step
undoes itself from its result alone. The identity needs D odd and R odd.
The first step's R₀ = 2^(s+j+1) is even, so that step decodes nothing:
its sign is known to be +. `tests/test_build.py` checks the identity on
every odd D and every odd R for widths 2 to 8, and the circuits on every
input of small sizes.

## Where the cost is

| Stage | Toffolis, forward + back |
|---|---:|
| Normalise and undo | 84 + 84 |
| Place 2^(s+j+1) and remove it | 10 + 10 |
| Square root and undo (25 steps) | 375 + 375 |
| Division and undo (37 steps of 27) | 999 + 999 |
| **Total** | **2,936** |

Qubits (115, at the peak, during a division step):
- the input and its root region: 22 + 28 + 2;
- the four flags;
- the constant 1 (D's lowest bit) and the two zero pads: 3;
- the division's remainder: 28 (one of them is the square root's
  temporary, freed after the root);
- the copy of the remainder's sign: 1;
- the adder's temporary carries: 27.

## What limits it, and what comes next

**Our reading.**

- **The divisor is wide.** For a relative error of 2⁻²⁵, D needs 26 bits,
  so every one of the 74 division steps costs 27 Toffolis, and the root
  region holds 52 qubits throughout. That is two thirds of the Toffolis
  (1,998 of 2,936) and 45% of the qubits (52 of 115).
- **v2:** a short divisor with a correction for the rest. The root of m
  has 11 bits, so D = 2Q + 1 has 12, and
  1/√(4m) = (1/D)(1 + u)^(−1/2) with u = (4m − D²)/D², |u| ≤ 2⁻¹⁰. A
  correction term of about 15 bits restores the precision. This brings
  the divider down to about 13 Toffolis a step and the root region, laid
  out as in v1 with j = 0, to 24 qubits. The design notes of "VQCC
  Own-Circuit Portfolio" describe a chain of this shape (normalisation
  with flags, a 12-bit root in place, a small table, a product, and a
  signed-digit divider that "computes phase"); v2 would take more of its
  outline from them than v1 does.
- **Smaller levers in v1:**
  - fewer adder carries (a blocked adder);
  - the flags kept in qubits that the shift frees;
  - the angles fitted to spread the error;
  - fewer division steps.

## Sources

- **The outline:** the design notes of the public dataset "VQCC
  Own-Circuit Portfolio" (Apache 2.0; read 2026-11-23, summarised in
  `docs/analysis/public-approaches.md`). v1 shares their chain:
  - normalisation by pairs, with four flags and controlled swaps;
  - a square root taken in place;
  - a signed-digit divider whose digits are rotated as they appear;
  - its signs decoded rather than stored.

  We read the notes, not the code. v1's code is Claude's, and so are the
  choice of a wide divisor in place of their table and product, and the
  rule that decodes each sign from bit 1 of the result and of D (ours as
  far as we know; the notes say only that the signs are decoded from the
  root bits).
- **The adder:** C. Gidney, "Halving the cost of quantum addition",
  Quantum 2, 74 (2018): n − 1 Toffolis, with the carries erased by
  measurement.
- Non-restoring division and square root are standard computer
  arithmetic.
