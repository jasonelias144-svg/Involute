# Paper 1: Optimization by decoded quantum interferometry

Jordan, Shutty, Wootters, Zalcman, Schmidhuber, King, Isakov, Khattar &
Babbush, *Nature* 646, 831–836 (2025). Read in full (main text, 6 pages,
and references; the supplementary information is not in our copy).

## What it does

Decoded quantum interferometry (DQI) is a quantum algorithm for
optimization that uses a quantum Fourier (Hadamard) transform to turn an
optimization problem into a decoding problem. For max-XORSAT (satisfy as
many of m linear equations Bx = v over F₂ as possible, B m × n, m > n):

1. Prepare a weighted sum of Dicke states (all strings y of weight k, for
   k up to ℓ), Σₖ wₖ |D_{m,k}⟩: O(m²) gates.
2. Apply the phase (−1)^{v·y} with Pauli Z gates.
3. Compute Bᵀy into an ancilla register (a reversible matrix product).
4. **Decode:** from the syndrome Bᵀy, recover y and uncompute it. This is
   syndrome decoding of the code C⊥ = {d : Bᵀd = 0} with up to ℓ errors.
5. Apply the Hadamard transform: the result is |P(f)⟩ = Σₓ P(f(x)) |x⟩,
   with P a degree-ℓ polynomial; measuring samples good solutions.

The decoder dominates the cost: if it takes T gates, the whole state takes
O(T + m²).

## The semicircle law

For max-LINSAT over F_p with each constraint's allowed set of size r, and
a decoder that corrects up to ℓ errors, the expected fraction of satisfied
constraints is (when r/p ≤ 1 − ℓ/m)

⟨s⟩/m = ( √(ℓ/m · (1 − r/p)) + √(r/p · (1 − ℓ/m)) )²

and 1 otherwise. Checked by hand against the paper's two numbers: with
r/p = 1/2 and ℓ/m = 1/4 it gives 0.933; with ℓ/m = 1/20 it gives
1/2 + √19/20 ≈ 0.7179. The supplementary information has a version with
decoding errors (its Theorem 7.1).

## Optimal polynomial intersection (OPI): where the speed-up is

OPI: given subsets F₁, …, F_{p−1} of F_p, find a polynomial of degree at
most n − 1 that passes through as many of them as possible. It is
max-LINSAT with a Vandermonde B, so C⊥ is a **Reed–Solomon code**, which
can be decoded out to half its distance in polynomial time (Berlekamp–
Massey), giving ℓ = ⌊(n + 1)/2⌋.

- Best known classical polynomial-time approximation in this regime:
  1/2 + n/(2p), by Prange's algorithm.
- DQI with Berlekamp–Massey beats it for r/p = 1/2 and any fixed n/p.
- At n/p = r/p = 1/2, DQI reaches 0.933, Prange 0.75. Classically this is
  judged prohibitive already at p = 521.
- **The paper's own resource estimate (with Qualtran):** at p = 521, the
  reversible Berlekamp–Massey step (finding the shortest linear-feedback
  shift register) costs about 1 × 10⁸ Toffoli gates and 9 × 10³ logical
  qubits. The competition's baseline (paper 2) is far cheaper; compare
  there.

## max-XORSAT with sparse B (no claim of super-polynomial advantage)

With sparse B the decoding problem is LDPC decoding (belief propagation).
On one 31,216-variable, 50,000-constraint instance:

- DQI + BP: at least 0.831;
- Prange: 0.812;
- an 8-second anneal: 0.764;
- a 73-hour anneal on 5 cores: 0.832;
- a tailored heuristic (7 minutes): 0.880, better than DQI.

## What bears on our task

**Our reading.**

- The `dqi` task is step 4 for the OPI instance: a reversible
  Reed–Solomon syndrome decoder. Everything else in DQI is priced
  separately or is cheap.
- **Decoding failures cost repetitions, not correctness.** The paper
  stresses that each sample is checked classically at the end. Hence the
  competition's R(ε) factor, which rewards a decoder that is cheaper but
  sometimes wrong, if the saving beats the repetition cost.
- **Only the syndrome is input.** The decoder never sees the codeword,
  only Bᵀy, and must restore every scratch qubit.
- Berlekamp–Massey (finding the shortest LFSR) was the cost centre in this
  paper; paper 2 and the public notebooks moved to other decoders
  (extended Euclid, Schur / continued fractions). A different decoding
  algorithm, not gate polish, is where large gains have come from.

## Open questions for us

- Which decoder has the smallest reversible cost for the competition's
  instance (GF(2¹²), m = 4095), counting qubits twice (the score uses Q²)?
- How much decoding failure can R(ε) absorb before it costs more than it
  saves?
