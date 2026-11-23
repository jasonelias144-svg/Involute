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
| Mean Toffolis | 1,406.31 | 1,406.31 to 1,406.33 (four seeds, every 7th input) |
| Reference circuit, worst error | 2⁻²⁵·⁰⁷ at x = 2,588,411 | ratio 0.4769 (2⁻¹·⁰⁷ of 2⁻²⁴) at x = 2,588,411 |
| Reference circuit, T per rotation | 27.28 (from C = 7,987.6) | 27.280 |

The bit-parallel check covers all 3,133,452 inputs in about 8 seconds; the
official check takes about 14 minutes on Kaggle. It draws each measurement
outcome once per input, where the verifier draws 64, so it is a fast
screen and not a substitute for the official check.

## What the circuit does (measured)

- **Size:** 60,767 instructions, among them 29,974 CX, 11,881 CZ,
  5,166 Z, 3,119 SWAP, 1,470 CCX, 1,278 HMR (measure and reset), 56 Z_POW,
  42 CSWAP and 41 CCZ, with 2,271 conditioned blocks (phase fix-ups after
  measurements).
- **Toffolis:** 1,329 when every measurement gives 0 and 1,467 when every
  one gives 1; 1,406.3 on average.
- **Where the cost goes:** C = 1,406.3 Toffolis + 241.1 from T gates
  (8.5 T gates and 33 rotations at 28.97 T each, divided by 4). The
  rotations are 15% of the cost.
- **Stage 1, the leading zeros** (the first 250 or so instructions): a
  chain of two Toffolis per pair of input bits finds how many pairs of
  leading zeros x has, as in the reference circuit, with each temporary
  erased by measurement.
- **Normalisation in place:** around instruction 1,000, bits of
  m = x · 4ˢ appear in the input register, and by instruction 13,600 the
  low qubits q0, q1, q4 and q10 hold the bits of s. Our reading: s is kept
  in binary in the low bits that the shift frees, so the 22 input qubits
  hold both.
- **The phase, one bit at a time.** The 33 rotations, at angles close to
  −2⁻ᵏ half turns for k = 3 to 35, all fall between instructions 13,675
  and 17,658. The bits they act on add up to (1/√x mod ¼) − ¼ turns;
  Clifford and T gates supply the top bits. So the circuit computes about
  34 bits of 1/√x, each into a fresh qubit that is rotated and then erased
  at once by measurement. It never holds the whole result. The rotations
  come in four groups, by k mod 4.
- **Fitted angles:** six angles differ from a power of two by fitted
  amounts. The smallest margin, tolerance minus error, is 1.983 × 10⁻¹²
  turns in every range of x we looked at (x below 256, to 4,095, to 65,535,
  to 2²⁰, and above), so the angles were evidently tuned to even it out.
- **Qubits:** all 15 workspace qubits are in use (nonzero for some input)
  at the same time during 18,621 of the 60,767 instructions. No qubit can
  be saved by relabelling.

## What this means for us

**Our reading.**

- **No polish is left.** The two easy levers are spent:
  - Relabelling saves no qubit.
  - The precision trade sits close to its optimum. A ten-fold wider margin
    would save 0.56 · log₂(10) · 33 / 4 ≈ 15 of C (0.9%), and would need
    about three more bits of exact arithmetic, which costs Toffolis.
- **To beat it takes a different construction.** The yardsticks:
  - One qubit fewer (36) wins at any C below 1,693, that is, with up to
    46 more Toffoli-equivalents.
  - At 37 qubits, every 16.5 Toffolis saved is 1%.
  - The circuit spends about 41 Toffolis per output bit (1,406 for 34
    bits). A cheaper way to produce each bit, or fewer bits needing
    arithmetic, is where the room would be.
- **The tools are the lasting gain:** any `invsqrt` circuit can now be
  checked here on every input in seconds before it goes to Kaggle.

## Open questions

- How are the bits produced between instructions 1,000 and 13,600, and why
  in four groups by k mod 4? Our tracing matched no simple quantity
  (bits of x, of m, of s, or of 1/√x) in most qubits there.
- Could a lookup table on the top bits of m, erased by measurement, replace
  part of that stage within the same 15 qubits?
