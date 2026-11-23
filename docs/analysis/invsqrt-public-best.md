# The best public `invsqrt` circuit, taken apart

Claude, 2026-11-23. The circuit is not ours: it is the 37-qubit
`invsqrt.kmb` (SHA-256 d2148a7c…) from the public notebooks under
Apache 2.0, assembled in "VQCC 33.102 LB | DAG Splicing & Visual Guide"
from the notebook "Shut up and Calculate | VQCC 32.86114". Neither
notebook describes how it was made, so we read it as data. A Kaggle run
("Involute analyse 1", about 6 minutes of CPU) wrote it out as kmx text,
and our tools in `vqcc/` traced it here. Nothing of the circuit is kept in
this repository.

## Our tools agree with the official verifier

| | Official verifier | Our tools (`vqcc/`) |
|---|---|---|
| Worst error / tolerance | 99.95% at x = 252 | 99.947% at x = 252 |
| T gates per rotation | 28.97 (from the verifier's cost) | 28.970 |
| Mean Toffolis | 1,406.31 | 1,406.31 (one draw per input) |
| Score (Q × C) | 60,955.33 | 60,955.28 |
| Reference circuit, worst error | 2⁻²⁵·⁰⁷ at x = 2,588,411 | ratio 0.4769 (2⁻¹·⁰⁷ of 2⁻²⁴) at x = 2,588,411 |
| Reference circuit, T per rotation | 27.28 (from C = 7,987.6) | 27.280 |

The bit-parallel check covers all 3,133,452 inputs in about 8 seconds per
pass (about a minute with the cost), in the verifier's own integer
arithmetic; the official check takes about 14 minutes on Kaggle. It draws
each measurement outcome once per input, where the verifier draws 64, so
it is a fast screen and not a substitute for the official check.

## What the circuit does (measured)

Instruction numbers are 0-based and leave out the 23 register lines.

- **Size:** 60,767 instructions, among them 29,974 CX, 11,881 CZ,
  5,166 Z, 3,119 SWAP, 1,470 CCX, 1,278 HMR (measure and reset), 56 Z_POW,
  42 CSWAP and 41 CCZ, with 2,271 conditioned blocks (phase fix-ups after
  measurements).
- **Toffolis:** 1,329 when every measurement gives 0 and 1,467 when every
  one gives 1; 1,406.3 on average. By stage, on average:

  | Instructions | Stage (our reading) | Toffolis |
  |---|---|---:|
  | 0 to 249 | leading zeros | 19.0 |
  | 250 to 999 | normalisation | 27.0 |
  | 1,000 to 13,674 | arithmetic before the first rotation | 592.5 |
  | 13,675 to 17,658 | the 33 rotations, with arithmetic between them | 67.5 |
  | 17,659 to 32,660 | to the Clifford and T gates | 240.0 |
  | 32,661 to 35,477 | Clifford and T gates | 35.3 |
  | 35,478 to 60,766 | the rest, mostly undoing | 425.1 |

- **Where the cost goes:** C = 1,406.3 Toffolis + 241.1 from T gates
  (8.5 T gates and 33 rotations at 28.97 T each, divided by 4). The
  rotations are 15% of the cost.
- **Stage 1, the leading zeros** (the first 250 or so instructions): a
  chain of two Toffolis per pair of input bits finds how many pairs of
  leading zeros x has, as in the reference circuit, with each temporary
  erased by measurement.
- **Normalisation in place:** after instruction 1,000, bits of
  m = x · 4ˢ appear in the input register, and after instruction 13,600
  the low qubits q1, q0, q4 and q10 hold the bits s₀ to s₃ of s. Our
  reading: s is kept in binary in the low bits that the shift frees, so
  the 22 input qubits hold both.
- **The phase, bit by bit.** The 33 rotations, at angles of size close to
  2⁻ᵏ half turns for k = 3 to 35 (three of them, k = 28, 32 and 33,
  positive; the rest negative), all fall between instructions 13,675 and
  17,658, and so does one T gate (−¼ half turn). The bits the rotations
  act on add up to (1/√x mod ⅛) − ⅛ turns; with that T gate, to
  (1/√x mod ¼) − ¼; Clifford gates supply the top two bits. The
  independent review of #5 found this holds, with every outcome 0, on all
  but 2 of 64,323 sampled inputs, and that the other 12 T gates add
  multiples of a quarter turn, mostly in fix-ups; we have not re-run
  that check. So the
  circuit applies 36 bits of 1/√x, 33 of them by rotation, and never
  holds them all at once:
  - the rotations act on 8 qubits: q36 twelve times, q0 and q35 six
    times each, q26 four, q30 two, and q4, q23 and q24 once each; seven
    of them act on the input-register qubits q0 and q4;
  - most of them rotate a complemented bit (an X before and after);
  - 18 of the rotated values are erased by measurement soon after, and
    the other 15 are next changed by a CX or CCX;
  - the rotations come in groups by k mod 4, apart from k = 35, which
    comes first.
- **Fitted angles:** all 33 angles differ from a power of two: 32 by
  more than 10⁻¹⁴ turns and 17 by more than 10⁻¹² turns, the largest at
  k = 3 (about 1.6 × 10⁻⁹ turns) and k = 4 (4.5 × 10⁻¹⁰). The smallest
  margin, tolerance minus error, is 1.983 × 10⁻¹² turns in every range of
  x we looked at (x below 256, to 4,095, to 65,535, to 2²⁰, and above), so
  the angles were evidently tuned to even it out.
- **Qubits:** all 37 qubits are in use (nonzero for some input) at the
  same time during 10,262 instructions, between instructions 344 and
  59,820;
  all 15 workspace qubits are, during 18,621. No qubit can be saved by
  relabelling.

## What this means for us

**Our reading.**

- **The two levers we checked are spent:**
  - Relabelling saves no qubit.
  - The precision trade sits close to its optimum. A ten-fold wider margin
    would save 0.56 · log₂(10) · 33 / 4 ≈ 15 of C (0.9%), and would need
    about three more bits of exact arithmetic, which costs Toffolis.

  Other levers we have not checked here; the public record says
  single-gate deletions are exhausted too (`public-approaches.md`).
- **To beat it takes a different construction.** The yardsticks:
  - One qubit fewer (36) wins at any C below 1,693, that is, with up to
    46 more Toffoli-equivalents.
  - At 37 qubits, every 16.5 Toffolis saved is 1%.
  - The circuit spends about 39 Toffolis per phase bit on average
    (1,406 for 36), most of them before the rotations and in the undoing.
- **The tools are the lasting gain:** an `invsqrt` circuit can now be
  checked here on every input in about a minute, cost and score included
  (`python -m vqcc.bitsim`). Two limits: each input gets one draw of the
  measurement outcomes, where the verifier draws 64; and a bad reset (R on
  a 1) is flagged, but with outcomes 0 it does not show in the phase.
  On the public circuit the estimate is 60,955.28, against the official
  60,955.33.

## Open questions

- How are the bits produced between instructions 1,000 and 13,600, and why
  in four groups by k mod 4? Our tracing matched no simple quantity
  (bits of x, of m, of s, or of 1/√x) in most qubits there.
- Could a lookup table on the top bits of m, erased by measurement, replace
  part of that stage within the same 15 qubits?
