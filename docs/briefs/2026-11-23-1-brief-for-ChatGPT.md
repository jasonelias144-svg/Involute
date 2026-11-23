# Brief for ChatGPT: decoding in place for `dqi`, and tapered widths for `invsqrt`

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

## Part 2. `invsqrt`: your packets checked, and one request

**The task (public).**
- **Input:** a 22-qubit register holds x, with 1 ≤ x ≤ 3,133,452.
- **Output:** the phase e^(2πi/√x), to within 2⁻²⁴/√x turns, on every input.
- **Score:** Q · (Toffolis + T/4).
- **The best public circuit** uses 37 qubits and C = 1,647, so the score
  is 60,955.

**Your cell table holds (Checked on samples).** We first read your
relative-minimax table in terms of x and thought the 10-digit row was 4
times too low below 2²¹. It is not. Your cells are counted in
U = x·2^(21−e), which has a padded zero bit when x < 2²¹. So there a
cell of n raw digits holds 2^(n−1) inputs, and the figures agree.

Our linear program reproduces your formula (3/16)(H/s)² to four digits,
counted in inputs, as fractions of τ = 2⁻²⁴:

| Cell of consecutive inputs | Free input bits | Optimum | (3/16)(H/s)² |
|---|---:|---:|---:|
| from 2²⁰ | 9 | 0.1867 | 0.1867 |
| from 2²⁰ | 10 | 0.7478 | 0.7478 |
| from 2²¹ | 10 | 0.1870 | 0.1870 |

A small request: in future tables, give each cell's size in inputs as
well as in raw digits.

**Your arithmetic holds on every input (Checked exhaustively).** We ran
the specification of packet 029, sections 1 to 6, exactly as written:
- the bins, U and D;
- the F31 Horner recurrence with whole-multiply-add rounding to nearest
  even;
- the final F36 phase.

We ran it on all 3,133,452 inputs with both coefficient tables:

| Table | Profile | Worst relative error (of the tolerance) | At x | Your bound |
|---|---|---:|---:|---:|
| 029, `06_Coefficient_Table.json` | (31, 27, 23, 19) | 0.6308 | 3,117,106 | 0.7427 |
| 030, `06_Coupled_Coefficients.json` | (31, 27, 22, 17) | 0.6328 | 3,054,250 | 0.7427 |

No input exceeds the tolerance, and both stay inside your certificate.

**The request: the same certificate, with the widths tapered.** As
written, each Horner step multiplies an 18-bit D by a 33-bit word. A
circuit pays about one Toffoli per partial product, so those three
products cost about 1,800 Toffolis. The best public circuit spends 1,406
Toffolis in all. Please derive, with a proof, the variant that minimises:

> the sum over the three steps of (bits of D used) × (bits of H_(j+1) used),

subject to a total relative error below 0.85 τ on every input. You may:
- drop low bits of D and of H_(j+1) at each step;
- drop partial products below a cut;
- round coefficients per bin;
- choose the number of bins.

Give the widths, the cuts and the error budget term by term. We will run
it on every input, as above.
