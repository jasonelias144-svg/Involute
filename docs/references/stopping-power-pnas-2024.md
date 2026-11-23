# Paper 3: Quantum computation of stopping power for inertial fusion target design

Rubin, Berry, Kononov, Malone, Khattar, White, Lee, Neven, Babbush &
Baczewski, *PNAS* 121(3), e2317772121 (2024).
https://doi.org/10.1073/pnas.2317772121. Open access, CC BY-NC-ND 4.0.
Read in full (main text, 12 pages, and references; the SI appendix, which
holds the detailed costings, is not in our copy).

## What it does

Stopping power is the rate at which a material takes kinetic energy from a
charged particle passing through it. In inertial confinement fusion the
fuel passes through *warm dense matter* (too hot and dense for standard
theories), where stopping power is a key uncertainty in target design.
Classical first-principles calculations (time-dependent density
functional theory, TDDFT) cost hundreds of millions of CPU hours a year
and are mean-field approximations.

The protocol:

1. Represent the electrons and the projectile in **first quantization**
   on a plane-wave grid: each particle's momentum held in qubits
   (n_p bits per dimension for electrons, n_n bits for the projectile).
   About 3ηn_p + 3n_n system qubits.
2. Prepare the electrons in a thermal-like initial state; the projectile
   as a Gaussian wave packet moving through them.
3. Evolve in time, by either of two methods (below).
4. Measure the projectile's kinetic energy at 10 times; the slope of
   kinetic energy against time is the stopping power. Each time point
   needs repeated runs (N_s ≈ 50 to 100 samples).

The projectile is treated quantum mechanically (no Born–Oppenheimer
approximation). The Hamiltonian has kinetic terms T (electrons,
projectile, and a cross term from the central-momentum frame), electron–
nucleus terms U and electron–electron terms V, the potentials going as
1/‖k_ν‖² in momentum space.

### Method 1: qubitization with quantum signal processing (QSP)

Extends the first-quantized block encodings of Su et al. (2021, their
ref. 76): new state preparations for the projectile, new 1-norms λ, and
amplitude amplification of the potential's state preparation (one round
raises the success probability p_ν, slightly under 1/4, to
sin²(3 arcsin √p_ν), slightly under 1). With that amplification the cost
is lower for every system studied. The block encoding's cost is
dominated by controlled swaps of each electron into a working register
(their subroutine C4), by an order of magnitude or more; the paper judges
it unlikely to improve within this representation.

### Method 2: an eighth-order product formula on a real-space grid

Alternate three steps: (1) compute the potential energy in the position
basis and phase by it; (2) the kinetic energy in the momentum basis and
phase by it; (3) a quantum Fourier transform between the bases. Step 1
dominates: η(η − 1)/2 pairs of electrons, each needing an **inverse
square root** of the squared distance.

**The inverse square root (the `invsqrt` task's origin).**

- Newton–Raphson alone (Jones et al. 2012, their ref. 90), claimed to
  reach 32 bits in five iterations, was found accurate only when the
  starting value is close: one part in 2³² over a range of less than a
  factor of 5 in the argument.
- Their hybrid: **QROM function interpolation with a cubic polynomial**
  (Sanders et al. 2020, ref. 91), then **one Newton–Raphson step**. Two
  interpolation points within each factor of 2 of the argument give a
  relative error of about one part in 4 × 10⁸ (about 2⁻²⁸·⁶) over the
  full range.
- The Newton step is generalised to compute b/√x instead of 1/√x, which
  saves multiplying the potential by the product formula's coefficient.
- **Cost: 2137 + 4n² + 19n Toffolis for n bits** (Eq. 27), including the
  three multiplications and two subtractions of the Newton step. Details
  in SI section V, not in our copy.
- Per exponential, about **2,395 η(η − 1)/2 Toffolis**, that is 2,395
  per pair, which matches Eq. 27 at n = 6: n is the bits per grid
  dimension (n_p = 6 in Table 1; paper 0 confirms n_p = 6 for these
  estimates). So the constant 2,137, from the interpolation and the
  Newton step at fixed working precision, is almost nine tenths of the
  cost.

**The number of steps.** From the Trotter error bound of Low, Su, Tong &
Tran (2022, ref. 92), r ≈ t^(1+1/k) (‖τ‖₁ + ‖ν‖₁,[η])^(1−1/k) (ξ ‖τ‖₁
‖ν‖₁,[η] η/ε)^(1/k) for an order-k formula. The constant ξ was found
numerically, by a power method on the spectral norm of the difference
between the product formula and the exact evolution (systems up to 64
orbitals, 128 qubits, 2 to 4 particles): ξ = 3.4 × 10⁻⁸ for N = 64,
η = 4. Their bespoke eighth-order formula needs 17 exponentials per step.

### Measuring the kinetic energy

- **Monte Carlo sampling** (standard quantum limit): 10¹ to 10³ samples
  for 0.1 eV/Å (≈ 0.002 atomic units) in the stopping power, growing with
  the projectile's speed; 10¹ to 10² expected in practice; ten times
  fewer at 0.5 eV/Å.
- **Kothari–O'Donnell mean estimation** (Heisenberg scaling, O(σ/ε)
  calls instead of O(1/ε²)): larger constant factors; the crossover lies
  just beyond the precision this application needs, so plain sampling
  wins here.
- The cost model was built in Cirq-FT (the predecessor of Qualtran).

## Numbers to check against

Table 1, the three systems (np = bits per grid dimension):

| System | Volume (a₀³) | η electrons | r_s (a₀) | E_cut | N^(1/3) | np |
|---|---|---|---|---|---|---|
| Alpha + hydrogen, 1 g/cm³ | 2,419.7 | 218 | 1.383 | 2,000 eV | 53 | 6 |
| Proton + deuterium, 10 g/cm³ | 3,894.8 | 1,729 | 0.813 | 2,000 eV | 63 | 6 |
| Proton + carbon, 10 g/cm³ | 861.3 | 391 | 0.807 | 1,000 eV | 27 | 5 |

Table 2, block encodings (QSP; projectile wave packet σ_k = 6 a.u.,
n_n = 8 bits for every system):

| System | M_proj / M_H | k_proj at 4 a.u. | Block encoding (Toffolis) | Logical qubits | λ |
|---|---|---|---|---|---|
| Alpha + hydrogen | 3.9726 | 29,376 | 2.498 × 10⁴ | 5,650 | 1.745 × 10⁶ |
| Proton + deuterium | 1 | 7,344 | 1.423 × 10⁵ | 33,038 | 8.820 × 10⁷ |
| Proton + carbon | 1 | 7,344 | 3.836 × 10⁴ | 8,841 | 7.728 × 10⁶ |

(The text extraction scatters this table; we assigned the values by
their columns. k_proj = 7,344 is 4 × 1,836, the proton's mass in atomic
units times 4, which fixes that column.)

Table 3, the whole protocol (10 time points from t = 1 to 10, infidelity
0.01, 50 samples each):

| System | η | QSP Toffolis | Product formula Toffolis | QSP qubits | Product formula qubits |
|---|---|---|---|---|---|
| Alpha + hydrogen (50%) | 28 | 2.796 × 10¹⁴ | 1.124 × 10¹³ | 1,749 | 2,666 |
| Alpha + hydrogen (75%) | 92 | 1.017 × 10¹⁶ | 3.069 × 10¹⁴ | 3,309 | 3,902 |
| Alpha + hydrogen | 218 | 9.960 × 10¹⁶ | 1.399 × 10¹⁵ | 5,650 | 6,170 |
| Proton + carbon | 391 | 1.113 × 10¹⁸ | 1.074 × 10¹⁶ | 8,841 | 9,284 |
| Proton + deuterium | 1,729 | 1.061 × 10²⁰ | 2.079 × 10¹⁷ | 33,038 | 33,368 |

Headline: about 10¹⁷ Toffolis with QSP or 10¹⁵ with the product formula
for the full alpha-in-hydrogen problem, about 10³ logical qubits for the
system (plus ancillas), and about 10¹³ for a 29-particle benchmark.
Roughly the qubits of FeMoco or P450 simulations and a hundred times the
Toffolis. The competition's overview takes the same 218 electrons:
218 × 217 / 2 = 23,653 pairs per step, which we checked.

## What bears on our task

**Our reading.**

- The `invsqrt` task is the one subroutine this paper identifies as the
  most expensive step of the product formula: for each pair of
  electrons, phase by 1/√x of the squared distance x. Our circuit runs
  23,653 times per exponential, 17 exponentials per step, for many steps.
  A saving per call multiplies through the whole simulation.
- **The paper's recipe is the reference circuit's recipe:** a lookup
  (QROM) for a first guess, then Newton–Raphson. The overview says the
  reference "follows the same recipe". The paper's own numbers: one cubic
  interpolation step and one Newton step, about 2,137 Toffolis of fixed
  cost.
- **Where savings might be.** The paper tried variants (how the
  interpolation is done, how many Newton steps) and chose one; its own
  text calls the product-formula estimates "loose" and expects further
  improvement. Choices to revisit for the competition's precision (2⁻²⁴
  relative, coarser than the paper's 4 × 10⁻⁸ ≈ 2⁻²⁸·⁶):
  - the polynomial degree and the number of interpolation points per
    octave (a lower degree with more points trades Toffolis for a
    larger lookup);
  - the number of Newton steps against the quality of the first guess;
  - the working width of each multiplication, which need not be the
    final precision throughout;
  - **the competition's task is a phase, not a value.** The paper
    computes b/√x into a register and then phases by it; the competition
    only asks for the phase, so the last multiplication can perhaps be
    folded into phase gates, and the value need never be complete
    (measurement-based uncomputation of the scratch).
- **Precision in the score.** The task fixes the relative error at
  2⁻²⁴, and costs Q × (Toffolis + T/4). Every bit of working width costs
  both qubits and Toffolis, so the score rewards the narrowest arithmetic
  that still passes.

## Open questions for us

- The reference circuit is described in paper 0 (two cubic pieces, one
  Newton step, n_p = 10, 7,735 Toffolis; `agentic-compilation-2026.md`).
  What does the best public circuit (37 qubits) do differently? To find
  out from the circuit itself.
- Can the phase be applied from a partial result, with the rest of the
  Newton step folded into the phase rotation?
- SI section V has the paper's detailed accounting; it is worth fetching
  (it is public with the article).
