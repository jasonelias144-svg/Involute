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

**The root of the public lineage** is a paper we read on day 1 (Gu et
al., arXiv:2610.22367; our note `docs/references/llm-circuits-2026.md`).
Its decoder for this very instance: the locator by Berlekamp–Massey in a
rescaled form (one shared arithmetic path for both kinds of update, no
template history), each round over only the coefficients it can need, the
evaluator ω written over the syndromes in place, the phase bit taken as a
trace of ω·Ψ with Ψ = 1/σ′ at the roots precomputed once, and a scan at
23 Toffolis a position. 440,000 Toffolis and 1,837 qubits: 12 times better
in T × Q than the paper's own build of the reference (5.1 million Toffolis,
1,938 qubits). On our score, which squares Q, it would be about 13.8 times
our reference.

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
- **Rational-function decoders at 877 to 889 qubits.** A "confluent
  Hermite" decoder reads the syndromes through the values and derivatives
  of a rational function at 17 nodes ("jets"), about halving the steps of
  its extraction stage; at 889 qubits and 480,214 Toffolis it scored
  53.6 times the reference ("QCC 21.0 | Open circuits"). Reusing two
  registers early took it to 877 qubits and 482,543 Toffolis, 55.3 times
  ("Narrowed 877Q DQI and Progressive R10 Chemistry").
- **A weight cutoff.** A "cutoff-18" decoder, by its own audit, fails the
  syndromes of all 128 weight-17 test inputs and the phase of 65, and none
  at weights 18 and 19 ("Quantum Circuits | Retained Product Audit"). It
  passes the verifier because weights up to 17 have probability
  7.7 × 10⁻⁷ (below).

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

## Berlekamp–Massey on the verifier's shots (`vqcc/dqi_bm.py`)

We wrote the paper's rescaled Berlekamp–Massey ourselves, from its
equations. The tests check it against textbook BM on three shots at each
of eight weights from 0 to 35, and on shots with retain rounds. Both forms
take the same branches and find the model's locator.

We then ran it on 1,980,000 shots drawn as the verifier draws them:
100,000 at each weight from 18 to 35 and 10,000 at each weight below,
seed 1 (`PYTHONPATH=. python3 tools/dqi_bm_stats.py 100000 1 needs.npz`).
What sets a circuit's size:

- **The coefficient range per round.** Round by round, the locator's
  degree is min(⌈r/2⌉, weight) in all but a fraction of a percent of
  shots. With k_r = ⌈r/2⌉ + 1, no shot broke a cutoff. With
  k_r = ⌈r/2⌉, 11,620 did.
- **The stack.** A "retain" round with a nonzero discrepancy must keep
  that discrepancy (12 bits, and its round, 7) for the reverse pass.
  - 1.47% of shots, weighted by the verifier's distribution, need one
    entry.
  - 112 of these shots needed two, and none needed three. An earlier run
    of 1.8 million shots had one shot that needed three, at weight 27.
- **τ in a register of 36 words.** τ̃ reaches degree 70 − weight, so a
  36-word register with τ̃ = zτ as a cyclic relabelling wraps in almost
  every shot of weight 34 or less. It wraps only in rounds where Δ = 0
  and the counter d is positive. So the reverse pass can still read each
  round's case: a replace iff τ's slot 0 is nonzero, d ≤ 0 and no stack
  entry holds the round. It cannot use slot 0 alone, as the paper's
  argument would. This rule misread no round in these shots.

| Cutoffs | Stack entries | Failing shots, of 1,980,000 | Failure probability | Expected failures in 102,400 shots |
|---|---:|---:|---:|---:|
| ⌈r/2⌉ | 2 | 11,620 | 7.4 × 10⁻³ | about 760 |
| ⌈r/2⌉ + 1 | 1 | 112 | 6.8 × 10⁻⁵ | 7.0 |
| ⌈r/2⌉ + 1 | 2 | 0 | below 1.5 × 10⁻⁶ (see below) | below 0.16 |

**What these numbers support.** They come from random shots, as the
verifier draws them, and not from every input.
- **The bound on rare failures.** No shot broke a cutoff, overflowed a
  two-entry stack or was misread. With no events in 1,980,000 shots, a
  failure rate the same at every weight is below 1.5 × 10⁻⁶ at 95%
  confidence, about 0.16 expected failures per verifier run. A rate
  concentrated at the likeliest weight (P = 0.18) could be up to 0.57.
- **Seen in a verifier draw, 2026-11-29.** Round 4's file under the empty
  salt drew one shot (weight 28) with three retain rounds of nonzero
  discrepancy, rounds 9, 20 and 27: the two-entry stack overflows and the
  locator's work qubits are left set. Round 3's decoder fails it too, under
  every one of 17 simulator seeds (`evidence/runs/dqi-failure-1.json`). With
  the earlier run's one shot in 1.8 million, about 0.03 such shots are
  expected in 102,400, each costing about 0.46% on R; a third entry (19
  qubits on the base) would cost about 2.1%. We keep two.
- **A model, not a proof.** A model of the degree dynamics puts the
  cutoff failure rate near 5 × 10⁻¹⁰: going two coefficients over needs
  three accidental zero discrepancies, essentially in a row.
- **Structured inputs fail.** Errors on two cosets of the subgroup of
  order 9 (weight 18) need 9 coefficients in round 9, against a cutoff
  of 6. Random draws meet such inputs with negligible probability, but a
  decoder built this way is right on the verifier's distribution, not on
  every input.
- **The cost of a failure.** One failure in 102,400 shots raises R from
  1.1913 to 1.1967 (0.46%), and ten raise it to 1.2290 (3.2%). This uses
  the verifier's own R(ε) = ln 2 / −ln(½ + 2√ε) and its Clopper–Pearson
  bound, read on Kaggle in "Involute dqi probe 2". A second stack entry
  costs about 2.4% (19 qubits on Q², and about 2,100 Toffolis). One entry's
  expected failures cost about as much: 7 failures in this run (6.8 × 10⁻⁵)
  raise R by about 2.4%, so it is close to break-even. At the earlier
  run's rate (1.1 × 10⁻⁴, 11 failures; the paper reports 1.0 × 10⁻⁴) the
  second entry is about 1% ahead. We keep it for now.

## Design A, priced (`vqcc/dqi_costs.py`)

Design A is the paper's structure with our own choices and prices:
- σ and τ in registers of 36 words each (τ cyclic, as above), with the
  cutoffs and the two stack entries above;
- a product in GF(2¹²) at 45 Toffolis: one temporary AND per bilinear
  product, erased by measurement. A bilinear formula built from residues
  modulo small polynomials needs about 44 or 45 products, against 54 for
  three levels of Karatsuba and 144 for the schoolbook method. Its
  construction is the next piece of work;
- an inverse by Itoh–Tsujii (five products);
- where we do not yet have a phase fix-up for an erasure, the
  computation run backwards.

| Stage | Toffolis |
|---|---:|
| Berlekamp–Massey, forward | 182,036 |
| Berlekamp–Massey, reverse | 153,186 |
| σ normalised, there and back | 6,930 |
| ω in place, there and back | 163,800 |
| Ψ by the half-degree Euclid, there and back | 112,302 |
| The scan (4,024 positions × 23) | 92,552 |
| **Total** | **710,806** |

**About 1,838 qubits:**
- 840 for the syndromes;
- 864 for σ and τ;
- 134 temporaries: the discrepancy, α and its inverse, the inverse's
  intermediates, the 8-bit counter, the flags, the stack, and one AND.

So about **8.5 times the reference**, or 9.2 times if the inverses can be
erased without running them backwards. That would take our board from
1.81 to about 3.7 (3.8 if the inverses are erased without running them
backwards). These are estimates, not measurements. Prices like these are
what the build will test. They are about 1.6 times the paper's own count
for the same structure (440,000), mostly in ω (164k) and the reverse pass
of Berlekamp–Massey (153k), where our prices are higher than the paper's
count.

**What the model shows.** Q is the larger lever. The same Toffolis at 900
qubits would be 4.2 times better again, and that is where the public
decoders are. Information sets the floor: σ and ω normalised together
hold 70 words, as many as the syndromes. A decoder can therefore, in
principle, work inside the syndrome registers plus a few words. Design A
keeps σ and τ beside them (864 qubits). Finding an in-place form we can
build (design B) is the research step after design A works.

## The risks

- **Random shots are not all inputs.** One public author reports that the
  fast public decoder passes the verifier's random shots but fails crafted
  inputs at error weights 16 and 17 ("Quantum Circuits: Iso-Gap + DQI
  h5"). The final evaluation reruns the verifiers under new salts; a
  decoder that fails rarely pays through R, and one that fails on a
  family of inputs could fail many shots. On the verifier's random shots
  design A is not tied to a family of weights: its rare failures come
  from stack overflow and, in principle, the cutoffs (above). Structured
  inputs, such as errors on cosets of a small subgroup, do break its
  cutoffs; random draws meet them with negligible probability.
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

1. **A classical model of the decoder, bit-exact.** Done
   (`vqcc/dqi_model.py`, `vqcc/dqi_bm.py`): the field is kickmix's own,
   shots are drawn as the verifier draws them, and decoding is checked at
   every weight.
2. **A cost model of candidate designs.** Design A is priced (above);
   design B, in place, is not yet designed.
3. **Design A's gadgets, each tested exhaustively or on random inputs**
   with our own builder and tracer (`vqcc/build.py`, `vqcc/kmx.py`),
   which run here:
   - the GF(2¹²) product by a bilinear formula;
   - the inverse;
   - one Berlekamp–Massey round, forward and reverse;
   - ω in place;
   - the half-degree Euclid;
   - the scan.
4. **The whole circuit,** traced here on shots from the classical model,
   then judged on Kaggle by the official verifier under several salts.
5. **Design B,** towards the 900 qubits of the public decoders.

The order of work: `dfthcsos` first while its runs are under way on
Kaggle. While they run, design A's gadgets are built here, since they
need no Kaggle time until the whole circuit is judged.

## Credit

The task, the reference decoder and the verifier are Google's (the
competition's data). The reference's design is the companion paper's
(Khattar et al., arXiv:2510.10967). The decoder ideas of design A are the paper's
(Gu, Kemeny, Yelin and Lukin, arXiv:2610.22367); our code follows its
equations, and none of its released code was read or used. The public
ideas are credited above by notebook title; no public code was run or
copied. This note is Claude's.
