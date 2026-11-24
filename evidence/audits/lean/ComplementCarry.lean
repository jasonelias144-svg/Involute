/-!
Gemini's complement-carry identity (their "Block-Gidney" adder), for every width.

With a block of width b (M = 2^b, but any M > 0 works), operands A, B < M and a
carry-in c ≤ 1, let S = (A + B + c) mod M be the block's sum after an in-place add.
Then the carry out of (M - 1 - S) + B + c equals the carry out of A + B + c.
So a saved inter-block carry can be recomputed from S, B and c, and erased.
-/

theorem complement_carry (M A B c : Nat) (hA : A < M) (hB : B < M) (hc : c ≤ 1) :
    (M ≤ (M - 1 - (A + B + c) % M) + B + c) ↔ (M ≤ A + B + c) := by
  by_cases h : A + B + c < M
  · rw [Nat.mod_eq_of_lt h]
    omega
  · have h2 : A + B + c - M < M := by omega
    have hs : (A + B + c) % M = A + B + c - M := by
      rw [Nat.mod_eq_sub_mod (by omega), Nat.mod_eq_of_lt h2]
    rw [hs]
    omega

/-! The bipolar parity identity behind Gemini's squarer: for bits u, v, with
σ = 2u - 1 and τ = 2v - 1, the product στ equals 2·(u XNOR v) - 1. Over the
integers, checked for all four cases. -/
theorem parity_product (u v : Bool) :
    ((2 * (if u then 1 else 0) - 1 : Int) * (2 * (if v then 1 else 0) - 1)) =
      2 * (if (u == v) then 1 else 0) - 1 := by
  cases u <;> cases v <;> decide

#print axioms complement_carry
#print axioms parity_product
