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

To follow: the verifier's formula read as text, the public notes'
derivation, and the bound computed ourselves on Kaggle.
