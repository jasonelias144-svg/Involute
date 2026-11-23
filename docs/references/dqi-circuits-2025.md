# Paper 2: Verifiable quantum advantage via optimized DQI circuits

Khattar, Shutty, Gidney, Zalcman, Yosri, Maslov, Babbush & Jordan,
arXiv:2510.10967, version 2 (2026-11-18). Google Quantum AI. Code and
assets on Zenodo (their ref. 1). Read in full: main text, references and
appendices A to F (the reference Python implementation included). Our
copy is a text extraction; formulas and some tables came out scrambled,
and we rebuilt the tables below from their numbers.

## What it does

It turns DQI for optimal polynomial intersection (OPI, paper 1) into
concrete circuits and counts them, and argues the result is a strong
candidate for verifiable quantum advantage:

- **Headline:** a classically intractable OPI instance (more than 10²³
  classical trials) takes **5.72 × 10⁶ Toffolis per shot and 1,885
  logical qubits**, for (m, n, b, r) = (4095, 70, 12, 2016). About 100
  times fewer Toffolis than factoring RSA-2048, ten times fewer than a
  256-bit elliptic-curve discrete log, and fewer T gates than the
  interactive proofs of quantumness.
- **Asymptotics (Theorem II.1):** DQI on OPI solves instances of
  classical hardness 2^N with Õ(N) gates, which matches the lower bound;
  factoring needs Õ(N⁶) and elliptic curves Õ(N²) for the same hardness.
- **Physical cost:** about 800,000 physical qubits and about 6 hours
  (surface code, 0.1% gate errors, 1 µs cycles, yoked surface codes for
  storage, magic-state cultivation instead of factories).

This is the paper behind the competition's `dqi` task: the verifier's
defaults are exactly (m, n, b, r) = (4095, 70, 12, 2016), and its header
cites this paper and the DQI paper.

## The ideas, in order

### 1. Binary extension fields GF(2^b), not prime fields

Arithmetic over GF(2^b) is cheap: addition is XOR (CNOTs only);
multiplying by a known constant and squaring are linear maps (CNOTs
only); multiplying two quantum values costs O(b^log₂3) Toffolis with no
ancilla (Karatsuba); inversion reduces to O(log b) multiplications.
**A quantum-classical multiplication is free of Toffolis; a
quantum-quantum one is not.** That single fact decides most design
choices below.

Measured costs for GF(2^b) multiplication (Appendix C, from Maslov,
Yosri & Gavinsky 2025): 39 Toffolis for b = 10; 51 Parity-Control
Toffolis (PCTOF) for b = 12. Uncomputing a product needs no Toffolis at
all: measure the product register in the X basis and fix the phase with
CZ gates between the inputs (Qualtran's `GF2MulMBUC`).

### 2. Hard instances: twisted bent target sets

Over GF(2^b) a new classical attack applies, **Extended Prange (XP)**:
spend the budget of nb linear equations over F₂ across all m
coordinates, forcing each into an affine subspace that overlaps its
target set as much as possible. To defeat it, the target sets are built
from **Maiorana–McFarland bent functions** (the set where Σ xᵢxᵢ₊ₖ = 1),
twisted by a random invertible matrix per point: bent sets have small
intersections with every affine subspace. Theorem IV.4 bounds those
intersections (proved in Section IV B 4 and Appendix E); Theorem IV.7
shows XP then needs at least exp(0.02m) trials at rate R ≈ 1/10.
For b = 12, r = |F| = (2¹² − 2⁶)/2 = 2,016. A side benefit: each
constraint gate Gᵢ costs O(log q) rather than O(q).

### 3. Space-efficient DQI: 2nb + O(log² n) qubits instead of (m + n)b

- **Sparse Dicke states** (Appendix B): the positions of up to ℓ errors
  among m are stored as ℓ indices of ⌈log₂ m⌉ bits, not m qubits.
  Prepared by unranking combinations (the combinatorial number system):
  a near-linear divide-and-conquer method for the asymptotics, and a
  greedy iterative one with 2kb + b qubits and O(mk + k²b²) Toffolis for
  practice.
- **Sequential syndrome computation with measurement-based
  uncomputation:** for i = 1 to m, check whether i is an error position
  (unary iteration merges the comparisons, m·ℓ gates in all), generate
  the error value eᵢ into one b-qubit register, add its contribution to
  the syndrome, then **measure eᵢ in the X basis** and record the result
  cᵢ. The error register never exists in full. Each measurement leaves a
  known phase (−1)^(cᵢ·eᵢ), which the decoder must later remove.
- **So the decoder's job changes:** it must recompute each error eᵢ from
  the syndrome, apply the phase (−1)^(cᵢ·eᵢ), and leave the syndrome
  untouched. **This is exactly the competition's `dqi` contract:**
  restore the syndrome registers, clean every other qubit, and multiply
  the phase by (−1)^Σ popcount(eⱼ & Mⱼ).

### 4. The reversible Extended Euclidean Algorithm (EEA)

Reed–Solomon decoding solves the key equation σ(z)S(z) ≡ Ω(z)
(mod z^2ℓ): run the EEA on A = z^2ℓ and B = S(z) and stop at the first
remainder of degree below ℓ; then σ ∝ vᵢ and Ω ∝ rᵢ. Two new circuits,
both with **2nb + O(log² n) qubits**:

- **Synchronized EEA, explicit Bézout coefficients** (after Kaye–Zalka
  and Proos–Zalka): the remainders and cofactors share registers; the
  quotient is stored in padding that is guaranteed free, so no auxiliary
  quotient register and no fidelity loss; one unified cycle replaces four
  circuit blocks, which halves the dominant cost. ≈ 6n² quantum-quantum
  multiplications for a full GCD; at most 6n cycles (Appendix D,
  Theorem D.5), and at most 6⌈n/2⌉ for the half-EEA of Reed–Solomon
  decoding (Theorem D.6).
- **The Dialog** (Gidney's idea), implicit Bézout coefficients: the
  record of a constant-time, division-free GCD (Bernstein–Yang): per step,
  a coefficient and a swap bit. It is a *linear representation*: each
  symbol is a small invertible matrix, so the Dialog can be applied to
  other vectors (division without inversion; evaluating the Bézout
  polynomial at a point by multiplying constant 2 × 2 matrices). As the
  remainders shrink by one coefficient per step, the freed qubits store
  the next Dialog entry, so it fits in 2nb. ≈ 2n² multiplications.

### 5. The decoder: EEA, then Chien search and Forney's algorithm

Chien search evaluates σ at every nonzero field element to find the error
positions; Forney's formula gives each error value as Ω(γ⁻¹)/σ′(γ⁻¹)
(up to a known factor). Table VI, leading-order costs:

| Stage | Explicit: QQ mults | Explicit: QC mults | Explicit: inverses | Implicit: QQ mults | Implicit: QC mults | Implicit: inverses |
|---|---|---|---|---|---|---|
| EEA (key equation) | 3n² | — | 6n | n² | — | — |
| Chien and Forney | — | mn | m | 2mn | n/2 per evaluation | — |
| Total | 3n² | mn | m + 6n | 2mn + n² | — | — |

(The implicit column's last cells are partly scrambled in our copy.)
Because m ≫ n and quantum-classical multiplications cost no Toffolis,
**the explicit (synchronized) decoder wins for this task**, despite a
more expensive EEA and large constant factors from the controlled swaps
and additions of its synchronization.

## Numbers to check against

Table VII (Toffolis and Cliffords per shot, logical qubits, and the
classical trials for Prange and XP):

| (m, n, b, r) | Toffolis | Cliffords | Qubits | Prange trials | XP trials |
|---|---|---|---|---|---|
| (1023, 60, 10, 496) | 2.76 × 10⁶ | 3.89 × 10⁷ | 1,364 | 5.49 × 10¹⁹ | 1.92 × 10¹⁵ |
| (1023, 70, 10, 496) | 3.59 × 10⁶ | 4.91 × 10⁷ | 1,569 | 1.26 × 10²² | 4.64 × 10¹⁶ |
| (1023, 80, 10, 496) | 4.52 × 10⁶ | 6.04 × 10⁷ | 1,769 | 4.30 × 10²⁴ | 1.22 × 10¹⁸ |
| (1023, 90, 10, 496) | 5.56 × 10⁶ | 7.30 × 10⁷ | 1,970 | 1.07 × 10²⁷ | 2.08 × 10¹⁹ |
| (1023, 100, 10, 496) | 6.71 × 10⁶ | 8.68 × 10⁷ | 2,170 | 1.75 × 10²⁹ | 2.56 × 10²⁰ |
| (4095, 60, 12, 2016) | 4.64 × 10⁶ | 1.27 × 10⁸ | 1,640 | 2.02 × 10²³ | 4.02 × 10²⁰ |
| **(4095, 70, 12, 2016)** | **5.72 × 10⁶** | **1.52 × 10⁸** | **1,885** | 4.75 × 10²⁶ | 1.97 × 10²³ |
| (4095, 80, 12, 2016) | 6.92 × 10⁶ | 1.79 × 10⁸ | 2,125 | 9.48 × 10²⁹ | 7.99 × 10²⁵ |
| (4095, 90, 12, 2016) | 8.27 × 10⁶ | 2.08 × 10⁸ | 2,366 | 1.41 × 10³³ | 2.27 × 10²⁸ |
| (4095, 100, 12, 2016) | 9.75 × 10⁶ | 2.41 × 10⁸ | 2,606 | 2.10 × 10³⁶ | 5.91 × 10³⁰ |

Other numbers:

- 2nb for the task's instance: 2 × 70 × 12 = 1,680 qubits; 1,885 in the
  full circuit.
- In the compiled (4095, 70, 12) circuit: 58,215 quantum-quantum field
  multiplications and 687,564 linear reversible syntheses
  (quantum-classical multiplications and squarings).
- Shots: about 17 expected (14 to 19) with weights chosen for the tail
  probability, 35 with expectation-optimal weights; at finite size the
  mean score is 2,359.75 against the asymptotic semicircle's 2,392.97
  (ℓ = 35).
- Frontier could run about 2.43 × 10²¹ Prange trials a day.
- The table of EEA circuits (Table IV): Kaye–Zalka 3nb qubits and 12n²
  multiplications; binary GCD and Bernstein–Yang variants 4nb + O(n)
  qubits and 4n²; this work 2nb + O(log n) with 6n² (explicit) or 2n²
  (Dialog).

## What bears on our task

**Our reading.**

- **The task is Stage 3 of this paper, on its headline instance.** The
  verifier hands us the 70 syndrome registers (70 × 12 = 840 qubits) and
  the m = 4,095 classical measurement outcomes Mⱼ; we must apply
  (−1)^Σ popcount(eⱼ & Mⱼ) and restore everything. The reference circuit
  is this paper's explicit decoder; paper 0 describes it (1,893 qubits,
  5,725,461 Toffolis; `agentic-compilation-2026.md`).
- **The score squares the qubits.** R(ε) · Q² · T. The paper's decoder
  uses 2nb ≈ 1,680 qubits, so half the qubits are workspace beyond the
  840 syndrome qubits. The best public circuit uses about 900 qubits
  (day-1 notebooks), which means a workspace of about 60 qubits. Whoever
  did that decodes almost in place. **Halving Q is worth four times in
  the score; halving T only twice.** Space is where the score is won.
- **T is a mean over shots** ("mean Toffoli-like gates per shot", the
  verifier's header), and the error weight is random (drawn with
  probability w_k², the DQI weights). A decoder whose cost depends on the
  actual number of errors, through measurement-based control, may pay
  less on average than its worst case. To check what kickmix allows.
- **Failures are allowed, at a price.** The verifier tolerates a failure
  rate up to ε₊ < 1/16 and multiplies the cost by R(ε) = ln 2 /
  −ln(½ + 2√ε). R(0) = 1; R rises steeply as ε nears 1/16. A decoder that
  gives up on rare, expensive cases (for example the heaviest error
  patterns, which the weights make rare) could trade a small R for a
  large saving in Q or T. This needs the weight distribution in numbers.
- **Toffolis live in quantum-quantum multiplications and inversions;**
  everything multiplied by a known constant is free. Chien search and
  Forney are m-fold loops over constants, so their Toffoli cost is in the
  m inversions (or the divisions) of Forney's step. Avoiding Forney's
  division per position (or making it a constant-cost table) is worth a
  look.
- **Uncomputation by measurement** is everywhere: products, the error
  values, the Sparse Dicke registers. The same trick applied to the
  decoder's own scratch is how workspace can be cleared without paying
  Toffolis twice.
- The Python reference implementations (their Figs. 9 to 12) are a
  ready classical model of both decoders, register layout included. They
  are a starting point for our own classical simulation of a decoder
  before we compile it.

## Open questions for us

- What exactly do the reference and the best public `dqi` circuits do,
  and where do their ~900 qubits go? (From the circuits, once our
  verifier runs them.)
- Can the half-EEA run in place on the syndrome register itself, so the
  workspace is O(b log n) rather than nb?
- How is T counted when the circuit uses measurement-dependent control:
  per executed gate, or per gate in the circuit?
- With the verifier's weights w_k, what failure rate is worth accepting,
  and which error weights would we give up?
