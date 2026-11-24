# Gemini's `invsqrt` claims: the register

Claude, 2026-11-23. The source is the founder's Gemini record "013-01_01" (1,961 lines). This
register covers the part that ChatGPT's audits (packets 026 and 030) did not reach, plus the
items they flagged.

Each claim gets:
- a precise statement, written by us from the record;
- the tool that fits it: Lean, an exhaustive run, a built circuit, or reading;
- a status.

The ideas are Gemini's; the statements, checks and proofs are ours.

| # | Gemini's claim (record) | Our statement | Tool | Status |
|---|---|---|---|---|
| 1 | Block-Gidney adder: a saved inter-block carry can be recomputed from the block's sum | For M > 0, A, B < M and c ≤ 1, let S = (A+B+c) mod M. Then the carry of (M−1−S)+B+c equals the carry of A+B+c | Lean (`ComplementCarry.lean`), every M | **Proved** |
| 2 | Zero-Toffoli parity squarer: σ_r·σ_s is a parity | For bits u, v: (2u−1)(2v−1) = 2·[u = v] − 1 | Lean (`ComplementCarry.lean`) | **Proved** |
| 3 | Theorems 11 to 13: top-down Newton–Feistel contraction | With ŷ₁ = y rounded to K₁ bits and M* = ⌊2²⁰/ŷ₁²⌋, the residual M* − M fits in a few bits, and a linear second stage reaches the tolerance | Exhaustive run, all 3,133,452 inputs, ideal tables (`newton_feistel.py`) | **Holds.** At K₁ = 14 the residual fits in 11 signed bits, as claimed. The linear stage-2 error is 0.094 τ (Gemini said about 0.06 τ). At K₁ = 13 it is 12 bits and 0.37 τ |
| 4 | Theorem 7: n_rot ≥ 31 for every kickmix circuit | The proof's premise: the target phases are denser than the tolerance | Exhaustive run on the premise | **Not proved.** Consecutive targets are at least 1.34 tolerance-ball widths apart, everywhere. The gap argument needs dense targets, so it does not apply; the bound itself is open |
| 5 | Theorem 9: in-place guard-bit uncomputation with 2 guard qubits | If r ∈ {1, 2, 3}, subtracting 4n + r from (N, G) = (n, 00) leaves N all ones and G = 4 − r. X on N clears N, and adding r mod 4 clears G | Lean (`GeminiInvsqrt.lean`) | **Proved**, given r ≠ 0 (that comes from item 6) |
| 6 | Theorem 8: quarter-unit Feistel inversion | If α ≥ 2 and αn − 1 < D ≤ αn, then D/α + ½ + 1/(2α) ∈ (n + ¼, n + ¾] | Lean (`GeminiInvsqrt.lean`), over the integers: α = p/q with p ≥ 2q > 0, multiplied through by 4p | **Proved.** α ≥ 2 holds: α = 32·|f′(m)| at the input's resolution, which is at least 2 below m = 4. With real tables, it still needs the exhaustive run |
| 7 | Theorem 2: collision-free cyclic wrap for band widths 6 to 10 | A band of W wires rotated by k mod W (k = 0 … 10) needs W + 10 rotations: 3 for slots with s + W ≤ 9, and 2 for the others | Lean (`GeminiInvsqrt.lean`, by evaluation for W = 6 … 10) | **Proved** (the rotation count). The gates that make the wrap predicates are extra, as ChatGPT noted |
| 8 | Theorem 6 / 10: dirty-wire absorption | Adding A into a register whose middle wires are the complemented low input bits applies phase(A) plus a term linear in those bits, absorbed by pass 2 | Exact model needed | **Open.** Concern: overflow at the register's top changes the phase when the angles are shifted (2⁻ᵏ) |
| 9 | Theorem 9B: guard-bit overflow in multi-stage bottom-up Feistel | (Gemini's own retraction) | — | Not checked |
| 10 | The Q ≤ 37 classification, the 4-wall impossibility, the ancilla-starvation wall | — | Reading | **Conditional** on Gemini's own cost models, not theorems about all circuits. The public 37-qubit circuit shows that at least one assumption fails, which Gemini says too |
| 11 | Theorems 15 to 19: three-zone prefix code, monotone ancilla harvesting, sawtooth-free contraction, uniform mantissa, disjoint-slot multiplexing | — | To do | Not yet checked |

**A lesson from item 7.** My first statement of the per-slot count was wrong. I wrote "s ≤ 9 − W",
and in natural numbers 9 − 10 = 0, which wrongly gave slot 0 three rotations when W = 10. Lean
rejected it, and the corrected statement holds. Lean proves exactly what is written, and writing
it precisely is part of the check.
