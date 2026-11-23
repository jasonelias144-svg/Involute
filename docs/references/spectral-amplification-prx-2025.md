# Paper 5: Fast quantum simulation of electronic structure by spectral amplification

Low, King, Berry, Han, DePrince, White, Babbush, Somma & Rubin,
*Physical Review X* 15, 041016 (2025). https://doi.org/10.1103/pb2g-j9cw.
CC BY 4.0. Read in full: main text, appendices A to G and references. Our
copy is a text extraction; most equations and several tables came out
scrambled, and the numbers below are those we could read with confidence.

## What it does

Phase estimation on a qubitized walk costs about (π / 2σ) · λ calls to a
block encoding of the Hamiltonian, so the cost is λ (the LCU 1-norm) times
the cost of one block encoding. Tensor factorizations (double
factorization DF, tensor hypercontraction THC) and symmetry shifts (BLISS)
had driven λ down, and bounds suggest they are within about a factor of 4
of the best possible λ. This paper gets past that with **spectral
amplification (SA)**.

### Spectral amplification

Write the Hamiltonian as a **sum of squares**, H = Σ O_α†O_α + E_SOS, so
H − E_SOS ≥ 0. Block encode the rectangular "square root"
H_sqrt = Σ |χ_α⟩ ⊗ O_α instead of H. Its singular values are √E_j, so
small energies are magnified (√x ≫ x for small x). Two walk steps W₂W₁
give the walk of 2H_SA/λ²_sqrt − I, with eigenphase arccos(E/Λ − 1),
whose steep slope near the bottom of the spectrum does the amplifying.
The result is an **effective normalization**

λ_eff = √(E_gap (2Λ − E_gap)) ≈ √(2Λ E_gap),

where Λ is the block-encoding normalization of the sum-of-squares form
and E_gap = E_gs − E_SOS is how far the bound sits below the true ground
energy. When E_gap ≪ Λ, λ_eff ≪ Λ. (Appendix G checks that the
error-propagation formula behind this is accurate here: a fractional
correction of about 2.5 × 10⁻⁷.)

### Finding sums of squares

The best E_SOS for a given algebra of operators is a semidefinite program
(the dual of the variational 2-RDM lower bound). With the spin-free
level-2 algebra (quadratic generators), the bounds are tight enough to
help; the SDP was solved with a GPU low-rank solver. Its gap shows what
SA can reach; it does not by itself give a cheap block encoding.

### DFTHC: double-factorized tensor hypercontraction

A new factorization in between DF and THC, with three sizes: rank R,
bases B, copies C. DF is (R, N, 1) with orthogonal vectors; THC is
(1, R_THC, R_THC). It is fitted by gradient descent (Adam, in Jax, on one
GPU) on a cost that combines the Frobenius error of the two-body tensor
with penalties on Λ and E_gap, from random starting values, together with
BLISS symmetry shifts. Fitted solutions are checked by the CCSD(T)
correlation energy error ε_corr (threshold 0.3 mHa, or a randomized,
statistical version with σ_corr ≤ 0.7 mHa).

### The block encoding and where its Toffolis go

Its parts (Fig. 2, Appendix B):

- an outer state preparation over x_o (N + RC values) by coherent alias
  sampling, with a lookup table (QROAM);
- an inner preparation over b (B + 1 values), again a lookup table;
- **Rot:** a lookup table indexed by N + RB addresses that outputs N − 1
  rotation angles of b_rot bits each; then the **Givens rotations**
  themselves, N − 1 rotations at 2(N − 1)b_rot Toffolis per application
  (by addition into a phase-gradient register);
- the Majorana operator on a single rotated qubit (7 Toffolis), four
  controlled swaps for spin (4(N + 1)), and reflections.

Lookup tables are erased by X-basis measurement and phase fix-ups.
The three big pieces (Rot, Qroam and Sel) take about 90% of the Toffolis,
Sel about 60%. DFTHC's point is to make Rot (dominant in DF) and Qroam
(dominant in THC) comparable. Heuristics: B and C of order N, scan R.
Bits: b_rot from 11 to 18 and b_coeff from 6 to 14 suffice, depending on
the system; randomized rounding of the angles makes the truncation error
unbiased (Appendix D).

## Numbers to check against

Table I, FeMoco phase estimation to chemical accuracy (qubits;
Toffolis):

| Method (year) | FeMoco-54 | FeMoco-76 |
|---|---|---|
| Trotter, Reiher et al. (2017) | 111; 5.0 × 10¹³ | — |
| Single factorization (2019) | 3,320; 9.5 × 10¹⁰ | 3,628; 1.2 × 10¹¹ |
| Double factorization (2020) | 3,600; 2.3 × 10¹⁰ | 6,404; 5.3 × 10¹⁰ |
| THC (2020) | 2,142; 5.3 × 10⁹ | 2,196; 3.2 × 10¹⁰ |
| Symmetry-compressed DF (2024) | 1,994; 2.6 × 10⁹ | — |
| Symmetry-compressed THC (2025) | — | 1,512; 4.3 × 10⁹ |
| **SA + DFTHC (this work)** | **1,132; 3.42 × 10⁸** | **1,454; 1.00 × 10⁹** |

(We placed the cells by their order in the extraction; the 2017 row's
5.0 × 10¹³ fits paper 4's 10¹⁴ T gates.) In the text: FeMoco-76 at
9.99 × 10⁸ Toffolis, a factor of 4 over THC with BLISS; factors of 10 to
195 for the smaller iron–sulfur clusters and the CO₂ catalysts.
Physically, FeMoco-76 needs about 4.5 × 10⁶ physical qubits for 8.6
hours, FeMoco-54 3.2 × 10⁶ for 2.7 hours (four CCZ factories, 10⁻³
errors, 1 µs cycles, d = 27).

Table III, FeMoco-54 block encoding: N = 54, (R, B, C) = (10, 27, 27),
b_rot = b_coeff = 15, 1,131 qubits.

Scaling across eight systems up to N = 150 orbitals: block-encoding
Toffolis about N^0.96, λ²_sqrt about N^1.46, E_gap about N^0.88.

## What bears on our task

**Our reading,** partly from the competition's `dfthcsos` scoring notes
(`SCORING_README.md` in the verifier), which we read alongside.

- **The task is this paper's method, on FeMoCo-76 (113 electrons, 76
  orbitals).** The score is λ_eff × T_total × Q_total, with
  λ_eff = √(E_gap(2Λ − E_gap)), the formula above.
- **We control three things:** the factorization (R, B, C and the
  fitted vectors and weights), the bits b_rot, and the `ANGLE_k`
  circuits, which are the Rot lookup table (one row of 75 angle words per
  address, 76 + R·B addresses). The state preparations and the Givens
  rotations are priced by formula from (R, B, C) and b_rot.
- **Where the baseline's cost is** (the provided example, (R, B, C) =
  (65, 60, 60), b_rot = 12): the ANGLE circuits are 79,480 of
  T_total = 93,237 Toffolis (85%); Q_total = 730, of which 544 is shared
  temporary workspace; λ_eff = 49.30, from Λ = 308.5 and E_gap = 3.965 Ha.
  Score 3.356 × 10⁹.
- **So three levers, multiplied:**
  1. **λ_eff, through Λ.** It grows as √Λ at fixed gap. The verifier
     accepts any Λ above 49.0 and any E_gap above 3.914898 Ha; at those
     floors λ_eff would be about 19.2 instead of 49.3, a factor of 2.6.
     Getting there means a factorization with a much smaller 1-norm that
     still passes the accuracy checks (20 mHa on the one- and two-body
     residuals). The paper's fitting procedure, with Λ weighted more
     heavily, is the obvious tool. **To check:** how close a fit can come
     to Λ = 49 while staying accurate. The floors are guards against
     degenerate factorizations (paper 0), so a fit near them should be
     checked for physical sense, not only against the verifier.
  2. **The lookup-table circuits.** They are ordinary QROMs in the
     baseline. The paper's own space-time trade-offs (QROAM, the
     λ-parameter trade of Toffolis against qubits) and measurement-based
     erasure apply directly. Fewer rows (smaller R·B) also shrink them.
  3. **Bits.** b_rot sets every word's width (the word registers are
     J · b_rot qubits) and the Givens cost 2(N − 1)(2b_rot − 1). The paper
     finds 11 to 18 bits enough; the baseline uses 12. Fewer bits are
     cheaper everywhere, if the accuracy checks still pass.
- **Measured bits count only when set.** The verifier counts a gate
  conditioned on a measured bit only on the shots where it fires, so
  measurement-based uncomputation lowers the counted Toffolis on
  average, as in the paper's lookup-table erasure.
- The 128-qubit limit applies to each `ANGLE_k` circuit, not to the state
  preparations.

## Open questions for us

- What (R, B, C), Λ and E_gap does the best public `dfthcsos` entry use,
  and is its ~13× gain from the factorization, the circuits, or both?
- How low can Λ go under the verifier's accuracy checks? (Paper 0 says
  the floors at 49.0 and 3.914898 Ha are there to rule out degenerate
  factorizations that game λ_eff; they are guards, not targets.)
- Which lookup-table construction minimises Toffolis × qubits for
  76 + R·B rows of 75 words, under the 128-qubit cap?
