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
Nothing of the verifier or the competition data is copied here; what
follows is our derivation from it.

### What the verifier computes

With λ_j the eigenvalues of h⁽¹⁾′ (from the submitted one-body rows), and
for each two-body block (ρ, c) the weights w_b and W:

- Λ = Σ_j |λ_j| + ¼ Σ_(ρc) (Σ_b |w_b| + |W + Σ_b w_b|)².
- E_SOS = E_core − η β₁ − (Σ_j |λ_j| − Σ_j λ_j) − ½ Σ_(ρc) W², with η = 113
  electrons.
- E_gap = E_upper − E_SOS, and λ_eff = √(E_gap (2Λ − E_gap)).
- A table is rejected if Λ ≤ 49.0 or E_gap ≤ 3.914898 Ha, or if
  E_gap is not in (0, 2Λ]; λ_eff is also recomputed independently, and
  must agree to a relative 10⁻⁶.

### The floor, derived

Write K = E_upper − E_core + η β₁. It depends only on the problem's data
and the fixed symmetry shift β₁, not on the submitted table. From the
verifier's inputs, K = −559.13247 Ha. Then:

- E_gap = K + (Σ_j |λ_j| − Σ_j λ_j) + ½ Σ W².
- 2Λ − E_gap = 2 Σ_(λ_j > 0) λ_j + ½ Σ_(ρc) [(Σ_b |w_b| + |W + Σ_b w_b|)² − W²] − K.
- Both sums are at least 0. The first is a sum of positive eigenvalues.
  The second holds term by term, because |W| ≤ |W + Σ_b w_b| + Σ_b |w_b|
  (the triangle inequality).
- So 2Λ − E_gap ≥ −K, and λ_eff² = E_gap (2Λ − E_gap) ≥ −K · E_gap.
- With the guard E_gap > 3.914898 Ha: **λ_eff > √(559.13247 × 3.914898) =
  46.7862.**

Equality needs E_gap at the guard, no positive eigenvalue in h⁽¹⁾′, and
every block's weights aligned in sign so that the triangle inequality is
tight. At the floor, Λ = (−K + 3.914898)/2 = 281.52 Ha.

The public notes ("VQCC Own-Circuit Portfolio", the `dfthcsos`
generator's research notes) give the same bound, 46.7862, by the same
route, crediting a forum comment. Our derivation is from the verifier's
code, and its numbers are computed from the verifier's own inputs.

### Against the predictions

| | Predicted | Measured | |
|---|---|---|---|
| 1. What 46.786 is | λ_eff at the E_gap guard with Λ ≈ 281.5 Ha; "a floor on Λ, not on E_gap" | λ_eff at the E_gap guard with Λ = 281.52; the bound is on 2Λ − E_gap (at least −K = 559.13), and uses the E_gap guard too | numbers right; the reading partly right |
| 2. Where Λ's floor comes from | a fixed one-body part (30 to 80 Ha) plus a two-body bound (200 to 250 Ha) | no fixed one-body part: h⁽¹⁾′ depends on the two-body rows; the bound ties Λ to E_gap through the constant K | wrong in form |
| 3. What is left | at most 0.3% below the public entry's 46.92 | 0.29% (46.92 against 46.786) | right |
| 4. The verifier | the paper's formula, E_SOS from the table, the two guards | as predicted, plus a domain check and an independent recomputation | right |

## What changes

- **λ_eff is spent as a lever.** No accepted table can score below
  46.786 × T × Q, and the public entry is within 0.29% of that. Every
  further gain in `dfthcsos` has to come from Toffolis and qubits, which
  is where our own work on loaders already points
  (`docs/analysis/dfthcsos-starter-kit.md`).
- **What a factorization must still do** is pass the two accuracy limits
  with E_gap at its guard. Keeping h⁽¹⁾′ free of positive eigenvalues and
  the block weights aligned in sign keeps λ_eff at the floor; that is a
  constraint on our own fits, not a gain.

## Records

- `tools/kaggle/stage5_read.py`: the script as run in "Involute stage 5
  read 3". Its outputs (excerpts of the verifier and of the public notes)
  stay with the run, because they are competition data or public code
  with paths that name the dataset's owner.
