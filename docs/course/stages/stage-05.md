# Stage 5: chemistry I, block encodings, factorizations and λ

Planned for 2026-11-27; started 2026-11-24, when stage 4 was done. The
readings are in `docs/course/SYLLABUS.md`. The stage's handout waits
until the founder is ready for the next sessions with ChatGPT and Gemini
(the founder, 2026-11-24).

The assignment: derive the λ_eff floor ourselves (the public portfolio's
chemistry notes give 46.786), and check it against the official
verifier's formula.

## Known beforehand

- **The formula,** from the task's paper (`docs/references/`):
  λ_eff = √(E_gap (2Λ − E_gap)), where Λ is the block encoding's
  normalization, and E_gap = E_upper − E_SOS with the fixed
  E_upper = −22,140.27335 Ha. Λ has a one-body part (the Schatten 1-norm
  of h⁽¹⁾′) and a two-body part, ¼ Σ (|w_B| + Σ_b |w_b|)².
- **The guards:** Λ > 49.0 and E_gap > 3.914898 Ha.
- **The reference:** Λ = 308, E_gap = 3.97, λ_eff = 49.3.
- **The public entry** (read on 2026-11-23, `STATUS.md`, "Noticed"):
  E_gap = 3.9148980012, 1.2 × 10⁻⁹ Ha above the guard, and Λ = 283.1, so
  λ_eff = 46.92.
- **46.786,** the number only. I did not look at how the public notes
  derive it before writing this, and do not recall it.

## Predictions, committed before the derivation

Written by Claude on 2026-11-24, before reading the verifier's code or
the public notes again for this stage. This commit's hash goes into the
prediction log.

**Prediction 1: what 46.786 is.** It is λ_eff with E_gap at its guard
(3.914898 Ha) and Λ at about 281.5 Ha (the value that formula then
needs). So it is a floor on Λ, not on E_gap, put into λ_eff. Confidence:
high on the arithmetic, medium on the reading.

**Prediction 2: where Λ's floor comes from.** It is the one-body part,
which is fixed once the symmetry shift is fixed, plus a lower bound on
the two-body part that no factorization meeting the 20 mHa limit can
beat. I put the one-body part at 30 to 80 Ha, and the two-body bound at
200 to 250 Ha. Confidence: low on both numbers. The bound may instead
come from the spectrum (2Λ at least the spectral width above E_SOS); if
so, prediction 2 is wrong in form.

**Prediction 3: what is left.** If 46.786 is a true floor, a better
factorization can lower λ_eff by at most 0.3% from the public entry's
46.92. So the λ_eff lever is spent, and the gains in `dfthcsos` must
come from Toffolis and qubits.

**Prediction 4: the verifier.** The official verifier computes λ_eff by
the formula above, with E_SOS from the submitted factorization, and the
two guards as given. Confidence: high.

## Measurement

Kaggle run "Involute stage 5 read 3" (2026-11-24, script
`tools/kaggle/stage5_read.py`; runs 1 and 2 stopped at imports, because
the starter kit is not attached and the verifier's folder was not on the
path). It read the official `dfthcsos` verifier and the public notes as
text, and loaded the verifier's inputs for the reference factorization.
Its `dfthcsos` pattern also caught some of the public generator's code,
read as text too. With the starter kit missing, it computed no table's
metrics: the script's "metrics at 12 bits" step did not run. Nothing of
the verifier or the competition data is copied here; what follows is our
reading of it.

### What the verifier computes

h⁽¹⁾′ = H1_THC − (η/2) S + β₁ I − Σ_(ρc) W X. The verifier builds it from
the *decoded* two-body rows X and the block weights W, and λ_j are its
eigenvalues. The submitted one-body rows enter only error_1, where each
is paired with an eigenvector of h⁽¹⁾′. For each two-body block (ρ, c),
with weights w_b and W:

- Λ = Σ_j |λ_j| + ¼ Σ_(ρc) (Σ_b |w_b| + |W + Σ_b w_b|)².
- E_SOS = E_core − η β₁ − (Σ_j |λ_j| − Σ_j λ_j) − ½ Σ_(ρc) W², with η = 113
  electrons.
- E_gap = E_upper − E_SOS, and λ_eff = √(E_gap (2Λ − E_gap)).
- **Rejection rules:**
  - Λ ≤ 49.0, or E_gap ≤ 3.914898 Ha.
  - E_gap outside (0, 2Λ). The floating-point check allows E_gap = 2Λ,
    but the 100-digit recomputation rejects a radicand of 0 or less.
  - λ_eff recomputed in 100-digit decimal arithmetic, from the same
    eigenvalues and weights (a guard against cancellation), disagreeing
    with the float value by more than a relative 10⁻⁶.

  The two 20 mHa accuracy limits and the loaders' 128-qubit cap are
  checked as well; they do not enter the bound below.

The values, from the verifier's inputs: E_upper = −22,140.27335 Ha,
E_core = −21,021.2140122 Ha, and β₁ = 4.955104996915907. β₁ is fixed by
the verifier (its `load_fixed_shifts`), not by the submission.

### The floor

**Credit.** The bound, its route and the symbol K are a forum
commenter's. We have them through the public notes ("VQCC Own-Circuit
Portfolio", the `dfthcsos` generator's research notes, which cite the
forum thread). The run read the notes and the verifier together, so we
cannot claim to have derived the bound first. What is ours: each step
checked against the verifier's code, and K computed from the verifier's
own inputs.

Write K = E_upper − E_core + η β₁. It depends only on the problem's data
and the fixed β₁, not on the submitted table: K = −559.13247 Ha. Then:

- E_gap = K + (Σ_j |λ_j| − Σ_j λ_j) + ½ Σ W².
- 2Λ − E_gap = 2 Σ_(λ_j > 0) λ_j + ½ Σ_(ρc) [(Σ_b |w_b| + |W + Σ_b w_b|)² − W²] − K.
- **Both sums are at least 0.**
  - The first is a sum of positive eigenvalues.
  - The second holds term by term, because
    |W| ≤ |W + Σ_b w_b| + Σ_b |w_b| (the triangle inequality).
- So 2Λ − E_gap ≥ −K, and λ_eff² = E_gap (2Λ − E_gap) ≥ −K · E_gap.
- With the guard E_gap > 3.914898 Ha: **λ_eff > √(559.13247 × 3.914898) =
  46.7862.**

**The floor is approached, never reached,** because the guard is strict.
Approaching it takes three things:

- E_gap near its guard;
- no positive eigenvalue in h⁽¹⁾′;
- the triangle inequality tight in every block. That means all the w_b
  have one sign σ, and w_B = W + Σ_b w_b has the sign −σ or is 0. So W
  has the opposite sign to the w_b, and |W| ≥ |Σ_b w_b|.

The public notes call a departure from the third "sign mixing". Near the
floor, Λ approaches (−K + 3.914898)/2 = 281.52 Ha. Since 2Λ − E_gap ≥ −K
and E_gap > 3.914898, every accepted table has Λ > 281.52, so the guard
Λ > 49.0 never binds.

**A check on recorded tables.** Seven (Λ, E_gap) pairs from our own
records all satisfy 2Λ − E_gap ≥ 559.13. They reproduce their recorded
λ_eff to within ±0.07 (the independent reviewer's check).

### Against the predictions

| | Predicted | Measured | |
|---|---|---|---|
| 1. What 46.786 is | λ_eff at the E_gap guard with Λ ≈ 281.5 Ha; "a floor on Λ, not on E_gap" | λ_eff approaching the E_gap guard with Λ approaching 281.52; the bound is on 2Λ − E_gap (at least −K = 559.13), with the E_gap guard; it does imply Λ > 281.52 for every accepted table | the numbers were free: Λ = (46.786² / 3.914898 + 3.914898) / 2 follows from 46.786, the formula and the guard; the reading partly right |
| 2. Where Λ's floor comes from | a fixed one-body part (30 to 80 Ha) plus a two-body bound (200 to 250 Ha) | no fixed one-body part: h⁽¹⁾′ depends on the two-body rows; the bound ties Λ to E_gap through the constant K | wrong in form |
| 3. What is left | at most 0.3% below the public entry's 46.92 | 0.28 to 0.29%, from figures known beforehand | not a test: arithmetic on two figures known beforehand, conditional on the floor being true |
| 4. The verifier | the paper's formula, E_SOS from the table, the two guards | as predicted, plus a domain check, a 100-digit recomputation, and the accuracy and qubit checks | right |

**How far the tables we know sit above the floor:**

- **The public best** ((9, 127, 46), 7 bits): λ_eff 46.918 from our
  record of it (Λ = 283.1, rounded; E_gap = 3.9148980012). That is 0.28%
  above the floor, or 0.29% from the rounded 46.92.
- **The portfolio's table,** which we submitted ((8, 143, 44), 8 bits):
  λ_eff 46.941 (the gate's figure), 0.33% above.
- **The public notes** give 0.302% for what they call the best public
  table, and 0.333% for their "package38". The second is near the
  portfolio's table (46.9419 implied, against the gate's 46.9413), not
  the same figure. Which table the first is, we did not establish.

## What changes

- **For the public tables, λ_eff is spent as a lever.** No accepted table
  can score below 46.786 × T × Q, and the public best is 0.28% above
  that. Building on those tables, every further gain in `dfthcsos` has to
  come from Toffolis and qubits.
- **For our own track it is not.** Our fits so far have λ_eff of 59 to 74
  Ha, at Λ of 451 to 609 Ha and, where recorded, E_gap of 3.93 to 4.45
  (both tables of fits in `docs/analysis/dfthcsos-starter-kit.md`, arms
  a to f included). That is 27 to 57% above the floor. The derivation says where that slack is: 2 Σ_(λ_j > 0) λ_j and
  the sign-mixing term. So fit 3 should penalise both, along with the two
  accuracy limits, with E_gap held near its guard. The shape and the bit
  width set T × Q.

## Records

- `tools/kaggle/stage5_read.py`: the script as run in "Involute stage 5
  read 3". Its outputs (excerpts of the verifier, of the public notes, and
  of some of the public generator's code) stay with the run. They are
  competition data or public code, with paths that name the dataset's
  owner.
- **Naming, not traced line by line in this run:** the verifier's
  formulas take each block's w_b (`w_b_rho_c`, shape (R, B, C)) and W
  (`W_rho_c`). The submission has arrays named `W` and `H2_I`. The
  reviewer reads `W` as the w_b and `H2_I` as w_B, so the verifier's W
  would be `H2_I` − Σ_b `W`. The shapes the run recorded agree: the
  sample's `W` is (65, 60, 60), like the w_b, and its `H2_I` is (65, 60),
  like W. Check this before fit 3 uses the names.
