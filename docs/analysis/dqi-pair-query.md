# The `dqi` pair query, read and solved for

Written by Claude, 2026-11-25. The pair query is the most repeated piece
of the public decoder we build on: the `dqi` circuit of the public dataset
"VQCC Own-Circuit Portfolio" (version 17, Apache 2.0). It makes 420 calls,
210 forward and 210 undone, at 173 or 183 Toffolis each: 74,760 in all,
20.8% of the decoder (stage 4, `docs/course/stages/stage-04.md`). Stage 4
did not look inside it. This note does, and adds ChatGPT's packet 049,
which took the same question further from the source.

## How it was read

Kaggle run "Involute pair query read" (`tools/kaggle/pairq_read.py`, CPU,
14 minutes):
- it rebuilt the decoder with the dataset's own generator;
- it tagged the kickmix builder at the entry and exit of every `pair_query`
  call and of every generator call inside one: 310,035 tagged calls;
- it cut four calls out of the tagged circuit as gate text: the first
  forward call with h = 0, the first with h ≠ 0, and the undoing of each;
- it saved the source of the functions those calls run.

**The tags change nothing.** With the tags removed and the Fredkin lowering
applied, the instruction count is the published file's, 105,702,547, and
the Toffoli-like count is the generator's, 359,597.

## What a pair query costs, by callee

Every Toffoli of a pair query is in one call: `accumulate_product` (in the
generator's `field_tensor.py`). It applies a list of bilinear terms
(a, b, c):
- a is a parity mask on a left register;
- b is a parity mask on a right register;
- c is a set of output wires.

Each term costs one Toffoli. The list comes from data in the generator,
chosen by the query's constant h:
- 173 terms when h = 0;
- 183 terms when h ≠ 0.

The rest of the query, two `node_view`s and two `scale`s, is CNOTs only:
- 10,556 CNOTs and 52 SWAPs with h = 0;
- 12,792 CNOTs and 52 SWAPs otherwise.

The registers are:
- left: `head`, the old node's two words, 24 qubits;
- right: `N`, the current pair, 24 qubits;
- outputs: `D`, the carry (work qubits 840 to 863 in the traced calls),
  and `Z`, a syndrome word (144 to 167). The generator's term lists write D
  first, then Z.

## The map in closed form

Our own code rebuilt each call's tensor from its gates. It tracked every
qubit as a linear form over the inputs, so the 48 × 24 × 24 bits are exact.
It also checked that the inputs return to their values and that the outputs
hold only the bilinear part (`tools/pairq_tensor.py`). Then we solved for
the map.

Let K = GF(2¹²) with kickmix's modulus x¹² + x⁶ + x⁴ + x + 1 and α = x.
Let F = K[t]/(t² + t + β) with β = α¹¹; the polynomial has no root in K, so
F = GF(2²⁴). Read `head` as x = x₀ + x₁t and `N` likewise, and write
tr(x) = x₁ (the trace from F to K). Then a pair query's products are

    D ⊕= x · N,        Z ⊕= (h·x + tr x) · N².

The check, `tools/pairq_tensor.py model`:
- this formula reproduces the generator's tensor bit for bit, for h = 0
  (173 terms) and for h = 1306 (183 terms);
- a wrong constant (h = 1307) fails, as it should;
- each undoing call has the same tensor as its forward call.

The query then rescales and swaps:

    (x; N, D, Z) ↦ (x; D + xN, qN, q[Z + (hx + tr x)N²])

with q ∈ K the query's constant and h = 0 or 1/q (packet 049's (1)).

**A correction.** Our first version of this note, and our message to the
founder of 2026-11-25, had D and Z the other way round. Our tool lists
output wires in qubit order, which puts Z first. Packet 049's source-based
form showed the error; the map itself, and every count, is unchanged.

What this means:
- **D** gets a full product in GF(2²⁴). Karatsuba over K does it with three
  K-products: 126 Toffolis at the generator's 42 each.
- **Z** gets a second product that shares N, through the Frobenius map
  N ↦ N².
  - For h = 0, tr x is in K, so this is one K-element times an element of F
    (two K-products sharing a factor).
  - For h ≠ 0, h·x + tr x is a whole element of F.
- **Naively**, the two halves cost 210 Toffolis with h = 0 (five K-products)
  and 252 with h ≠ 0 (six). The generator's 173 and 183 are already well
  below those, by sharing terms below the level of K-products.

**Counts.**
- Of the 210 forward queries, 105 have h = 0.
- The other 105 use 29 different nonzero constants, each with its own
  183-term list.
- **One term fewer in the h = 0 list** saves 210 Toffolis across the
  decoder: 105 forward and 105 undone.
- **One fewer in every h ≠ 0 list** saves another 210.

## Packet 049 (ChatGPT), and our check of it

ChatGPT recovered the public source of version 17 and derived the same map,
written as F_h(H, N) = (HN, (hH + tr H)N²). Our checker
(`tools/check_packet049.py`, `evidence/audits/packet049-check.json`) runs
none of the packet's code. It reads the generator's term tables, as
ChatGPT extracted them, as data, and recomputes everything with our own
field code. Six planted faults in the checker were each caught.

**What we checked:**
- **All 42 tables against the closed form.** This covers the 24 current
  ones (h = 0 and 23 literal nonzero cases) and 18 unused ones, all exact.
- **The tables against our own trace.** Our Kaggle trace's term lists are
  the same lists, term for term, as the packet's tables:
  - for h = 0;
  - for h = 1306 (table key q = 90).

  So their source recovery is what actually ran.
- **The two-query composition:**
  - the second query multiplies by the updated numerator U = D + HN, not
    by N (2,000 random states);
  - its Boolean degrees are (3, 2, 3);
  - a single bilinear map with linear surroundings cannot do the pair.
- **The sharp-head identity and the gauge conjugacy:**
  - the identity holds on 500 random states;
  - Q_h = G_h Q_0 G_h holds on 1,000;
  - the gauge costs 99 + 173 + 99 = 371, against 183.
- **The small leaves (x, y) ↦ (xy, xy²):**
  - every output slice of the GF(8) and GF(16) leaves has rank n − 1 or n;
  - the code bounds follow;
  - our flip walk reaches 7 and 12, their exact ranks.
- **The complete tensors' lower bounds.**
  - The slice-rank formula matches direct ranks.
  - The minimum slice ranks are 12 (h = 0) and 22 (h ≠ 0, seen in 482 of
    3,000 random slices).
  - Griesmer's bound then gives 67 and 87.

  These are far below 173 and 183, so they show nothing about optimality.
- **The six witness-built tables:**
  - each meets the source's norm condition;
  - each has exactly four matched sites and no vanishing value, the
    quartic's limit, so that recipe cannot go below 183.
- **The 180-term search, replayed in full.** For each of the six
  generators, all 4,097 parameters were tried. No class of three was found.
  Five generators have exactly three parameters with a pair; q = 344 has
  none.
- **The rest:**
  - the 29 nonzero constants fall into 26 Frobenius orbits;
  - the score-threshold table is right to the integer.

**Not checked:**
- their claim that the 83 source files match the public manifest. Our own
  trace runs the same dataset, and its lists match theirs, which covers
  the tables that matter.
- the quartic's general proof, beyond the six witnesses.

**What it leaves.**
- No saving.
- The current recipe for h ≠ 0 is at its own floor (183). A 180 variant
  does not exist for these generators.
- A better algorithm must come from outside the recipe: a new
  interpolation or tensor construction, checked against the closed form.
- One saved term per h ≠ 0 table, or in the h = 0 table, is worth 210
  Toffolis.

## Our own searches so far

- **Flip-graph walks** (`tools/flip_tensor.py`, our code) from the
  generator's lists: about 12 million steps on the 173 list and 10 million
  on the 183 list (two seeds each) found nothing shorter.
  - The walk reaches the proven minima for GF(8) and GF(16) from
    schoolbook in under a second.
  - It stalls at 19 to 20 for GF(64), against the best known 15.
  - So at this size a miss is weak evidence.
- **Qwen2.5-Coder** (the model the competition provides), run 1 of
  `tools/kaggle/qwen_probe.py`:
  - **7B.** On bilinear multiplication from schoolbook it gave 1 correct
    answer in 32 for GF(8) (no fewer terms), and 6 in 32 for GF(16) (none
    below 16): it does not find even Karatsuba.
  - **14B and 32B** (run 2, 4-bit AWQ, `evidence/runs/qwen-probe-2.json`):
    - the 14B gave 3 correct answers in 64 for GF(8) and 8 in 64 for
      GF(16), every one schoolbook (9 and 16 products);
    - the 32B gave 1 correct answer in 128, also schoolbook;
    - the speeds were about 104 and 54 tokens a second for 32 samples at
      once.
  - **Neither model finds even Karatsuba**, and the probe kept no wrong
    answers, so we cannot tell how they failed (a gap in the probe's
    design). Our flip walk finds both proven minima in under a second.
  - **The search loop with Qwen on this task is dropped** (`docs/LEDGER.md`).
    Its GPU hours go to other runs.

## Files

The cut-out gate text, the tensors and the term lists are derived from the
public circuit and stay outside the repository. Their SHA-256:

| File | SHA-256 |
|---|---|
| `pairq_read.json` (the run's record) | 345b2d45f4aa45bb3eb4e8cb44a637d428888b3f4c9f06c69d6931712c0d689e |
| `cut_fwd_h0.kmx` | 448e1ab9f3bb5a23ac4bc7acb878151447a3b92849bb689f35da9ec5007530e5 |
| `cut_fwd_h.kmx` | a6900ddca2cf298303270853bd5c1fe379c679673189de6b8574033c45283d16 |
| `cut_rev_h0.kmx` | 6df0aec19f3f0714204f7a40e7949d79dd9f99e80eff2f40c053826ddeab5ad5 |
| `cut_rev_h.kmx` | 7e7ac22a83c937abafbafc6e1109cd29cf8282896db1b710b6ed637f82a01a96 |
| `terms_h0.json` (our trace, 173 terms) | 8a0063bf74870adebb347fd2d29c8650c91b01d41e57fa97fd8436c0adede33d |
| `terms_h1306.json` (our trace, 183 terms) | c43753f529050832f86c94219ee8e4cad08468fe4c0878203b152c364df5822b |
| packet 049's `tensor_data_extracted.json` | d544577b169878595cbc2ee500dd6a63ccd7b3148d645636606e318712ae2ecf |
