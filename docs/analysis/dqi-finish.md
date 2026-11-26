# The `dqi` decoder's finish, divided down: the census's last lead

Claude, 2026-11-26. The census (`docs/analysis/dqi-census.md`, section 7a)
closed four ideas and left one lead open. **The lead:** the finish's undo
costs 5,725 Toffolis against its forward's 1,752, so 3,973 more. It sits
beside a stretch where at least 15 work qubits are free. **The question:**
is there a saving of 2,000 Toffolis a shot or more there, with no new
construction?

**Answer: no. The lead is closed.** Each claim below is marked by how it
is known:
- **measured:** a count from our own trace or run;
- **read:** from the generator's source, read as text and never run by us
  outside Kaggle;
- **argued:** reasoning from the two.

**Evidence:**
- Our stage-4 trace, `evidence/runs/stage4-dqi-calls.jsonl`.
- The census's version-5 profile, `evidence/runs/census2-v5-profile.json`.
- The generator's source, read as text in the private Kaggle run "Involute
  dqi finish read". Version 1 ran `tools/kaggle/finish_read.py` at 3fc4334
  and version 2 at 041fa51. Each script is byte-identical to its commit
  (SHA-256 checked).
  - Both runs checked the published circuit first: SHA-256 `a31716fa…`,
    359,597 Toffoli-like gates.
  - All 630 source files matched the generator's manifest.
  - The source stays with the run; none of it is in this repository.

## 1. What the finish computes (read)

The finish works in a Chinese-remainder (CRT) basis.
- M is the product of 16 irreducible quadratics q₀ … q₁₅ over GF(2¹²).
- The finish computes K = D·H(M)X + M·H(D)X. Here D is a polynomial with
  36 coefficients, X holds 35 words, and H is a Hankel product.
- Modulo q_i, M is zero, so K ≡ D(α_i) · (H(M)X mod q_i). Here α_i is a
  root of q_i, so D(α_i) is an element of GF(2²⁴).

So in each of the 16 CRT coordinates, the finish multiplies a pair of
words by s_i = D(α_i).
- **The forward.** For each i:
  1. reduce D modulo q_i in place (`source_view`, CX gates only);
  2. multiply the pair X[2i], X[2i+1] in place by s_i. This is an
     out-of-place product (99 Toffolis), then a swap. The old value is
     measured out, and its phase is paid later.

  Three more coordinates (the "infinity" part) take a short Taylor
  product.
- **The undo.** The same 16 slots in reverse. Each is an in-place
  division by s_i, followed by the infinity part's division by D₃₅. The
  undo keeps that inverse and returns it to the caller
  (`emit_finish_closing_keep_inverse_d61a`).

## 2. Where the 3,973 goes (measured)

From the stage-4 trace:

| | Forward | Undo | Extra |
|---|---:|---:|---:|
| The 16 slots | 16 × 99 = 1,584 | 16 × 338 = 5,408 | 3,824 |
| The infinity part | 126 + 42 = 168 | 65 + 6 × 42 = 317 | 149 |
| **The finish** | **1,752** | **5,725** | **3,973** |

**The division's 338 Toffolis (read).** These come from the generator's
own comments on `emit_closing_subfield64`, its "Design 42" division:

| Part | Toffolis |
|---|---:|
| Product with the conjugate of s_i (24 bits) | 99 |
| The 12-bit norm N(s_i) | 42 |
| Both halves scaled by N⁶⁴ (two 12-bit products) | 84 |
| The 6-bit norm ν of N | 15 |
| ν inverted in place, giving μ | 21 |
| Four quarters scaled by μ (6-bit products) | 60 |
| ν computed again, to pay the measured μ's phase | 15 |
| That phase | 4 |

The parts sum to 340, against the 338 the trace measures. A later
upgrade (`designp4p_inverse_graph_erasure.py`) changes how the inverse is
erased, and is the likely difference. We did not count it.

The same division runs 41 times a shot (measured): 25 in the key
equation's undo (`fused_crt_synthesis.py`) and the 16 here. That is 13,858
Toffolis.

## 3. Why the lead closes

1. **The 16 divisions cannot share one inverse (read, argued).**
   - The sources are one polynomial's values at 16 points, s_i = D(α_i),
     with each point from a different quadratic.
   - No field automorphism or constant scale links them. If one did, a
     single inverse would serve every slot.
   - Montgomery's batch inversion, the usual way to share one, has two
     costs:
     - about three products for each inversion it saves;
     - the running products held at once.
   - Here an inversion is not dear next to a product. The division
     inverts only in GF(2⁶), at 21 Toffolis, where one product costs 15
     (60 / 4). So batching would spend about 45 for each 21 it saves.
   - It would also need the 16 running products of 6 bits, 96 qubits,
     held at once. So it would not pay even with the qubits.
2. **The division is the price of multiplying in place (argued).**
   - The forward measures out each pair's old value, so the only way
     back is to divide.
   - Keeping the old values instead would need 24 qubits per slot,
     through the scan that uses the products: 384 qubits for all 16.
   - At about 800 Toffolis a qubit (census, "The method"), that costs
     far more than the 3,824 it would save.
3. **The free qubits are mostly beside the undo, not in it (measured).**
   - In version 5's profile, the stretch with at least 15 free runs from
     instruction 80,165,000 to 82,210,000.
     - 380 of its samples fall in the scan's last call (393181).
     - 14 fall in the finish's undo, which runs from 82,145,000 to
       82,810,000.
   - Inside the undo, 31 to 50 work qubits are in use (mean 38.4).
   - In the division, the one step spare qubits could plausibly remove
     is computing ν a second time, at 15 Toffolis a call. Over the 16
     calls that is at most 240, under the bar.

## What it adds to the census

Avenue 1 now has five ideas closed and no candidate. The design questions
that remain gain one:
- **A cheaper in-place GF(2²⁴) division.** It is 338 now, against 99 for
  the in-place product, and runs 41 times a shot (13,858 Toffolis). Taking
  49 off each would pass the 2,000 bar. It is a new construction, and the
  generator's authors have already tuned this one.

  Most of its cost is products: 99 + 84 + 60 = 243 of the 340. Two of
  them (the 84) are GF(2¹²) products, so a cheaper GF(2¹²) product, the
  census's first design question, would make part of it cheaper too.

## Predictions

- **Before version 1:** none was written. That is a lapse against the
  census's own practice, recorded here.
- **Before version 2:** the hypothesis, stated to the founder before the
  output was read, was that `source_view` might link the slots by an
  automorphism or a constant scale, so that one inverse could serve all
  16. It was wrong: the slots are values at unrelated points.

## Not checked

- What each function does comes from reading the source as text.
- The parts of the 338 come from the generator's comments. Only the total
  is measured.
- Points 1 and 2 of section 3 are arguments, not constructions. No batch
  inversion and no out-of-place finish was built or priced.
- No circuit was rewritten, and none was put to the verifier.
