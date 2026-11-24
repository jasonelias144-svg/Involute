/-!
# Gemini's invsqrt theorems, integer-level statements, checked in Lean 4 (core only)

Statements are ours, written from Gemini's record; the ideas are Gemini's.
-/

/-! ## Theorem 9 (in-place fractional-guard uncomputation)

A register (N, G) of b + 2 bits holds 4n (N = n, the guard G = 00). The rounded
value to remove is 4n + r with r ∈ {1, 2, 3}, never 0 (Gemini's Theorem 8 interior
guarantee). Subtracting it modulo 4M (M = 2^b) leaves N all ones and G = 4 - r; so
X on every wire of N clears N, and adding r to G modulo 4 clears G. -/
theorem guard_subtract (M n r : Nat) (hn : n < M) (hr1 : 1 ≤ r) (hr3 : r ≤ 3) :
    (4 * M + 4 * n - (4 * n + r)) / 4 = M - 1 ∧ (4 * M + 4 * n - (4 * n + r)) % 4 = 4 - r := by
  omega

theorem guard_clear (r : Nat) (hr1 : 1 ≤ r) (hr3 : r ≤ 3) : (4 - r + r) % 4 = 0 := by
  omega

/-! ## Theorem 2 (collision-free cyclic wrap for band widths 6 to 10)

A band of W wires is rotated by k mod W, for shifts k = 0 … 10. The bit of original index m
then carries weight index m + k and sits in slot (m + k) mod W. Gemini's count: slot s needs
one rotation per distinct weight index that can land there; slots with s + W ≤ 9 need 3, the
others 2, for W + 10 rotations in all. Checked by evaluation for every W from 6 to 10. -/

def weightsAt (W s : Nat) : List Nat :=
  ((List.range W).flatMap fun m => (List.range 11).map fun k => m + k)
    |>.filter (fun i => i % W == s) |>.eraseDups

def rotations (W : Nat) : Nat :=
  ((List.range W).map fun s => (weightsAt W s).length).foldl (· + ·) 0

theorem cyclic_wrap_count :
    ((List.range 5).map fun j => rotations (j + 6)) = [16, 17, 18, 19, 20] := by
  decide

theorem cyclic_wrap_per_slot :
    ((List.range 5).all fun j =>
      let W := j + 6
      (List.range W).all fun s =>
        (weightsAt W s).length == (if s + W ≤ 9 then 3 else 2)) = true := by
  decide

#print axioms guard_subtract
#print axioms cyclic_wrap_count
#print axioms cyclic_wrap_per_slot

/-! ## Theorem 8 (quarter-unit Feistel inversion), over the integers

With α = p/q (p ≥ 2q > 0) and D = ⌊α n⌋, i.e. q(αn) − q < qD ≤ q(αn), the
recovered value D/α + 1/2 + 1/(2α) lies in (n + 1/4, n + 3/4]. Multiplied through
by 4p > 0, with a = p·n and c = q·D: 4a + p < 4c + 2p + 2q ≤ 4a + 3p. -/
theorem quarter_unit (p q n D : Int) (_hq : 0 < q) (hp : 2 * q ≤ p)
    (h1 : p * n - q < q * D) (h2 : q * D ≤ p * n) :
    4 * (p * n) + p < 4 * (q * D) + 2 * p + 2 * q ∧
      4 * (q * D) + 2 * p + 2 * q ≤ 4 * (p * n) + 3 * p := by
  generalize p * n = a at *
  generalize q * D = c at *
  omega

#print axioms quarter_unit
