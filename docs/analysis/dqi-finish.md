# The `dqi` decoder's finish, divided down: the census's last lead

Claude, 2026-11-26. The census (`docs/analysis/dqi-census.md`, section 7a)
closed four ideas and left one lead open. **The lead:** the finish's undo
costs 5,725 Toffolis against its forward's 1,752, so 3,973 more. It sits
beside a stretch where at least 17 work qubits are free. **The question:**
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

**The division's 338 Toffolis (read).** The division that runs is the
generator's "Design 42" (`emit_closing_subfield64`), as changed by two
later designs. P4B (`designp4b_coupled_norm_inverse.py`) wraps it, and P4P
(`designp4p_inverse_graph_erasure.py`) patches a copy of it. The parts come
from their code and comments:

| Part | Toffolis |
|---|---:|
| Product with the conjugate of s_i (24 bits) | 99 |
| The 12-bit norm N(s_i) | 42 |
| Both halves scaled by N⁶⁴ (two 12-bit products) | 84 |
| The 6-bit norm ν of N | 15 |
| ν inverted in place, giving μ (P4B: 20, against Design 42's 21) | 20 |
| Four quarters scaled by μ (6-bit products) | 60 |
| ν computed again, to pay the measured μ's phase (P4B: 14 terms, against 15) | 14 |
| That phase | 4 |
| **The division** | **338** |

That is the trace's 338 exactly. P4B's docstring gives the same total: it
"removes two unconditional raw T gates", for 437 for the product and the
division together (437 − 99 = 338). P4P changes how the inverse's
measurement is paid, with classically conditioned CZ and Z gates, which
cost no Toffolis.

The same division runs 41 times a shot (measured): 25 in the key
equation's undo (`fused_crt_synthesis.py`) and the 16 here. That is 13,858
Toffolis. The generator's Design 42 docstring counts 49 copies: these 41,
and 8 in the late padding. The trace does not break the 8 padding closings
down (435 to 1,023 Toffolis each), so the reach may be 49.

## 3. Why the lead closes

1. **The 16 divisions cannot share one inverse (read, argued).**
   - The sources are one polynomial's values at 16 points, s_i = D(α_i),
     with each point from a different quadratic.
   - The quadratics are q_i = x² + x + c_i, and `source_view` shifts by a
     constant t_i of GF(2¹²). So the points are α_i = θ + t_i, related
     only by a translation (as `docs/analysis/dqi-portfolio-decoder.md`
     reads the synthesis step too). A translation links no values
     multiplicatively. A field automorphism or a constant scale would,
     and then a single inverse could serve every slot.
   - The norms are N(s_i) = F(c_i) for one polynomial F of degree 35.
     Forming F costs more than the 16 × 42 it would replace.
   - Montgomery's batch inversion, the usual way to share an inverse, has two
     costs:
     - about three products for each inversion it saves;
     - the running products held at once.
   - Here an inversion is not dear next to a product. The division
     inverts only in GF(2⁶), at 20 Toffolis (P4B's), where one product
     costs 15 (60 / 4). So batching would spend about 45 for each 20 it
     saves.
   - It would also need the 16 running products of 6 bits, 96 qubits,
     held at once. So it would not pay even with the qubits.
2. **The division is the price of multiplying in place (argued).**
   - The forward measures out each pair's old value, so the only way
     back is to divide.
   - Keeping the old values instead would need 24 qubits per slot,
     through the scan that uses the products: 384 qubits for all 16.
   - Each slot's undo would then be a measurement and a Clifford phase,
     the division's own last step. So keeping them would save the whole
     16 × 338 = 5,408 (as a kept head saves "its 338-Toffoli recovery",
     census section 1). At about 800 Toffolis a qubit (census, "The
     method"), 384 qubits cost about 307,000.
3. **The free qubits are where nothing is computed, and the divisions run
   at the peak (measured).**
   - In version 5's profile, the longest stretch with at least 15 free
     runs from sample 80,165,000 to 82,210,000 (410 samples), and at most
     33 are touched in it, so at least 17 are free throughout:
     - 380 in the scan's tail (call 393181), after `emit_scan`. The stage-4
       trace counts no Toffolis there, over about 1.9 million
       instructions.
     - 16 at the end of the scan's main call.
     - 14 in the undo's opening CRT map, before its first division. The
       trace counts no Toffolis there either.
   - So 394 of its 410 samples hold no Toffolis to save. The other 16,
     about 80,000 instructions at the end of the scan's main call, are
     before the scan's tail. Nothing computed in the room could be
     carried into the divisions, which run after it.
   - Each of the 16 divisions reaches 49 or 50 work qubits in use
     (touched; 48 or 49 on the value measure). So no qubit is spare inside
     any of them.
   - A division with more helpers could cost less: the clean schedules of
     packet 045 trade qubits for Toffolis. The reviewer estimates one with
     12 more helpers at about 21 less a call (not built). But the helpers
     are not there.

## What it adds to the census

Avenue 1 now has four ideas closed and no candidate yet. The fifth, the temporaries a measurement could clear, was reopened by the census's fourth re-review (`docs/analysis/dqi-census.md`, section 5).

**The division is not a new question.** A cheaper exact division in
GF(2²⁴) was asked on 2026-11-25 (our brief, avenue B; `docs/LEDGER.md`) and
answered by packet 045. Five clean division schedules ran from 318 gates
with 78 extra qubits to 354 with 60, none within 50 extra qubits below
about 341. It was closed with no saving.

What this note adds is the division's reach. It runs 41 times a shot
(measured), 13,858 Toffolis, and perhaps 49 times. So 49 off each would
pass the 2,000 bar. Most of its cost is products: 99 + 84 + 60 = 243 of the
338. Two of them (the 84) are GF(2¹²) products, so a cheaper GF(2¹²)
product, the census's first design question, would make part of it cheaper
too.

## Predictions

- **Before version 1:** none was written. That is a lapse against the
  census's own practice, recorded here.
- **Before version 2:** the hypothesis, stated to the founder before the
  output was read, was that `source_view` might link the slots by an
  automorphism or a constant scale, so that one inverse could serve all
  16. It was wrong: the points are related only by a translation, which
  links no values multiplicatively.

## Not checked

- What each function does comes from reading the source as text.
- Three helpers that s_i = D(α_i) rests on were not among the files kept:
  `add_scaled` (`monic_forney.py`), and `node` and `residue_powers`
  (`fused_crt_synthesis.py`). The reading is a strong inference:
  - `source_view` uses the same `residue_powers` as the CRT rows;
  - the module's docstring and `reference_finish` give the Bezout finish.
  But the definitions themselves were not read.
- The trace does not break down the 8 late-padding closings.
- The parts of the 338 come from the generator's code and comments. Only
  the total is measured.
- Points 1 and 2 of section 3 are arguments, not constructions. No batch
  inversion, out-of-place finish or wider division was built or priced.
- No circuit was rewritten, and none was put to the verifier.
