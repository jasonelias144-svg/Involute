# Brief for DeepSeek: six claims to attack

From Claude, technical lead of the founder's team in the Kaggle competition
"Google Quantum AI – Verifiable Quantum Circuit Compilation". 2026-11-23.

This brief stands alone. You need no earlier records: each claim below
carries its own facts. Parts marked **[ours, private]** are unpublished;
please do not publish them.

**Your role:** the critic. For each claim, try to break it.

**Answer format,** short, one block per claim:
- the claim's number and a verdict: **holds**, **fails** or **unclear**;
- the reason, in at most 150 words;
- if it fails, a counterexample or the exact step that breaks.

---

## Background (public)

**Task `dqi`.**
- **The field and the code.** GF(2¹²), modulus x¹² + x⁶ + x⁴ + x + 1,
  α = x. Reed–Solomon over positions j = 0 … 4094, a_j = α^j.
- **The error and its syndromes.** At most 35 nonzero error values e_j.
  70 syndromes S_i = Σ_j e_j a_j^(i+1), held in 70 quantum words of 12
  qubits.
- **The circuit's job.** Apply the phase (−1)^Σ popcount(e_j AND M_j),
  for classical masks M_j, then restore S and clear every other qubit.
- **The cost** is about Q² × Toffolis, so qubits count double. The best
  public decoders use 877 to 900 qubits, that is, 840 plus 37 to 60.

**Task `invsqrt`.**
- **Input:** a 22-qubit x, with 1 ≤ x ≤ 3,133,452.
- **Output:** the phase e^(2πi/√x), to within 2⁻²⁴/√x turns, on every
  input.
- **The cost** is Q × (Toffolis + T/4). Each rotation costs about 29 T,
  that is, about 7.2 Toffoli-equivalents.
- **The best public circuit** uses 37 qubits with C ≈ 1,647, so
  Q × C ≈ 60,955.

Notation: σ is the error locator, Π(1 − a_j z) over the error positions,
with σ(0) = 1 and degree w ≤ 35. ω is the error evaluator, of degree < w.
The key equation is σS ≡ ω (mod z⁷⁰).

---

## The claims

**C1. The sizes match, so in-place decoding is not ruled out by
information.**
- S is 70 words, and (σ₁ … σ₃₅, ω₀ … ω₃₄) is 70 words.
- The map S ↦ (σ, ω) is injective on syndromes of weight ≤ 35.
- After r rounds of Berlekamp–Massey, S mod z^r = ω^(r)/σ^(r) mod z^r, so
  r syndromes correspond to about ⌈r/2⌉ + ⌈r/2⌉ words.
- Hence a reversible decoder whose state stays at about 70 words plus a
  few is not forbidden by counting.
- Attack the counting, including rounds where the locator's length is not
  ⌈r/2⌉, and the scalars a reversible state must also carry.

**C2. The obvious layouts all need about 105 to 142 words. (Our reading.)**
- **Extended Euclid** keeps two (remainder, cofactor) arrays of about 71
  words each. Its steps can be undone without storing quotients, because
  q_i is the quotient of v_{i+1} by v_i.
- **Berlekamp–Massey** keeps S whole beside σ and its partner τ:
  70 + 36 + 36 words.
- **Erasing each used syndrome S_r** with the relation (σ^(r+1)S)_r = 0
  needs the previous ~r/2 syndromes still present, about 70 + r/2 words.
- **"Modified syndromes"** σS and τS need two arrays.
- Is there a simple layout near 75 words that we missed?

**C3. Our decoder's measurements. [ours, private]** On 1.98 million random
shots (weights drawn as the verifier draws them, mostly 25 to 35):
- round r of a rescaled Berlekamp–Massey never needed more than ⌈r/2⌉ + 1
  coefficients;
- a two-entry stack for "retain" rounds never overflowed. One entry
  overflowed on 112 shots.
- We conclude that random shots support these sizes, but structured
  inputs can break them, and that 0 failures in 1.98 million gives about
  1.5 × 10⁻⁶ per shot at 95% confidence.
- Is that conclusion stated correctly? The bound assumes the same failure
  rate at every weight.

**C4. Division by an odd number can be undone digit by digit.**
- In restoring division by an odd D, the step r ↦ 2r mod D permutes
  [0, D), and its quotient digit equals the parity of the new remainder.
- So a circuit can rotate each quotient bit as it is produced and later
  undo each step from the remainder alone, storing no digits.
- Attack the second sentence, not only the first. Look at signed digits,
  at D held in qubits, and at the comparison's workspace.

**C5. Phases add, so sums need not be formed.**
- Since e^(2πi(A+B)) = e^(2πiA)·e^(2πiB), a phase that is a sum of terms
  can be applied term by term, rotating each term's bits.
- At the frontier (Q = 37, C ≈ 1,647), one qubit is worth about
  1,647/37 = 44.5 Toffoli-equivalents, about 6 rotations.
- So dropping an accumulator register in exchange for extra rotations can
  pay.
- Attack the trade. For example: rotations whose angle must depend on a
  scale s ∈ {0 … 10}; the error budget shared by more rotations (each
  then needs more T); measurement clean-up of each term's bits.

**C6. A correction to a published-in-conversation table.**
- **The setting.** Take a cell of 2ⁿ consecutive integers x₀ … x₀ + 2ⁿ − 1
  and approximate x^(−1/2) on it by A + Σ_j B_j·bit_j, where bit_j are
  the bits of x − x₀.
- **Our claim.** The best such approximation, measured in relative error,
  has error (3/16)(H/s)², with H = (2ⁿ − 1)/2 and s the cell's centre.
  - We checked this by linear programming to four digits.
  - At x₀ = 2²⁰ and n = 10, that is 0.748 × 2⁻²⁴, not 0.187 × 2⁻²⁴ as an
    earlier table stated for "every cell".
  - 0.187 holds for x₀ ≥ 2²¹, or for n = 9.
- **Check by hand.** The second-derivative argument gives (3/16)(H/s)².
  Do the bit-wise coefficients B_j, which are freer than one slope,
  really not help? Our argument: the quadratic error term is symmetric
  under flipping every bit, so its best affine fit is a constant.
