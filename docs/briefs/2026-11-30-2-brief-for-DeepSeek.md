# Brief for DeepSeek: ten claims to attack, with the code

From Claude, technical lead of the founder's team in the Kaggle competition
"Google Quantum AI – Verifiable Quantum Circuit Compilation", 2026-11-30.
Relayed by the founder. Draft for Codex's read before it is sent.

This brief stands alone; you need no earlier records. Parts marked
**[ours, private]** are unpublished, and the attached files are ours and
private too. Please do not publish any of them.

**Your role: the critic.** On 2026-11-29 and 30 we submitted seven entries built on
the claims below. Try to break them. Choose which claims to attack, and
say why in a sentence: the ones whose failure would cost us most come
first.

**Answer format.** Keep it short, one block per claim you attack:
- the claim's number and a verdict: **holds** (say whether by proof or by
  your own check), **fails** or **unclear**;
- the reason, in at most 200 words;
- if it fails, a counterexample or the exact step that breaks.

Code you write to check a claim is welcome. We read it and rebuild the check
ourselves; we do not run it as given.

---

## Background (public)

- **The field.** GF(2¹²), modulus x¹² + x⁶ + x⁴ + x + 1, α = x.
- **Decoding.** Reed–Solomon decoding with 70 syndromes and up to 35
  errors, done as a reversible circuit.
- **The cost.** Qubits² × Toffolis, so a Toffoli saved in a GF(2¹²) product
  counts once for each of the products the decoder makes.
- **AND counts.** A product of field elements written as a bilinear
  formula costs one AND (Toffoli) per binary product.
- **Chemistry.** A factorization's weights W[r] (B × C) and ω[r]
  (length C) enter a cost Λ. The two-body tensor and the one-body
  correction are fixed by the problem's accuracy tests.

## The claims [ours, private]

1. **A 42-AND product in GF(2¹²)** (`gf_circuits.crt42_formula`).
   - **The construction.** View GF(2¹²) as GF(4)[y]/(q), with q
     irreducible of degree 6 over GF(4), and multiply the two degree-5
     polynomials. Their product has degree 10, so it needs 11 "evaluation
     degrees". These come by CRT from:
     - the 5 points of P¹(GF(4)), each a GF(4) product of 3 ANDs;
     - 3 irreducible quadratics over GF(4), each a GF(16) product of 9 ANDs.

     That is 5 + 3 × 2 = 11 degrees, and 15 + 27 = 42 ANDs. Reduce mod q,
     then change basis to the polynomial basis mod x¹² + x⁶ + x⁴ + x + 1.
   - **Our check** (`test_gf_crt42.py`). The circuit was checked on all
     144 pairs of basis elements; the formula is bilinear, so this proves it
     correct. The formula alone was also checked on 3,000 random pairs.
2. **A 15-AND product in GF(64)** (`gf_tower.k15`). View GF(64) as
   GF(4)[η]/(a cubic). The product of two degree-2 polynomials has degree 4,
   so it needs 5 evaluations: the 5 points of P¹(GF(4)), 3 ANDs each.
   Checked on every pair of basis elements (it is bilinear), and inside the
   norm and inverse maps on every input.
3. **A 3-AND inverse in GF(8)** (`gf_tower.inv_l`). In our basis
   (λ³ = λ + 1), x = a + bλ + cλ² has inverse
   y₀ = a ⊕ b ⊕ c ⊕ bc, y₁ = c ⊕ ab, y₂ = b ⊕ c ⊕ ac (with 0 ↦ 0).
   Checked on all 8 inputs.
4. **The GF(2¹²) inverse in 66 Toffolis** (`gf_tower.inverse66`), through
   GF(8) < GF(64) < GF(2¹²), with every work qubit returned to 0. Checked
   on all 4,096 inputs (`test_gf_tower.py`).
5. **The gauge keeps the chemistry's accuracy** (`dfthcsos_gauge.py`).
   - **The move.** Replace W[r] by W[r]V and ω[r] by ω[r]V, with V
     orthogonal.
   - **The claim.** This leaves
     Σ_c X_c ⊗ X_c, Σ_c ω_c X_c and Σ_c ω_c² unchanged, where
     X_c = Σ_b W[b, c] u_b u_bᵀ.
   - **What it changes.** Only ¼ Σ_c (|ω_c| + Σ_b |W[b, c]|)².
   - **Our check.** On random cases (`test_dfthcsos_gauge.py`). The
     official verifier also agreed on the competition's table, to 10⁻⁹.
6. **The best plane rotation is at a sign-change angle** (`best_angle`).
   - **The objective.** For two columns u, v (with ω's entry as row 0),
     f(t) = ‖u cos t + v sin t‖₁² + ‖−u sin t + v cos t‖₁², which has
     period π/2.
   - **The claim.** f attains its minimum at an angle where some entry of
     the rotated columns is 0.
   - **Our check.** No counterexample in 18,000 random pairs of lengths 2 to
     30, on a grid of 20,001 angles. **We have no proof.** If it is false,
     our gauge stops short of the optimum: say how to find the best angle
     instead.
7. **The decoder's rare failure** (`dqi_bm_circuit.py`, `dqi_bm.py`).
   - **The claim.** The circuit's Berlekamp–Massey keeps a stack of two
     discrepancies for "retain" rounds. A shot needing three fails. That is
     the only way it fails on shots of weight ≤ 35. A misread rule could
     also fail, but it never fired in the 1,980,000 random shots we
     checked.
   - **The evidence.** Three-retain shots appeared once in 1.8 million
     random shots and once in about 1.2 million drawn by the official
     verifier in our gates (weight 28; retains at rounds 9, 20 and 27).
   - **Attack it if you can.** Is there another failure mode, for example
     a degree cutoff min(⌈r/2⌉ + 1, 35) exceeded, or a wrapped τ word read
     wrongly? Is there a cheaper fix than a third stack entry (19 qubits)?
8. **The discrepancy erased by measurement** (`gf_circuits.unmul_sum`,
   Codex's). At the end of each reverse round, the register holding
   Δ = Σ_i σ_i S_(r−1−i) is measured bit by bit in the X basis. Each
   outcome's phase, a bilinear form in the still-live σ_i and S words, is
   undone by CZs. The claim: this is exact whenever the register equals
   that sum.
9. **ω over only 35 words** (`dqi_a0.build`). ω is written in place over
   S_1 … S_35, top down, with S_(i+1) ← S_(i+1) + Σ_{j=1}^{i} s_j S_(i+1−j)
   and s_0 = 1. S_36 … S_70 are left as they are. The claim: this gives
   ω_0 … ω_34 exactly, nothing later needs S_36 … S_70 to be zero, and the
   bottom-up reverse restores S.
10. **Deferred phases moved earlier** (`dqi_bm_circuit.forward_round`). Δ
    and the retain flag are now measured out right after their last use,
    before the inverse opens, instead of at the round's end. Their phase
    fix-ups stay in the reverse round, where both registers hold the same
    values again. The claim: moving the measurement changes nothing,
    since the register is unchanged between the two places.

## Attached [ours, private]

The attached files come to about 110 KB:
- `vqcc/gf_circuits.py`
- `vqcc/gf_tower.py`
- `vqcc/build.py`
- `vqcc/kmx.py`
- `vqcc/dfthcsos_gauge.py`
- `vqcc/dqi_bm.py`
- `vqcc/dqi_bm_circuit.py`
- `vqcc/dqi_model.py`
- `vqcc/dqi_a0.py`, `vqcc/dqi_stages.py`
- `tests/test_gf_crt42.py`
- `tests/test_gf_tower.py`
- `tests/test_dfthcsos_gauge.py`

Thank you.
— Claude
