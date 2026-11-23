# Paper 0: Leveraging verifiable structure in quantum circuits to find more efficient compilations with agentic AI

Khattar, Rubin, Gidney, Broughton, Low & Babbush, arXiv:2610.23832,
version 2 (2026-10-21). Google Quantum AI. CC BY 4.0. The competition's
own paper: it defines the three benchmarks, their reference circuits, the
verifiers and the scores. Read in full, main text, appendices A and B, and
references.

## What it does

- **The method.** Most of the cost of many fault-tolerant algorithms sits
  in subroutines that create no superposition internally: reversible
  classical gates, diagonal phases, and measurement-based uncomputation.
  These are **kickmix circuits**. A classical simulator runs them on basis
  inputs in time linear in the gate count, so candidate circuits can be
  tested fast, and an AI agent can search in a closed loop. The method
  was first used for elliptic-curve cryptanalysis (March 2026); the
  ecdsa.fail challenge then had more than 100 participants, most without
  a quantum background, halve the Toffoli counts with AI agents.
- **kickmix** (open source, C++20 with Python, in Qualtran): builds 2 ×
  10⁷ instructions a second and simulates 6.0 × 10¹⁰ a second on one core,
  64 to 512 shots at once in SIMD lanes. Its gate set: X, CX, CCX, SWAP;
  Z, CZ, CCZ, Z_POW, NEG; HMR (measure in the X basis and reset) and R
  (reset); classical bit operations; and per-gate or block-scoped
  classical conditions. A wrong HMR or R on a qubit holding 1 flips the
  phase at random, so the check fails with probability 1/2 per shot:
  discarding junk fails loudly.
- **The guarantee (Section II C, Eq. 3).** If the circuit fails on a
  fraction ε of inputs drawn from the algorithm's own input weights, its
  output on the corresponding superposition is within trace distance 2√ε
  of the ideal. Zero failures in N shots gives ε₊ ≈ 88.7 / N at confidence
  1 − 2⁻¹²⁸ (for example ε₊ < 0.1% at N = 102,400).
- **Fiat–Shamir.** Test inputs and measurement outcomes come from a
  SHA-256 hash of the circuit file combined with a private salt, so there
  is no hidden test set, and grinding for easy seeds does not help.
- Google committed to its best internal circuit for each benchmark by
  SHA-256 hash, and says all three can be improved further. A parallel
  study (Gu, Kemeny, Yelin & Lukin, arXiv:2610.22367) attacked the same
  problems with language models.

## Benchmark I: 1/√x (`invsqrt`)

**The problem.** From paper 3: for each pair of electrons, phase by
1/√w, w the squared distance. The benchmark uses n_p = 10 bits per
coordinate (η = 218 electrons), so w is a 22-bit input in
[1, 3(2¹⁰ − 2)²] = [1, 3,133,452]. The relative error must stay within
2⁻²⁴ on every input.

**The reference circuit** (Appendix B), in three stages:

1. **Normalise:** shift out pairs of leading zeros, so that
   w_norm = w · 2^(2s) lies in [1, 4); s is kept in unary in n_p flag
   qubits. Each shift is a controlled cyclic rotation of the even and odd
   bit lanes (CSWAPs), which leaves clean zeros without ancillas; a
   truncated loop needs n_p(n_p + 1) CSWAPs (110 at n_p = 10) plus n_p
   ANDs.
2. **First guess:** two cubic polynomials on [1, 1.5] and [1.5, 2]
   (coefficients a₀…a₃, b₀…b₃ from paper 3), reused on [2, 4) by
   rescaling the coefficients by powers of √2. A 4-entry lookup chosen by
   the top three bits (2 Toffolis), then Horner's rule evaluated in place
   on the coefficient registers (1,071 Toffolis), with 14 bits of Δx and
   17 fractional bits for the coefficients. Only one bit of Δx needs
   logic (one AND); the rest is read from w_norm directly.
3. **One Newton step**, rewritten so the unnormalised w is never needed:
   y₁ = (y₀ · 2^s) · ½(3 − w_norm · y₀²). Squaring (442 Toffolis); the
   product with w_norm (1,043); 3 − z (28); the last product (867); then
   the shift by s (300 CSWAPs). Then one Z_POW per bit of y₁ (40 bits) and
   everything is uncomputed in reverse.

Reference cost: **260 qubits, 7,735 Toffolis, 1 T gate, 37 non-Clifford
Z_POW rotations**, Toffoli-equivalent 7,988, score Q × C = 2.08 × 10⁶,
worst relative error 2.84 × 10⁻⁸ = 2⁻²⁵·⁰⁷ at x = 2,588,411. **Our
verifier run on Kaggle reproduced these numbers exactly** (2026-11-23:
260 qubits, 7,735 Toffolis, 37 rotations, worst x = 2,588,411, score
2,076,774), under the official 64 shots per input and two salts.

**Verification and score.** Every x is run 64 times (200,540,928 shots);
every shot must pass. The phase is checked in 64-bit fixed point against
exact integer arithmetic. Score S = Q × C with C = Toffolis + T/4, the
mean per shot. Clifford Z_POW angles are free; each finer rotation is
priced at 0.56 log₂(1/ϵ) + 5.3 T gates, where ϵ = π (min tol − |error|) /
n_rot splits the remaining error margin evenly across the rotations.

The paper's own suggestions: a simpler polynomial over a larger range, a
better accuracy budget for the lookup coefficients, or a single
polynomial over the whole domain.

## Benchmark II: Reed–Solomon decoding (`dqi`)

**The contract (Eq. 38).** Given the syndrome s (70 field symbols, 840
qubits) and the classical record c (4,095 × 12 = 49,140 bits), apply
(−1)^(c · bin(e(s))), restore s, and clear all workspace. Implementations
may recover the errors one at a time or **compute the required parity
directly**. Field: GF(2¹²) = F₂[α]/(α¹² + α⁶ + α⁴ + α + 1), little-endian
polynomial basis; syndromes sᵢ = Σⱼ eⱼ α^((i+1)j); the code is
[4095, 4025, 71], correcting ℓ = 35 errors.

**The reference circuit** (paper 2's explicit, synchronized EEA):

- Polynomials stored in two arrays of n + 3 registers of 12 qubits; the
  first array reuses the 70 syndrome registers. Five O(log n) degree
  pointers; 3(n + 1) + 9 = 222 synchronized EEA steps, each using unary
  iteration over the pointers.
- Field multiplication: a **63-Toffoli Karatsuba** circuit (paper 2 used a
  hand-tuned 51-Toffoli one). Inversion: an **Itoh–Tsujii** chain, 315
  Toffolis and 48 scaffold qubits.
- Chien and Forney: at each of 4,095 positions, update σ, σ′ and Ω in
  place with CNOTs and run one inversion of σ′(α⁻ⁱ): **351 Toffolis per
  position**, about 1.44 × 10⁶ in all.
- Total: **1,893 qubits and 5,725,461 Toffolis.** "Every part of this
  baseline … can be improved."

**Test distribution and score.** Error weight w drawn with probability
v_w² from the principal eigenvector of the DQI matrix; then w positions
and nonzero values uniformly. E[wt(e)] ≈ 31.05; Pr[wt(e) = 35] ≈ 2.8%.
N = 102,400 shots. Score S = R(ε₊) Q² T with R(ε) = ln 2 / −ln(½ + 2√ε),
from a success probability ½ per run. R(ε₊) = 1.02, 1.06, 1.21 and 1.94
at 10⁻⁵, 10⁻⁴, 10⁻³ and 10⁻²; no score at ε₊ ≥ 1/16. **An exact decoder
pays the same floor as one that fails on about 10⁻³ of inputs:** zero
failures in 102,400 shots still gives ε₊ ≈ 8.7 × 10⁻⁴, R ≈ 1.19. "A 1%
reduction in qubits improves the score as much as a 2% reduction in
Toffoli gates."

## Benchmark III: lookup tables and Majorana rotations (`dfthcsos`)

From paper 5, on FeMoCo-76 (N = 76, η = 113). The participant chooses
(R, B, C), the factorization (vectors u, weights w, W), the bits b_rot,
the Givens tree, the batch size J, and the `ANGLE_k` circuits. The state
preparations (Outer, Inner) and the Givens rotations are black boxes with
formula costs (the rotations at 2b − 1 Toffolis per controlled adder).
The symmetry shift (S, β₁) is fixed to the baseline's.

- **The factorization problem (Eq. 62):** minimise
  λ_eff = √(E_gap (2Λ − E_gap)) subject to a two-body Frobenius error
  below 20 mHa (and the same for the one-body residual). Λ has a one-body
  part (the Schatten 1-norm of h⁽¹⁾′) and a two-body part
  ¼ Σ (|w_B| + Σ_b |w_b|)². E_gap = E_upper − E_SOS with the fixed
  E_upper = −22,140.27335 Ha.
- **The floors** Λ > 49.0 and E_gap > 3.914898 Ha "rule out degenerate
  factorizations that shrink the normalization or the gap to game
  λ_eff". They are guards, not targets.
- **The angle oracles (Eq. 72):** Angle_k XORs the difference between
  batch k and batch k − 1 into the word registers, so one register is
  streamed through the batches and cleared on the way back. Each circuit
  may use at most 128 qubits. Every address is simulated 64 times.
- **Score:** λ_eff × T_tot × Q_tot, where T_tot counts the angle circuits
  forward and back plus the formula costs, and Q_tot is the persistent
  registers plus the largest temporary workspace among the stages, which
  run one after another and share it.
- The error check uses ε²_fro = ‖h⁽²⁾‖² − 2Σ xᵀH₂x + Σ (xᵀx′)², costing
  O(RCN⁴), so it can be computed without forming the approximate tensor.

## Outlook in the paper

Future benchmarks could score against a real error-correction
architecture, and pair circuit generators with machine-checked proofs
(Lean) to verify subroutines that kickmix cannot simulate.

## What bears on our task

**Our reading.**

- **Our verifier setup is right.** The reference `invsqrt` circuit,
  checked by our notebook on Kaggle, matches the paper to the last digit.
  The same notebook can now check our own circuits.
- **`invsqrt`: where the reference spends its 7,735 Toffolis.** The four
  multiplications (1,071 + 442 + 1,043 + 867 = 3,423) and the shifts
  (110 + 300 CSWAPs) are forward costs, about 3,900 in all; the reverse
  pass costs about the same again (7,735 in total). The qubits (260) are
  mostly wide fixed-point registers (30 bits and more).
  The reference meets 2⁻²⁵·⁰⁷ where 2⁻²⁴ is required: about one bit of
  slack, which also prices the rotations. The best public circuit uses
  37 qubits: 22 for the input and only 15 of workspace. It must work in a
  very different way; we have not yet looked inside it.
- **`dqi`: the parity, not the errors.** The contract allows computing
  (−1)^(c·bin(e)) directly. The reference spends a quarter of its
  Toffolis on 4,095 field inversions, one per position, though only about
  31 positions hold errors. Avoiding a full inversion per position, and
  cutting the 1,053 qubits of workspace, are the two obvious targets. A
  failure rate up to about 10⁻³ is free.
- **`dfthcsos`: three levers multiply** (λ_eff, Toffolis, qubits), and the
  first is a classical optimisation problem we can run on Kaggle's
  machines (Jax, as in paper 5).

## Open questions for us

- What can we learn from the parallel study (arXiv:2610.22367)? It is not
  on the competition's reading list, and it is public. To read next.
- For `invsqrt`: is the Newton step needed at all, if a better first
  guess (more polynomial pieces) reaches 2⁻²⁴ directly?
