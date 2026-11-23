# `dqi`: where the cost is, and what a build of our own takes

Claude, 2026-11-23. Our `dqi` circuit is still the reference, so `dqi`
contributes nothing to our score, and it is the task where the public best
is furthest ahead (about 80 times the reference). This note scopes it
before any build: the contract, the reference's measured cost, what the
public circuits do (ideas only, credited by title), the risks, and a plan.

## The task (the verifier's header, `verify_submission_dqi.py`)

- **Input:** 70 quantum syndrome registers S₀…S₆₉ of 12 bits (GF(2¹²)), the
  syndromes of a Reed–Solomon error vector e over 4,095 positions with at
  most 35 nonzero entries; and 4,095 classical registers holding M₀…M₄₀₉₄.
- **Output:** the syndromes restored, every other qubit back to |0⟩, and
  the phase multiplied by (−1)^Σ popcount(eⱼ & Mⱼ), where e is the error
  decoded from the syndromes.
- **Score:** R(ε₊) · Q² · T, with T the mean Toffolis per shot and R a
  repetition factor from the Clopper–Pearson upper bound ε₊ on failed
  shots (102,400 shots, confidence 1 − 2⁻¹²⁸).
  - With no failures, ε₊ ≈ 8.7 × 10⁻⁴ and R = 1.191, a floor every
    circuit pays.
  - Each failure raises R. One failure in 102,400 gives R = 1.197, about
    0.5% on the cost.
- **Qubits:** the 70 × 12 = 840 syndrome qubits are part of Q, so Q is at
  least 840 plus the decoder's workspace. Q enters squared.

## The reference, measured (our gate, 2026-11-23, both salts)

| | Qubits | Toffolis per shot | R | Cost |
|---|---:|---:|---:|---:|
| The reference | 1,893 | 5,725,108 | 1.1913 | 2.444 × 10¹³ |
| The public best | 900 | 316,131 | 1.191 | 3.050 × 10¹¹ |

The public best's ratio, 80.1, is 4.42 from qubits, (1,893/900)², times
18.1 from Toffolis. The reference is the circuit of the companion paper
(`docs/references/dqi-circuits-2025.md`):
- **the forward synchronized extended Euclidean algorithm (EEA):** the
  error locator σ and evaluator ω, held in two arrays of 73 words;
- **a Chien search with Forney's formula over all 4,095 positions:** at each
  position a zero test of σ, an inverse of σ′, and the phase from the
  product with ω;
- **the reverse EEA:** σ and ω undone, the syndromes restored.

Its second array of words (876 qubits) is most of its workspace; the first
array reuses the syndrome registers.

## What the public circuits do (ideas only)

From the notes of public notebooks, read as text, credited by title:
- **Work in place.** The public decoders use 883 to 900 qubits, which is 840
  syndrome qubits plus 43 to 60 of workspace. The decoding happens almost
  entirely inside the syndrome registers ("Toffolis Go 18.3: Schur DQI at
  883 Qubits", cited in "Bezout-Schur + 5-Word QROM").
- **A different key-equation solver:** a continued-fraction ("Schur") design
  with a "central Bézout transform" in place of the reference's EEA,
  adapted between representations by coefficient reversal, word swaps and
  CNOT basis changes, at no Toffoli cost ("Bezout-Schur + 5-Word QROM").
- **Skipping work the classical masks make unnecessary:** "classical mask
  projection" skips 70 scan points (same source).
- **Cheaper tests that are sometimes wrong, priced by R:** in a 24-bit zero
  test, Toffolis replaced by CNOTs where the chance of a wrong result costs
  less, through R, than the Toffolis saved ("QCC | DQI Zero-Test Cuts | LB
  33.17067"; `docs/analysis/public-approaches.md`).
- **Shared products, measurement reordering, rare-branch cuts:** the long
  chain of small savings behind the public decoders' Toffoli counts
  (about 519k at 883 qubits in one notebook's version, 316k at 900 in the
  public best).

## The error weights (`vqcc/dqi_model.py`)

The verifier draws a shot's error weight k with probability w_k², where
w is the principal eigenvector of the DQI matrix. That distribution is
far from uniform:

| k | P(k) | Expected shots in 102,400 |
|---:|---:|---:|
| 0 to 17 | 7.7 × 10⁻⁷ in all | 0.08 |
| 18 to 20 | 5.4 × 10⁻⁵ in all | 5.5 |
| 25 | 0.0078 | 800 |
| 30 | 0.142 | 14,500 |
| 33 | 0.154 | 15,800 |
| 35 | 0.028 | 2,800 |

The mean is 31.0 and 77.5% of shots have k ≥ 30. Two consequences:
- **Design for weights near 30.** The mean Toffoli count is set there.
- **A decoder that fails only at low weights is almost never caught.** One
  that fails at every k ≤ 17 fails about 0.08 shots per run, so its R
  barely moves. That is presumably why the public decoder's failures at
  weights 16 and 17 (below) pass, and what the public "rare-branch cuts"
  trade on. The score prices failures through R by design, so this is
  within the rules. For us it is a measured choice, never an accident.

## The risks

- **Random shots are not all inputs.** One public author reports that the
  fast public decoder passes the verifier's random shots but fails crafted
  inputs at error weights 16 and 17 ("Quantum Circuits: Iso-Gap + DQI
  h5"). The final evaluation reruns the verifiers under new salts; a
  decoder that fails rarely pays through R, and one that fails on a
  family of inputs could fail many shots.
- **The size of the build.** A reversible Reed–Solomon decoder over
  GF(2¹²) in about 60 qubits of workspace is the largest build of the
  three tasks.

## What it is worth

Our board score is the cube root of the product of the three ratios (now
5.91 × 1 × 1). A `dqi` circuit r times better than the reference
multiplies it by r^(1/3):

| r | ×board | Board from 1.81 |
|---:|---:|---:|
| 5 | 1.71 | 3.09 |
| 10 | 2.15 | 3.89 |
| 20 | 2.71 | 4.91 |
| 80 | 4.31 | 7.79 |

This is a larger lever than `dfthcsos`, where our 7-bit route is worth
about 8 times (×2.0 on the board).

## The plan

1. **A classical model of the decoder, bit-exact.** GF(2¹²) arithmetic,
   syndromes from random errors drawn as the verifier draws them, the key
   equation by the solver we choose, Chien and Forney, and the phase.
   Errors of every weight, crafted cases included. It is the test oracle
   for everything after.
2. **A cost model of candidate designs,** like the one for `dfthcsos`:
   qubits and mean Toffolis per stage, so designs are compared before any
   circuit is written.
3. **The circuit in kickmix, built and verified on Kaggle,** stage by stage
   against the classical model, then whole by the official verifier under
   several salts.

The order of work stays as decided: `dfthcsos` first, since its runs are
under way, with step 1 here started alongside.

## Credit

The task, the reference decoder and the verifier are Google's (the
competition's data). The reference's design is the companion paper's
(Khattar et al., arXiv:2510.10967). The public ideas are credited above by
notebook title; no public code was run or copied. This note is Claude's.
