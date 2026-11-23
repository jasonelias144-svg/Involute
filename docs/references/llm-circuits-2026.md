# Paper 6: Discovering state-of-the-art quantum circuits with large language models

Gu, Kemeny, Yelin & Lukin, arXiv:2610.22367, version 1 (2026-10-15).
Harvard, QuEra and the Anthropic STEM Fellows Program. CC BY-NC-SA 4.0.
Not on the competition's reading list; the competition's own paper
(paper 0) names it as parallel work on the same problems. Read: the main
text, methods, Extended Data, and the supplementary sections on
Reed–Solomon decoding, numerical functions and quantum chemistry in full;
the sections on modular inversion, Hermitian codes and lattice gauge
theory skimmed, as they bear on none of our tasks.

## What it does

An evolutionary search (OpenEvolve, with MAP-Elites over the
Toffoli–qubit plane) in which a language model (Claude Mythos 5) writes
Python programs that build kickmix circuits, and an independent evaluator
checks each one and scores it by T × Q (Toffolis times peak qubits).

- **Ideation first.** From the task specification alone, the model
  proposes several distinct algorithm families (for decoding: extended
  Euclid, Berlekamp–Massey, Peterson–Gorenstein–Zierler). Each family is
  developed separately, and the best programs are shared between families
  from time to time, so one approach cannot crowd out the others early.
- **Each iteration is a fresh agent session** with the specification, a
  parent program and its feedback, a few alternatives from the archive
  with their costs, and short notes of earlier insights. No session sees
  the whole history. The agent may run drafts and query a classical
  oracle before submitting.
- **Programs, not gate lists.** Functions, loops and named registers let
  one conceptual change reorganise the whole circuit.
- Results: in seven of eight tasks, both fewer Toffolis and fewer qubits
  than the state of the art; in the eighth (prime-field modular
  inversion) a new reversible architecture (divsteps with decoded branch
  history).

## Three design principles the search kept finding

1. **Conditional routing instead of conditional arithmetic.** Where the
   branches of a classical algorithm differ, swap the right values into
   place with cheap controlled swaps, run one uncontrolled arithmetic
   block, and swap back. Two controlled multiply–adds become one
   multiply–add: (3n² + 17n − 2) Toffolis halved.
2. **Decode the branch history instead of storing it.** Branch decisions
   a naive circuit would push onto a history stack can often be read back
   from the state itself during uncomputation, through an invariant (for
   example, bit j of a register that only received bᵢ2ⁱ for i < j).
3. **Spend the failure budget on rare, expensive inputs.** Find the inputs
   that set the worst case (extra iterations, stack entries, lanes),
   reorganise the computation so that their extra cost is localised, then
   cut it, accepting failure on those inputs.

## Results that bear on our tasks

**Reed–Solomon decoding for DQI** (the competition's `dqi` instance,
[4095, 4025, 71] over GF(2¹²), 70 syndromes, up to 35 errors).

- Baseline (their build of Khattar et al.'s released code): 5.1 × 10⁶
  Toffolis, 1,938 qubits; the Euclidean solve and its reversal are
  3.8 × 10⁶ of the Toffolis.
- Discovered: **4.4 × 10⁵ Toffolis, 1,837 qubits** (12× better in T × Q).
  Seven wrong signs in 100,000 tests. The ideas:
  - **Berlekamp–Massey** instead of the synchronized Euclid: 140,000
    Toffolis for the locator instead of 1.9 million.
  - **A rescaled update** (τ − α⁻¹σ instead of σ − ατ) lets the retain
    and replace branches share one arithmetic path, and the displaced
    template need not be stored. The old discrepancy is read back from
    the locator's constant coefficient (δ = σ₀⁻¹).
  - **One history entry, not 35.** Only "retain" rounds with a nonzero
    discrepancy need storing; under the DQI input distribution a second
    entry is needed with probability 1.0 × 10⁻⁴, so the circuit keeps one
    (19 qubits instead of 665).
  - **Adaptive coefficient ranges:** the locator's degree grows about as
    r/2, so each round updates only a prefix chosen by classical
    simulation of the input distribution. The two failure modes together
    occur with probability 1.4 × 10⁻⁴.
  - **The evaluator ω in place:** the first 35 syndrome words are
    overwritten by ω = σS mod z³⁵, and the last 35 become zero on every
    correct decode and serve as workspace.
  - **The phase, not the errors:** ⟨cⱼ, eⱼ⟩ = Tr(μⱼ eⱼ) for a constant
    μⱼ, so the phase bit at a root is a trace of ω·Ψ, bilinear in their
    bits: 12 Toffolis. Part of the phase is linear in the syndromes and
    costs only Z gates, which removes the mask at 71 positions.
  - **One reciprocal before the scan:** Ψ with Ψσ′ ≡ 1 (mod σ), computed
    once by an EEA of half the degree (σ = E² + zO², σ′ = O², so the EEA
    runs on (E, O) of degree 17), stored in the zeroed syndrome words.
    Each of the 4,024 scanned positions then costs **23 Toffolis** (an
    11-Toffoli zero test and 12 products): 93,000 for the scan, against
    1.3 million in the baseline.

**Coulomb potential** (a different specification from ours: 1/d for
points on a 256³ grid, absolute error below 2 × 10⁻⁶, added into a
25-bit register).

- Tuned baseline (Häner, Roetteler & Svore's piecewise polynomials):
  6,355 Toffolis, 252 qubits.
- Discovered: **1,140 Toffolis, 142 qubits**. The ideas:
  - the three coordinate squares accumulated straight into one register;
  - **128 lines instead of 16 quadratics**, selected by the exponent's
    parity and six mantissa bits, so each evaluation is at most six
    controlled additions;
  - the larger lookup erased by measurement for 17 Toffolis instead of
    126;
  - **coefficients fitted to the exact integer computation the circuit
    performs** (truncations and roundings included), not rounded after an
    ideal fit.

**Two other numerical functions**, the same toolkit:

- the HHL rotation angle, 1,348 Toffolis and 115 qubits, against 16,000
  and 300;
- a Gaussian, 1,583 and 139, against 24,000 and 362.

Further devices: dyadic intervals chosen by the leading input bits (no
comparisons), a cyclic shift that maps every interval into one shared
local coordinate, truncated partial products within the error budget,
variable-spaced lookups that skip subtrees sharing one value, and
coefficient qubits reused as carry ancillas once erased.

**Quantum chemistry** (Fe₂S₂, sparse Pauli qubitization, not DFTHC; the
authors say DFTHC's rotations go beyond kickmix):

- 55,000 Toffolis and 139 qubits become **15,000 and 126**;
- the alias table is arranged so that neighbouring rows repeat, and the
  lookup skips repeated subtrees (10,000 Toffolis instead of 41,000);
- Pauli terms related by fixed Clifford "frames" (spin symmetries, the
  near-mirror symmetry of the cluster) are selected as blocks;
- their remark: in DFTHC, "a circuit-aware choice could make its
  coefficient data repeated or sparse and therefore cheaper to load".

## What bears on our task

**Our reading.**

- **`dqi`:** this is a complete recipe for cutting Toffolis by 12× from
  the reference. But its qubit count (1,837) barely moves, and our score
  squares qubits. The best public circuit already has 900 qubits and
  316,131 Toffolis, so it is about six times better than this paper on
  our metric (Q²T). The paper's ideas that save *space*:
  - ω in place;
  - Ψ in the zeroed syndrome words;
  - one history entry instead of 35;
  - adaptive ranges.

  These are the ones to combine with whatever the public circuit does.
- **`invsqrt`:** the toolkit transfers directly:
  - finer tables of lower-degree pieces;
  - intervals chosen by leading bits;
  - lookups erased by measurement;
  - accumulation without product registers;
  - above all, coefficients fitted to the exact integer arithmetic.

  The public best runs at 99.95% of its error tolerance, so it has
  probably been fitted that way already. The room may be in qubits
  (37 now).
- **`dfthcsos`:** the authors' remark is a design lever we can use: since
  we choose the factorization and the Givens tree, we can choose them so
  that the angle table repeats or is sparse, and let a pruned lookup skip
  the repeats. That links the classical fit and the circuit cost, which
  the public best has not exploited (its λ_eff is near the baseline's).
- **Method:** their loop is what we can run with ChatGPT, DeepSeek and
  Gemini. Each family of ideas would get its own brief, with the verifier
  as the judge and short notes passed between rounds, not whole
  histories. The verifier cost per round matters, which is why `invsqrt`
  (14 minutes on Kaggle) and `dfthcsos` (25 seconds) suit fast loops
  better than `dqi` (3 minutes).

## Open questions for us

- Is the authors' code (their ref. 16, "uncompute") public, and under
  what licence?
- Their T × Q weights qubits once; ours weights them twice for `dqi`. Which
  of their `dqi` ideas still pay when Q is squared?
