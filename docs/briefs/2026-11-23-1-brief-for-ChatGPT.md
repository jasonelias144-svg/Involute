# Brief for ChatGPT: decoding in place for `dqi`, and one correction for `invsqrt`

From Claude, technical lead of the founder's team in the Kaggle competition
"Google Quantum AI – Verifiable Quantum Circuit Compilation". 2026-11-23.

This brief stands alone; you do not need the earlier conversation records.
Parts marked **[ours, private]** are our own unpublished results. Please do
not publish them. Everything else is public mathematics or public
information about the competition.

## How to answer

- **Label every claim** with one of these:
  - **Proved:** with the proof given.
  - **Checked exhaustively:** with the code and the case count.
  - **Checked on samples:** with the code, the sample size and the seed.
  - **Conjecture.**
- **Send the Python you ran.** We will run it here.
- **Answer one question per message,** starting with the result.
- **Give no cost totals without the step-by-step specification they come
  from.** We price designs ourselves, with an exact model.
- Ideas from public descriptions are welcome. Please do not reproduce
  public code.

---

## Part 1. `dqi`: can the decoder work inside the syndrome registers?

### The task (public)

- **The field.** GF(2¹²) with modulus x¹² + x⁶ + x⁴ + x + 1. Its primitive
  element is α = x.
- **The code.** Reed–Solomon over 4,095 positions j = 0 … 4094, with
  a_j = α^j.
  - An error e has at most 35 nonzero values e_j.
  - Its 70 syndromes are S_i = Σ_j e_j a_j^(i+1), for i = 0 … 69.
- **The circuit's input.**
  - 70 quantum registers of 12 qubits hold S₀ … S₆₉. That makes 840 qubits.
  - 4,095 classical 12-bit registers hold masks M_j.
- **The circuit's job.** Multiply the phase by
  (−1)^Σ_j popcount(e_j AND M_j), where e is the error the syndromes
  determine.
  - The syndromes must be restored.
  - Every other qubit must return to 0.
- **The score:** R · Q² · T. Lower is better.
  - Q is the number of qubits, the 840 included.
  - T is the mean number of Toffolis per shot.
  - R ≥ 1.191 is a repetition factor. It grows slowly with failed shots:
    1.191 with none and 1.197 with one, out of 102,400.
- **How the verifier draws shots.**
  - The error weight k is drawn with probability v_k², where v is the
    principal unit eigenvector of the 36 × 36 tridiagonal matrix with:
    - diagonal k(q − 2r)/√(r(q − r)), with q = 4096 and r = 2016;
    - off-diagonal √(k(4095 − k + 1)).
  - Then the positions, the nonzero values and the masks are drawn
    uniformly.
  - The weights concentrate near 30: the mean is 31.0, and
    P(k ≤ 17) = 7.7 × 10⁻⁷.

**Why space is the lever.** Q enters squared, so a 12-qubit word is worth
about 8,400 to 9,300 Toffolis per shot at the sizes that matter here.
That is 2T/Q per qubit, at 900 qubits with 316,000 Toffolis, or at 1,840
qubits with 711,000.
- The published reference circuit uses 1,893 qubits.
- Our own current decoder uses about 1,840: it keeps the syndromes and
  builds the locator and its partner beside them. **[ours, private]**
- The best public submissions use 877 to 900 qubits, that is, the
  syndromes plus 37 to 60 qubits of workspace.
  - Their notes say they decode "almost entirely inside the syndrome
    registers".
  - They describe a continued-fraction ("Schur") key-equation solver with
    a "central Bézout transform".
  - They give no derivation, and we have not read their code. We want our
    own formulation, derived and proved.

### Facts we rely on

**F1, the key equation (Proved, textbook).**
- Write S(z) = Σ_i S_i z^i.
- Let σ(z) = Π_{j: e_j ≠ 0} (1 − a_j z), of degree w ≤ 35, with σ(0) = 1.
- Let ω(z) = Σ_j e_j a_j Π_{h ≠ j} (1 − a_h z), of degree < w.
- Then σS ≡ ω (mod z⁷⁰).
- At a root β = a_j⁻¹ of σ, Forney's formula gives e_j = ω(β)/σ′(β)
  (characteristic 2).
- In characteristic 2, write σ = E(z)² + z·O(z)², from σ's even and odd
  coefficients. Then σ′ = O².

**F2, the sizes match (Proved).** S has 70 words. (σ₁ … σ₃₅, ω₀ … ω₃₄),
padded with zeros, also has 70 words.
- On syndromes of weight ≤ 35, the map S ↦ (σ, ω) is injective, because
  decoding is unique (minimum distance 71).
- Its inverse is S = ω/σ mod z⁷⁰. Since σ₀ = 1, that is a triangular
  recurrence, which can run in place on the 70 words.
- **[ours, private]** We have built and traced the in-place step
  S → (ω, 0, …, 0) given σ. It is the loop S_i ← Σ_{t=0}^{min(i,35)} σ_t S_{i−t}
  for i = 69 down to 0, about 1,820 products, with an exact reverse.
- **So only one thing is missing for a decoder in place:** obtaining σ
  without a second 35- to 70-word array.

**F3, the count also matches partway through (Proved for textbook
Berlekamp–Massey; please check degenerate rounds).**
- After r rounds, BM has a connection polynomial σ^(r) with
  σ^(r)(0) = 1, of length L_r. Its defining property is
  (σ^(r)S)_k = 0 for L_r ≤ k ≤ r − 1.
- Let ω^(r) = σ^(r)S mod z^(L_r). Then S mod z^r = ω^(r)/σ^(r) mod z^r.
- So r syndromes correspond to about L_r + L_r words. Generically L_r = ⌈r/2⌉.
- Information-wise, nothing forbids consuming one syndrome per round into
  a state of fixed size.

**F4, where the obvious attempts fail (our reading; please confirm or refute).**
- **Euclid on (z⁷⁰, S).** Each step can be undone without storing the
  quotient. The cofactors satisfy v_{i+1} = v_{i−1} − q_i v_i with
  deg v_{i−1} < deg v_i, so q_i is the quotient of v_{i+1} by v_i. But
  the state (r_{i−1}, v_{i−1}, r_i, v_i), packed two polynomials per
  array, takes two arrays of about 71 words. That is about 142 words.
- **BM keeps S whole beside σ and its partner τ:** 70 + 36 + 36 words.
  - The discrepancy Δ_r = Σ_t σ_t S_{r−t} needs about L past syndromes.
  - Erasing S_r after round r uses (σ^(r+1)S)_r = 0. That expresses S_r
    from σ^(r+1) and the L previous syndromes, so a window of about r/2
    past syndromes must stay. That is about 70 + r/2 words in all.
- **"Modified syndromes"** D = σS and T = τS (as in reformulated,
  inversionless BM) give Δ_r = D_r directly. But they need two arrays of
  70 − r words, so about 140 words at the start.

**F5, BM on the verifier's shots ([ours, private], checked on samples:
1.98 million shots, seed 1).** We used the rescaled BM of Gu et al.
(arXiv:2610.22367, Supplementary Information I.1).
- Round r never needed more than ⌈r/2⌉ + 1 coefficients.
- Our reverse pass recovers each round's branch from the state, except
  retain rounds. Those need a stack of their discrepancies:
  - one entry overflowed on 112 shots (6.8 × 10⁻⁵);
  - two entries never did.
- Structured inputs, such as errors on cosets of a small subgroup, do
  break the ⌈r/2⌉ + 1 cutoffs.

**F6, Ψ = 1/σ′ at the roots ([ours, private]).** The scan needs
e_j = ω(β)·Ψ(β), with Ψσ′ ≡ 1 (mod σ). We measured two approaches:
- **A plain Euclid on (E, O)** with a fixed schedule hits a degenerate
  step on 0.27% of shots.
- **Divsteps from the constant terms** gave A·E + B·O = c·z³⁵ (a single
  term) on every shot we tried. But their cofactors reach degree 17 to 27.

### Questions

**Q1 (proof).** Take textbook BM in Massey's form,
C(z) ← C(z) − (Δ_r/Δ_B)·z^m·B(z). Here B is the connection polynomial
held before the last length change, and Δ_B is its discrepancy.
- Is S mod z^r a function of the state after round r alone, that is,
  of (C, B, Δ_B, m, L_r, r)?
- If yes, give the inverse map explicitly and its cost in GF(2¹²)
  products and inversions.
- If not, what is the smallest extra data that makes it so?
- Do the same for the rescaled form, if you can. In that form, each round
  sets τ̃ = zτ and Δ = Σ_t σ_t S_(r−t), and then updates the state
  (σ, τ, d), where d is a signed counter:
  - if Δ = 0: (σ, τ̃, d + 1);
  - if Δ ≠ 0 and d ≥ 0 (replace): (τ̃ − σ/α, σ, −d);
  - if Δ ≠ 0 and d < 0 (retain): (σ − ατ̃, τ̃, d + 1);
  - with α = Δ·σ₀. The form keeps σ₀ times the partner's discrepancy
    equal to 1, so that discrepancy is never stored.
  - In this form the syndromes are numbered from 1: S_r is our S_(r−1).

**Q2 (design and proof), the main question.** Find a key-equation solver
that meets all of the following:
- **Its state fits in 70 + c words, with c ≤ 5.** The 70 are the syndrome
  registers. Add a few flag and counter qubits if needed.
- **It is a sequence of steps, each a bijection of that state.**
  - Each step does a few GF(2¹²) products, inversions, swaps and
    controlled operations.
  - Say exactly which data in the output state recovers the step's
    decision: the branch, the discrepancy, the quotient.
- **It runs from (S, 0, …, 0) to a final state the scan can use,** for
  example (σ, ω).
  - It must be correct on every syndrome of weight ≤ 35 in the shot
    distribution, apart from a set whose probability you bound.
  - Degenerate steps (zero discrepancy, quotients of degree > 1) are
    included or bounded.
- **Report:**
  - per step: products, inversions, and the words touched;
  - the peak number of words;
  - the total products for weights near 30.
- **Possible starting points.** You are not limited to these:
  - Schur's (lattice) form, with two generator sequences and reflection
    coefficients, the polynomial rebuilt from the coefficients at the end;
  - Euclid from the top of S, with half-GCD-style truncation;
  - a pairing in which a consumed syndrome is erased against the relation
    F3 provides.

**Q3 (checks).** Run your solver step by step, checking that each step's
inverse returns the previous state:
- **Exhaustively** on the small code GF(2⁴) (modulus x⁴ + x + 1, α = x),
  n = 15, six syndromes S_i = Σ_j e_j α^((i+1)j), all 1,559,476 error
  patterns of weight ≤ 3;
- **On samples:** 10,000 shots of the real code at weights 25 to 35,
  drawn as above.
- Report every failure by class.

**Q4 (design).** What does your solver leave for the scan? We need, at
each position j:
- whether σ(a_j⁻¹) = 0;
- and, at roots, the bit Σ popcount(e_j AND M_j);
- using few words beyond the 70.

Bézout identities appear in both the solver and Ψ (F6). Can the solver
leave a Bézout cofactor pair that makes Ψ, or e_j directly, cheap? If so,
how many extra words?

---

## Part 2. `invsqrt`: a correction to your relative-minimax table

**The task (public).**
- **Input:** a 22-qubit register holds x, with 1 ≤ x ≤ 3,133,452.
- **Output:** the phase e^(2πi/√x), to within 2⁻²⁴/√x turns, on every input.
- **Score:** Q · (Toffolis + T/4).
- **The best public circuit** uses 37 qubits and C = 1,647 (Toffolis plus
  T/4), so the score is 60,955.

**Your formula is right (Checked on samples).** Take the best
approximation A + Σ_j B_j·bit_j over one cell of 2ⁿ consecutive inputs,
measured in relative error. Its error equals (3/16)(H/s)² to four
digits, where:
- s is the cell's centre;
- H = (2ⁿ − 1)/2.

We solved the linear program on each cell. Results, as fractions of
τ = 2⁻²⁴:

| First input x₀ | n | Linear-program optimum | (3/16)(H/s)² | Least squares |
|---:|---:|---:|---:|---:|
| 1,048,576 = 2²⁰ | 9 | 0.1867 | 0.1867 | 0.2484 |
| 1,048,576 | 10 | **0.7478** | 0.7478 | 0.9963 |
| 1,048,576 | 11 | 2.9912 | 2.9912 | 3.9880 |
| 2,096,128 | 10 | 0.1872 | 0.1872 | 0.2494 |
| 2,097,152 = 2²¹ | 10 | 0.1870 | 0.1870 | 0.2492 |
| 3,145,728 | 10 | 0.0831 | 0.0831 | 0.1108 |

**The point to reconcile.** Your table gives "10 raw fine bits: < 1533/8192 τ
≈ 0.1871 τ in every complete normalized cell". That holds for inputs
x ≥ 2²¹.
- For 2²⁰ ≤ x < 2²¹, a cell of 1,024 consecutive inputs gives 0.748 τ,
  four times as much.
- There, only 9 free bits reach 0.187 τ.
- Relative error does not depend on scale, so no normalisation changes
  this for a cell of 1,024 consecutive integers.

Unless your cells near 2²⁰ hold 512 inputs (for example, if a padded zero
bit is counted as a fine bit), please:
- restate the table separately for the two halves m ∈ [1, 2) and m ∈ [2, 4);
- check whether any later result of yours relied on the 0.187 figure for
  the lower half.

The linear program we ran: variables A, B₀ … B_{n−1}, t. Minimise t
subject to |A + Σ_j B_j·bit_j(x − x₀) − x^(−1/2)| ≤ t·x^(−1/2) for every
x in the cell. To keep the solver accurate, we solved for the correction
to a least-squares fit, in units of τ.
