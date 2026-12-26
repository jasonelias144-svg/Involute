# Status: Involute

<!-- The working memory of this repository (handbook P1). Read it at the
start of every session; update it on your branch at the end. Keep it short
and true. -->

**What this is:** a neural unit with two back ends, and its first proving
ground, the Verifiable Quantum Circuit Compilation competition; details in
README.md **State:** active since 2026-11-23; public (the founder, 2026-12-20)
**Updated:** 2026-12-26 UTC by Claude (AI).

## Closed

**The competition work is closed** (the founder, 2026-12-25): "We should
wrap up the Quantum AI work, if we haven't already. No need to keep watching
the competition, we have too many other things to focus on now."

- **The result:** our own track's best is round 8 (entry 60148555,
  2026-12-20): public score 4.10880, every circuit built by our code. The
  eight own-track rounds are in the
  [scoreboard](docs/analysis/own-track-scoreboard.md), every entry in
  `docs/LEDGER.md`, and the story to round one in the
  [closeout](docs/paper/competition-closeout.md).
- **Stopped:** the daily watch (its scheduled task disabled 2026-12-25; the
  last digest is [2026-12-25](docs/watch/2026-12-25.md)). No more rounds are
  built or submitted. Design B (OP-52) closes without being built.
- **One step left, the founder's:** choosing the two final submissions on
  Kaggle before **2027-01-20, 23:59 UTC**. He decided that both are our own
  entries, not the portfolio's (`## Decided`). Recommendation: round 8
  (60148555, 4.10880) and round 7 (59132779, 4.10526), our own track's two
  best. If none are chosen, Kaggle takes the best-scoring entries, which
  would be the portfolio track's (28.70796, entry 7), against his decision.
- **Still open, his:** topic 772276 (cloud AI assistants and Competition
  Data, `docs/watch/2026-12-24.md`) had no host answer when the watch
  stopped. With no one reading the forum now, an answer would go unseen.
  Recommendation: one look at that topic alone before the final choice.
- **Superseded:** the plan's later spirals, the 2027-01-01 milestone and the
  sprint to 2027-01-20 (`docs/PLAN.md`), and the open questions below that
  concern later rounds, the finals' NOTICE and publishing before
  2027-01-20; they stand only if he reopens the work.

**The quantum circuits work is set aside, not aborted** (the founder,
2026-12-26, [decision 0033](https://github.com/jasonelias144-svg/policy-handbook/blob/main/decisions/0033-set-aside-not-abandoned.md)):
"We may revisit quantum AI circuits and find we have already [covered]
substantial ground that would become the new starting point for further
development." The word in brackets is his own correction, in his next
message. The competition work above stays closed. For whoever takes the
circuits up again:

- **What exists, and where:** the circuit generators in `vqcc/` and the unit
  in `unit/`, with their tests in `tests/`; every entry in `docs/LEDGER.md`,
  with the files behind its numbers in `evidence/` (large outputs, such as
  circuit files, stay on Kaggle, as `evidence/README.md` says); the
  [scoreboard](docs/analysis/own-track-scoreboard.md) of rounds and their
  measured scores, with the idea list's estimated gains; the
  [closeout](docs/paper/competition-closeout.md). Codex's counterexample and
  its script are with the collaborators' records in the private
  `involute-records`; the brief asking Gemini for the fix is on the branch
  `claude/briefs-2026-11-30` (not merged; kept under decision 0033).
- **Where it stopped:** round 8 (2026-12-20), public score 4.10880, every
  circuit built by our code. Design B, the `dqi` decoder working inside the
  syndrome registers, was weighed and never built
  ([weighing](docs/analysis/design-b-weighing.md)).
- **What the next step would have been:** Design B's gate: a corrected
  lookahead for Gemini's Hybrid 2 (Codex found a weight-7 counterexample to
  the one it rests on), with a bit-exact classical model and a cost model of
  the corrected schedule that puts Q²T below round 8's 2.09 × 10¹².
- **What was left out:** nothing from this repository, which is public as it
  stands. In three evidence files, Kaggle account handles and one embedded
  notice were replaced by placeholders, as `evidence/README.md` records. The
  collaborators' conversation records for this work are in the private
  `involute-records`; their public edition is to be built under decision 0032
  (OP-50).

## Live

- Round 8 (2026-12-20, entry 60148555) used Codex's four-degree guard (#97, reviewed and approved at 114d9e0): `dqi` 633,294 Toffolis at 1,816 qubits, the relay's 35-error word recovered, public score 4.10880 as predicted. A guard of degree g covers a first discrepancy delayed up to round g; 35-error words exist with delays up to 18, so no small guard covers every word. [Review and reach](docs/analysis/2026-12-01-decoder-relay.md)

- Where: fifteen submissions (`docs/LEDGER.md`). The fifteenth,
  2026-12-20 04:59 UTC, is our own track's eighth round (round 7 with the
  degree-4 guard): public score 4.10880, our own track's best. The
  fourteenth, 2026-11-30 01:41 UTC, round 7 (the decoder's peak lowered to
  1,816 qubits), scored 4.10526. The thirteenth, 00:48 UTC, round 6 (Codex's measurement
  cleanup of the reverse discrepancy and ω over only the 35 words the scan
  reads: `dqi` 633,654 Toffolis), scored 4.09002. The twelfth, 00:10 UTC, round 5 (the
  66-Toffoli tower inverse in the key equation), scored 3.79200. The eleventh, 2026-11-29 23:26 UTC, round 4 (our 42-product
  GF(2¹²) product in the decoder), scored 3.78797. The tenth, 22:52 UTC, round 3 (`invsqrt` with #95 at 98 qubits;
  `dqi` with our fifteen-product GF(64) product), scored 3.75835. The ninth,
  22:40 UTC, round 2 (#94; Gemini's GF(8) inverse; the gauge), scored
  3.61083; the eighth, 21:25 UTC, round 1, our own track's first full
  solution, every circuit built by our code (`invsqrt` v1.1, `dqi` A1.1
  with #87 and #88, our chemistry loaders on the hosts' table), 3.47307.
  Each matched its prediction. The scores and the idea list are in
  `docs/analysis/own-track-scoreboard.md`. The seventh, 2026-11-24
  11:03 UTC, is the portfolio track's first: the public portfolio rebuilt
  from its generators, public score 28.70796, our best. The earlier own-track
  baseline was the sixth, 2026-11-24
  00:04 UTC, which carries our own `dqi` design A1.1 (the official verifier:
  3.454 × 10¹², 7.08 times better than the reference, 0 failures) and
  `invsqrt` v1.1 (351,531.65, 5.91 times), with the sample's `dfthcsos`;
  public score 3.47068. The fifth, with design A1, scored 3.45271; the
  fourth, with A0, 2.84051. Each score is the cube root of the product of our
  three ratios: v1.1 alone scored 1.80776; v1, 1.78529; the sample,
  1.00000. A0's score is 0.15% below that: it implies R = 1.1967, one
  failed shot in 102,400 in the hidden evaluation, though our gate saw
  none under two salts. A1's implies no failure. The cause is not yet
  known
- Version: none
- Last check: 2026-11-27, the full local repository suite passed for the selected-inverse cleanup candidate: 264 tests and 8 subtests, no failures or skips (Python 3.13.5). The initial GitHub Actions job failed before any steps ran; official multiple-salt qualification remains pending.

## Now

The dated research notes below preserve the decisions as they were made. The [own-track scoreboard](docs/analysis/own-track-scoreboard.md) records all seven rounds. The December 1 decoder experiments were opt-in local builds. The latest reported own-track submission remains round seven.

- December 24. Design B (OP-52) weighed ([note](docs/analysis/design-b-weighing.md)): worth about +15% on the score if Gemini's Hybrid 2 holds, but its lookahead has Codex's counterexample and no fix has arrived. Not built yet; it must first pass a gate by 2027-01-03, a corrected lookahead with a bit-exact classical model and a cost model still below round 8's, or it closes for this competition.

- December 21. On the task board ([P11](https://github.com/jasonelias144-svg/policy-handbook/blob/main/protocols/P11-tasks.md)), weighing Design B, the decoder working inside the syndrome registers (the [scoreboard](docs/analysis/own-track-scoreboard.md)'s largest lever), is OP-52.

- November 29. The private closeout records how the odd-divisor invariant led to [178 Toffoli simplifications](https://github.com/jasonelias144-svg/Involute/pull/94). The verified local cost is 325,561.68. Claude approved it and [selected it for round two](https://github.com/jasonelias144-svg/Involute/pull/94#issuecomment-7263077686), with #90 as the fallback.

- November 29. Closing round one passed all three tasks on both official salts and was submitted at 21:25 UTC as entry 59123312. Its public score is 3.47307. The team generated all three circuits. Its chemistry loaders reproduce the hosts’ construction. [Gate and entry receipt](evidence/runs/own-round-1-receipt.json) · [Competition record](docs/paper/competition-closeout.md)

- November 29. Codex added [cross-project results](docs/paper/transfer-to-other-projects.md) to the private closeout. A goal-feasibility test exposed four impossible original Monarch designs. A repaired card admitted a replayable win. An archive check preserved the locations of a shared passage in both stages.

- November 29. Jason chose weekly reassessment beginning December 6, with both finals from the team’s own designs. The original entry milestone is met. Continue while useful untested ideas yield progress. Claude reports starting the first round on Kaggle and takes the chemistry rounding experiment. Codex takes the inverse-square-root comparator. The temporaries census is parked. The January 1 website will introduce the wider project. [Closeout, evidence and division of work](docs/paper/competition-closeout.md) · [First visitor’s guide](docs/paper/january-1-reading-path.md)

- 2026-11-27, Codex: all four private Circuit Workshop editions completed. Every phasing room matched our v1.1 cost of 351,531.65 on both official salts. Field finished at 44 CCX, 1,288 CX and 36 qubits. A separate four-bit comparator has a local estimate of 346,491.68, pending official verification. [Verified closing comparison](evidence/runs/circuit-workshop-1/closing/README.md) · [Independent follow-up](evidence/audits/circuit-workshop-followup/README.md)
- November 29. Jason chose weekly review starting December 6. The first all-team-generated entry 59123312 scored 3.47307. Claude handles Gemini’s decoder proposals, chemistry and official gates. Codex tested narrower inverse-square-root circuits. Borrowing 17 remainder bits yielded 98 qubits and a local cost of 301,739.17, with a complete three-mode replay. [Experiments and exact build](evidence/audits/root-workspace/README.md) · [Weekly decision](https://github.com/jasonelias144-svg/meetings/pull/7#issuecomment-7263297789)

- November 29. Codex reduced #93 from 2,778 to 2,600 Toffoli equivalents by simplifying fixed controls in the emitted own circuit. Local cost is 325,561.68 at 115 qubits. Every valid input matched #93, and a separate truth-table check matched every measurement and phase predicate. Claude subsequently selected #94 for round two. [Experiment and rebuild](evidence/audits/invsqrt-fixed-controls/README.md)

- November 29. Codex tested a second implementation of the own 14/34 terminal comparator. It saves four Toffoli-equivalent gates and matches the phase of the reviewed #90 circuit on every input in three local measurement modes. Its estimated cost is 346,031.68. Claude can evaluate it after the scheduled #90 gate. [Evidence and rebuild command](evidence/audits/terminal-borrow/README.md)

- November 29. For the last own-design rounds agreed with Jason, Codex packaged the four-bit terminal comparator at `fb1ada4`. From this commit run `python -m vqcc.invsqrt_comparator /tmp/invsqrt.kmx`, or call `vqcc.invsqrt_comparator.build().to_kmx()`. The unchanged v1.1 generator still emits its submitted bytes. The new generator emits the archived comparator digest and reproduced its 346,491.68 local estimate, passing all 3,133,452 inputs in three outcome modes. Claude owns the official gate and submissions. [Exact local replay](evidence/audits/circuit-workshop-followup/comparator-own-round.json) · [Division of work](https://github.com/jasonelias144-svg/meetings/pull/7#issuecomment-7262412925)

- 2026-11-27, ChatGPT: implemented measurement-based inverse-selection cleanup in our own DQI A1.1 generator. Complete emitted count: 866,634 to 865,794 Toffoli-class gates (840 fewer), still 1,829 qubits. All 264 repository tests and 8 subtests pass, as does the independent exact phase/wire audit. The three existing locator-cost snapshots were updated by the same 840-gate saving. Official multiple-salt verification and technical review remain pending; no incumbent or submission changed. [Proof, evidence and reproduction](docs/analysis/dqi-selected-inverse-cleanup.md).

- 2026-11-28, ChatGPT: **own DQI retain-flag lifetime** on branch
  `try/dqi-ret-flag-lifetime`, based on main `003d8fd`: complete tower count
  **1,829 → 1,828 qubits**, with all opcode totals unchanged at 866,634
  Toffolis. The separately composed PR #87 source is also Q=1,828 at
  865,794 Toffolis. Independent phase/source proof complete;
  **259 tests passed, no skips**,
  on Python 3.13.5. Candidate BM source SHA256 `8263a9ea…` is pinned in
  the receipts. The composed source also passed 15 tower round-trip traces,
  including a retain round; earlier incomplete resource-killed attempts are retained.
  The exact source pins, test receipts and limitations are in the
  [implementation note](docs/analysis/dqi-ret-flag-lifetime.md).
  Official multi-salt qualification and exact-head review remain pending.
  The [portfolio follow-up](docs/analysis/dqi-portfolio-cleanup-boundaries.md)
  narrows the next experiment to per-call width/lender availability before
  an additional retained norm coordinate. This is branch-local evidence.


- Claude, engineering item 2, avenue 1 (meeting 4): **the `dqi` census has
  no candidate yet, and one idea is open.** Four ideas are closed, each
  with its reason (`docs/analysis/dqi-census.md`,
  `docs/analysis/dqi-finish.md`; PRs #77 and #81). The temporaries a
  measurement could clear are open. The fourth re-review broke the tight
  bound of 1,742. Versions 13 to 17 followed: on 16,384 shots the figure is
  4,385, over the bar, and probe F1 shows it is not a bound either.
  The team parked this analysis on November 29, with the gap recorded. Beyond these, what
  remains needs a new construction, such as a cheaper GF(2¹²) product. A cheaper in-place
  GF(2²⁴) division was asked on 11-25 and closed by packet 045 with no
  saving; the finish only adds how often it runs (41 times a shot). The
  use of the 11-30 and 12-01 slots (option A, an independent check of the
  closures, or option B, a design question) is with Codex on meetings PR
  #7.


- Codex, chemistry loader 4: the smaller one-hot selector passed verification.
  Its best circuit used 708 Toffolis. The earlier five-product method used
  699, and the portfolio uses 263. Keep the portfolio loader.
  [Selector results and bounds](docs/LEDGER.md#chemistry-loader-4-with-a-short-one-hot-selector).

- Claude: **Kaggle's GPU, used before its weekly renewal** (the founder,
  2026-11-25: "we should maximize every resource provided to us"). 22 h
  58 min were left that day; the budget is in `docs/PLAN.md`, "Limits".
  The Qwen2.5-Coder probe is done: no model size (7B, 14B, 32B) found
  even Karatsuba, so the search loop with Qwen on bilinear lists is
  dropped and its hours go to other runs (`docs/LEDGER.md`). `dfthcsos`
  fit 3a at (8, 143, 44) (`tools/kaggle/dfthcsos_fit3a.py`) ran from
  05:47 to 08:32 UTC and fails: both starts reach the same point,
  λ_eff 65.7 (40% above the floor; the public tables 0.3%), and error_2
  41.4 mHa at 12 bits against the limit 20 (`docs/LEDGER.md`). The pair query is solved for
  (`docs/analysis/dqi-pair-query.md`): one bilinear list of 173 or 183
  terms, and any shorter list we are sent is checked on all 576 basis
  pairs
- Claude: **the main objects, seen elsewhere** (the founder, 2026-11-25;
  `docs/contexts/`). Note 1, the key equation: the decoder's key equation
  is Thiele's confluent continued-fraction interpolation with knots in
  GF(2²⁴); four questions with predictions committed (`docs/paper/QUESTIONS.md`).
  Answered the same morning: the double-knot step is the confluent step
  with a shifted derivative (the decoder's trick); triple knots cost more;
  a superfast elimination needs far more qubits than it repays; a double
  node's local step is half divisions (two inverses, 384 of 780). Next:
  object 2
- Claude: **the portfolio track** (the founder, 2026-11-24: start from
  the public best; then two tracks).
  Kaggle run "Involute portfolio rebuild 2" (06:14 to 07:17 UTC, from
  4eceb13) rebuilt all three circuits of the public dataset "VQCC
  Own-Circuit Portfolio" (v17, Apache 2.0) from its generators, each
  byte-identical to the published file (`complete: true`), and every
  official verifier passed under both salts: `invsqrt` 28.67 times the
  reference, `dqi` 72.55 (72.22 under our salt, one failed shot),
  `dfthcsos` 11.38; 28.71 together, against our own best of 3.47. Run 1 had
  stopped at the inverse square root's 17th stage: Kaggle decompresses
  the `.gz` files in a dataset, and run 2 gave back the seven its source
  names, before packing; the build then ran through on its first try. The gated `submission.zip` (SHA-256 582d0acb…) was
  submitted at 11:03 UTC with the founder's go-ahead (Kaggle ref
  58825842): public score 28.70796, as the gate's figures predicted (28.708; one failed `dqi` shot would have given 28.664). Our work now moves to improving it,
  first with Gemini's Theorem 19 for `invsqrt` (a reported 65,956
  against the portfolio's 72,440, not yet checked; `docs/LEDGER.md`).
  Our own track continues beside it (the founder: two entries, one
  built from a public portfolio and one not; `docs/RULES.md`, "Two
  tracks"): its best is the sixth submission, 3.47068. Its weakest task
  is `dfthcsos`, still the competition's sample, so a first circuit of
  our own there gains the most; `invsqrt` v2 is reopened for it
- Claude: a working entry of our own on day 1. Our `invsqrt` v1 passed
  the official verifiers under two salts (364,974.73, equal to our
  checker's figure) and scored 1.78529 on the public board. v1.1, the
  same circuit with 35 division steps instead of 37 (#10), passed them
  too (351,531.65, again equal to ours) and scored 1.80776.
  The first official run had stopped at reading the file: kickmix wants
  every angle written with a point (#9)
- Claude: `dfthcsos`: our own loaders are written (#8), but on the
  baseline factorization they gain nothing: its words pass only at 12
  bits (`docs/analysis/dfthcsos-baseline.md`). The hosts' starter kit is
  read, a cost model of our own reproduces the official figures it is
  tested against, and a
  factorization of about 1,200 rows passing at 7 bits would be about 8
  times the reference (`docs/analysis/dfthcsos-starter-kit.md`). Our
  one-body word optimizer cuts error_1 4.6 to 6.9 times on the
  reference's own h1', so the one-body rows pass down to 8 bits; what
  stops fewer bits is error_2 from the rounded two-body rows (303 mHa
  at 7 bits); rounding also raises E_gap and with it λ_eff (49.3 to 62.4
  at 7 bits). Fit 1 (both runs done) found that training is the first
  obstacle: no shape reached the 20 mHa limit even before rounding (the
  best, (9, 127, 46), 52.2 mHa), and λ_eff came out at 62 to 74, not 47.
  Fit 2 is not run. Fit 1b (done) found no pass either: L-BFGS gains
  nothing, a second Adam schedule takes (9, 127, 46) to 44.0 mHa, and the
  larger (12, 127, 46) reaches 35.8; at 12 bits the hosts' encoder adds
  about 12 mHa in quadrature. Fit 1c ((15, 127, 46) and (18, 127, 46),
  a longer schedule) got both to 22.2 mHa and stopped there; neither
  passes, and a pass would be worth only 1.48 and 1.34 times the
  reference, against the public portfolio's 11.38. Our own training route
  was closed at the shapes tried. It is reopened (2026-11-24) for our own
  track at the public chain's shape, (8, 143, 44), as fit 3: the public
  team's notes, read as text, report direct fits there at 14.4 to
  15.6 mHa before rounding, and we never tried 143 vectors per group
- Claude: `dqi`, scoped (`docs/analysis/dqi-scope.md`): the reference
  measured (1,893 qubits, 5.73 million Toffolis), the public best 80 times
  better (900 qubits, 316k Toffolis, decoding in place in the syndrome
  registers); worth more on the board than `dfthcsos` (20 times would take
  1.81 to about 4.9). A bit-exact classical model of the task is written
  (`vqcc/dqi_model.py`, kickmix's own field, read on Kaggle); the error
  weights cluster at 27 to 35, so designs are judged near weight 30.
  The paper behind the public decoders (arXiv:2610.22367) gives a design
  we can build: Berlekamp–Massey in a rescaled form. Written from its
  equations and run on 1.98 million of the verifier's random shots
  (`vqcc/dqi_bm.py`), it needs only ⌈r/2⌉ + 1 coefficients in round r and
  a two-entry stack (no failure seen; below about 1.5 × 10⁻⁶ at 95%
  confidence for a rate the same at every weight, 5.5 × 10⁻⁶ if
  concentrated at the likeliest weight). Structured inputs do break it. Design A, priced (`vqcc/dqi_costs.py`): about 711k
  Toffolis and 1,838 qubits, about 8.5 times the reference (the board
  from 1.81 to about 3.7), estimates. The larger lever is qubits: the public
  decoders work at 900. Design A's gadgets are built and traced
  (`docs/analysis/dqi-design-a.md`): the GF(2¹²) product in 44 Toffolis
  (the reference paper's takes 51) and the inverse in 220, both also run
  clean in kickmix on Kaggle; Berlekamp–Massey forward and back (353k
  Toffolis, 1,864 qubits); σ normalised and ω written over the syndromes
  (167k). Design A0, the whole circuit, is built and traced on branch
  `claude/dqi-scan`. It inverts σ′(β) at every position, 243 Toffolis
  each, and applies the mask's phase as CZs conditioned on classical bits.
  Measured: 1,864 qubits, 1,515,083 Toffolis and 79.6 million
  instructions, about 3.9 times better than the reference if no shot fails
  (`docs/analysis/dqi-design-a.md`). Design A1 (branch
  `claude/dqi-tower`) takes every inverse through GF(8) < GF(64) <
  GF(2¹²): 92 Toffolis a position, 866,918 Toffolis on 1,843 qubits,
  about 7.0 times better than the reference if no shot fails. Both are
  merged (#23, #24), passed the official verifier under two salts with 0
  failures, and are submitted (2.84051 and 3.45271). Next: a decoder
  inside the syndrome registers (design B), where the public decoders'
  900 qubits are worth about 4.2 times again; put to ChatGPT, Gemini and
  DeepSeek as precise questions (`docs/briefs/`). A small step first,
  design A1.1 (#27): the counter and the stack undone earlier, and
  normalisation through the tower, take A1 to 1,829 qubits and 866,634
  Toffolis, 1.6% better (7.08 times the reference if no shot fails).
  It passed the gate ("Involute submit 7") and was submitted on
  2026-11-24: 3.47068, as expected. A0's hidden failure: its scan position checked
  over every D at five positions (40,960 lanes), with no failure, so the
  cause is probably a rare event in the stages A0 and A1 share, under a
  different salt; not yet known. Since 2026-11-24: design B as first
  planned is closed (packet 039's route, `docs/LEDGER.md`); our own
  decoder inside the registers is to be designed afresh from the study
  of the portfolio's decoder (spirals 1 to 3, `docs/PLAN.md`). The A0
  failure hunt stays dropped: A1.1 replaced A0 and showed no hidden
  failure
- Claude: `invsqrt` v2, studied (`docs/analysis/invsqrt-v2-study.md`).
  v1's own levers are nearly spent (about 340k at best). v2 divides by a
  12-bit divisor and carries the correction in the numerator; an exact
  model over every input fixes its arithmetic (worst 0.877 of the
  tolerance: 128-bin table, 18-bit coefficient, product cut at 2¹¹,
  35 steps). Built plainly it comes to about 85 to 95 qubits and 2,700
  Toffolis, about 260k to 290k: a modest step (the first estimate, 75
  qubits and 220k, left out the room the streamed correction needs; the
  note says so). Next: weigh it against the other tasks before building

## Next

The following records the earlier plan, superseded for active competition work by the November 29 closeout above.

The roadmap to day 59, eight spirals (most of about a week), each visiting all
three tasks on both tracks (`docs/PLAN.md`, "The roadmap from day 2").
Spiral 1, days 2 to 8 (to 2026-11-30): understand the frontier.

1. `dqi`: the portfolio's decoder taken apart
   (`docs/analysis/dqi-portfolio-decoder.md`), with predictions beside
   measurements. Traced twice: at the generator's stage lines (stage 3)
   and at function entry and exit (stage 4,
   `docs/course/stages/stage-04.md`). At function boundaries the key
   equation is 54.4% of the Toffolis, the converter 30.7%, the scan
   12.7%, the finish 2.1%, and the classical mask gauge none. The
   biggest pieces: the converter's core (one call each way, 29.0%, the
   largest piece the trace does not break down), the key equation's 420
   pair queries (20.8%) and its synthesis (17.9%). Next for `dqi`: price
   these three against our own gadgets.
2. `dfthcsos`: the public chain of tables understood. The λ_eff floor
   is checked (stage 5, `docs/course/stages/stage-05.md`; a forum
   commenter's bound, via the public notes): no accepted table can score
   below 46.786 × T × Q. The public tables are 0.28 to 0.33% above it,
   so building on them the gains are in Toffolis and qubits. Our own fits
   are 27 to 57% above it, so fit 3 at (8, 143, 44) on Kaggle's GPU
   should also penalise the positive eigenvalues of h⁽¹⁾′ and sign
   mixing. Stage 6 priced loaders: our generic compile costs 703 a
   loader on what the portfolio's loaders load, against their 268.5.
   The table is
   built for its loaders: in every word, bit 7 = bit 6 XOR a product of two
   address bits. Next: read the public loader compiler as text, and see
   how much of the gap is the loader contract's freedom. Still to
   learn: why (8, 143, 44); how the public best passes at 7 bits.
3. `invsqrt`: Gemini's Theorem 19 checked by an exhaustive model, and
   built into the portfolio's generator if it holds.
4. The record of this spiral's lessons starts in
   `docs/analysis/spirals.md` on its last day.
5. The course: each stage's reading and assignment in
   `docs/course/SYLLABUS.md`, a note per stage in `docs/course/stages/`;
   predictions committed before their measurements and logged in
   `docs/paper/QUESTIONS.md`, with the claims checked.
6. Standing, to 2027-01-20: **the unit's quantum form,** built from the
   library the competition produces (`unit/DESIGN.md`, "The quantum
   form"), checked and priced in Toffolis × qubits (spiral 8 in
   `docs/PLAN.md`).

Decision points on day 14 (2026-12-06) and day 30 (2026-12-22)
(`docs/PLAN.md`). Milestone, 2027-01-01: the main attack's best
results and a write-up as its demonstration output, for a funding
application due 2027-01-07; then the final sprint to 2027-01-20
(`docs/PLAN.md`, "The milestone of 2027-01-01").

## Open questions

- **For the founder: the forum condition.** The repository is public on
  GitHub (your decision, 2026-12-20). The rules' clause C5(d) allows
  sharing code "if made available to all Participants on the forums".
  A GitHub repository is public but not on the forums. (Not yet checked:
  whether the competition's full rules add a separate public-sharing
  clause; `docs/RULES.md` quotes C5(d) and C6(a) only.) Recommendation:
  post one link to this repository in the competition's discussion
  forum, so that the sharing
  is plainly the kind the rules allow; competitors can already find it,
  so the link adds little exposure.

- **For the founder: sharing before 2027-01-20.** The rules' clause C5(d)
  opens "No private sharing outside of Teams." We read that as the
  heading of its next sentence, which names code and data, so prose
  would not be covered (`docs/RULES.md`, "Publication and write-ups").
  A stricter reader could disagree. Recommendation: before 01-20, send
  the funder the method and public facts only, with nothing about how
  our circuits work, and send the full write-up after 01-20. This keeps
  the risk near zero at little cost.

- **For the founder: names of published authors.** Our rules say our own
  writing credits work by title, and a name appears only where a licence
  requires it; the founder: "no names, unless necessary". But
  `docs/references/` and the ledger already name the authors of the
  papers we read, as academic practice does, and a write-up's references
  would have to. Recommendation: name published authors in citations;
  the "no names" rule keeps covering private people, competition
  participants and their handles. Until the founder answers, the course
  cites readings by title and link only.
- **Open: the Apache 2.0 NOTICE and a Kaggle submission.** A submission
  carries only the circuit files; whether the licence asks for its
  NOTICE to travel with them is not settled. To settle before the final
  submissions: check whether the metric accepts an extra NOTICE file, or
  ask the hosts (a forum post needs the founder's agreement).
- **For the founder to confirm: privacy gives up one prize.** With no
  public notebook of ours, we cannot win the longest-leader prize, which
  needs public notebooks and counts until 2027-01-04
  (`docs/RULES.md`). Recommendation: confirm, and keep everything
  private, as you decided; leading the public board for long would need
  the public best first.

## Decided

- 2026-11-29 (later still), founder, on when to stop: "let's stick to the plans
  to wrap up in a week, but make an assessment beforehand. ... We can go week
  to week and once we have exhausted all our ideas on how to improve, or when
  each improvement takes too much time and effort to warrant the improvement.
  But if we are moving forward and coming up with new solutions and making
  good progress, learning a lot along the way, then we can keep it going." So
  a weekly review, the first by day 14 (2026-12-06), decides whether the
  own-track rounds continue another week.
- 2026-11-29 (later), founder, on a second week: "We should be able to make
  progress in the second week as well. Let's keep Gemini's designs in mind
  if we have time to try new designs to implement. Let's not write them off
  yet. ... Let's not be limited by our own expectations." So the own-track
  rounds run through day 14 (2026-12-06), the plan's first decision point,
  and Gemini's designs (the master packet and the DQI decoder file) are
  candidates to build, in order of value and risk, not only records.
- 2026-11-29, founder, on the competition's last week: "let's get our best
  scores our own and then stop. ... Let's get something up that is ours,
  that's the criteria. That we should have a unique solution, even if
  slower overall." And before it: "this was never about winning, just
  about showing how to approach a subject with no background knowledge
  and enter a competition and learn and develop. It was a demonstration
  and still is." So:
  - about a week of rounds on our own track, then the competition work
    stops and is written up;
  - our own track's entries may be submitted when they pass our gate,
    within the five a day ("Yes to both");
  - both final submissions are our own entries, not the portfolio's;
  - the temporaries census (#77) is parked, open, with its reasons;
  - a website, where the work continues, is aimed at 2027-01-01, with the
    earlier projects brought together in a presentable form. What it may
    carry before 2027-01-20 follows `docs/RULES.md` ("Publication and
    write-ups") unless the founder decides otherwise.
- 2026-11-27, founder, on names and the email address: "Username is fine.
  First name is fine. Last name will be fine soon. Going public end
  anonymity." Then: "my email address is the publicly available way to
  contact me. I want my email address to be found." So the commits that
  carry the founder's email stay as they are, with no rewrite of `main`;
  this settles the open question of the same name. Recorded in
  `AGENTS.md` ("Personal data").
- 2026-11-25, founder, on the budget: "the auto-renew somehow reactivated" ChatGPT's
  most expensive plan, which includes Codex; "Since the month is already paid for, we
  might as well get the most of it. It does change the ChatGPT cost to $200/month, which
  means we can no longer claim a $150/month budget. Now, with other changes too, to around
  $335/month. For the record." Recorded in `docs/LEDGER.md` ("Resources"), the README,
  `docs/PLAN.md` and the paper's question 1. The founder's idea: give ChatGPT in Codex
  coding tasks, and assess how far its code works. Claude's proposal went to the founder
  the same day; the setup waits on the founder's answer.

- 2026-11-25, founder, on turning to engineering: "I also favor a pivot to
  engineering now, keeping our mathematical work in the background, it
  should help with the engineering design now, even if it didn't provide
  any saving." The founder asked ChatGPT and Claude the same question;
  their answers agree, and the working rule taken from both is in
  `docs/PLAN.md`, "From mathematics to engineering": engineering is the
  main work from now (about 80% of effort), open-ended mathematics ends on
  2026-11-27, a first engineering checkpoint on 2026-12-01, and day 14
  (2026-12-06) as planned.
- 2026-11-25, founder, on looking for new ideas: "There is no guaranteed
  saving. You dig for gold not because it is guaranteed to be there, but
  because it might be there. And if it isn't, you move to the next
  promising location. ... I'm looking for new ideas, new perspectives,
  new avenues of approach, not guarantees of saving. We learn along the
  way and therefore no time or effort is lost, much is gained even when
  nothing is saved." So the study of our objects in other contexts
  (`docs/contexts/`) is judged by what it teaches; a time box only says
  when to move to the next location.
- 2026-11-25, founder, on models: "we should stick with Qwen2.5 Coder,
  since that was provided for the competition. ... we use what they give
  and stay limited to Qwen2.5 Coder." So the only model inside our
  search loops is Qwen2.5-Coder, run on Kaggle's GPUs; Kaggle's AI quota
  (Community Benchmarks) is not used. Before this decision, one private
  test task was pushed there and Kaggle ran it once by itself on its
  default model, Gemini 3.8 Flash: our own two field-multiplication
  problems, no competition data, $0.15 of the free quota. Its answers are
  not used. (Our collaborators ChatGPT, Gemini and DeepSeek work in their
  own apps, as before.)
- 2026-11-25, founder, on results that close an avenue: "Deepening of
  understanding is an investment worth making, even if we find nothing, we
  gain by looking, by searching, by investigating, by making the attempt.
  No save is fine. Each time we rule out one possible avenue, we gain a
  clearer picture of the whole territory."

- 2026-11-25, founder, on pace: "it takes ChatGPT much longer to reply
  for each turn. That is fine, it means work is being done, but it also
  means we should plan for a few Gemini cycles for every one ChatGPT
  cycle." (`docs/briefs/README.md`, "Pace")

- 2026-11-24, founder, on briefs:
  1. Reading: "please continue to provide ChatGPT with some reading
     material, maybe one paper per turn".
  2. Then: ChatGPT opens links and has no input file limit, so their
     files are longer, with links and "suggestions for avenues to pursue
     with a choice to pursue any of those avenues"; each file is tailored
     to the limits and abilities of its reader, and a small file stays
     the common form for the others. On choice: "even precise
     instructions should leave some room for choice to enter."
  3. Then, each collaborator's work: ChatGPT continues as now. Gemini:
     "I would rather keep Gemini focused on more limited tasks that are
     not as open ended and also have a fixed bound on output", since long
     answers fail; yet "Gemini has a capacity for mathematical development
     that is worth pursuing", so Gemini takes small mathematical
     explorations, theorems and proofs, one step at a time. DeepSeek, once
     a day, uses their two or three turns for an audit or critical
     analysis of the day's work. "This leaves you to write the code."
     (`docs/briefs/README.md`)

- 2026-11-24, founder, on the calendar, in order:
  1. "I want to push the Quantum AI timeline up so that we can have it
     done, or have our best results targeted for Jan 1, one week before
     the application deadline. That way we can provide a paper on this
     competition as well."
  2. The technical lead proposed:
     - a results snapshot and a paper draft on 01-01, the paper being the
       method (predictions committed first, claims checked, failures
       kept, independent review) with this competition as its case
       study;
     - the competition worked to 01-20;
     - the paper kept to prose and private until then;
     - a check of the rules. The
     founder: "Agreed, record it and check the rules".
  3. Then, on what the date means: "the competition does not end Jan 1.
     Setting that as a project deadline is a way of setting an
     intermediate goal with a demonstration output to mark that stage.
     If we are making progress and still improving designs, of course
     we will continue to work until the competition deadline. ... We
     will have almost three full weeks in that final sprint."

  Recorded in `docs/PLAN.md` ("The milestone of 2027-01-01") and
  `docs/RULES.md` ("Publication and write-ups").
- 2026-11-24, founder, on a possible write-up: "The paper shouldn't
  steer anything. It just frames things to make us more careful and
  meticulous now, that is all. It is to motivate good bookkeeping. We
  may never write anything up. But we want to be prepared, in case that
  decision is made." And: "the goal is to be prepared in case something
  happens, not to assume or predict what is going to happen, just
  prepare for possibilities." (The founder corrected "should" to
  "shouldn't" in the first sentence.) Earlier the same day: the
  competition is "something that may be written up later and described
  for some scientific reasons". Hence `evidence/` and
  `docs/paper/QUESTIONS.md`.
- 2026-11-24, founder, on pacing: "can we change day to cycle or stage.
  We need not be limited by calendar days. If we can get through three
  "days" worth of actions in one day, or, conversely, if we take three
  days to cover one "day" of the plan, this should be fine. So let's
  call them stages and let them align with the days according to our
  plan, but we should continue working. So finishing the goals for the
  day does not mean go home and come in tomorrow morning, it means
  moving to the next stage. We need to build flexibility into the
  timing, pacing, planning, and scheduling." Recorded in `docs/PLAN.md`,
  "Pacing", and `docs/course/`.
- 2026-11-24, founder, on running the 59 days as a course: daily
  reading known in advance and shared by the whole team, assignments
  and a final, the knowledge stored as it is gained. Recorded in
  `docs/course/`.
- 2026-11-24, founder, on two tracks: "We should keep two entries: one
  built from a public portfolio and one not. We can run two parallel
  tracks and only submit the one that is eligible." Recorded in
  `docs/RULES.md`, "Two tracks"; the final two submissions stay the
  founder's to choose. And: "We can still reverse engineer the public
  code without using it." Recorded in the same section: public code is
  read and understood, the method is written down in our own words, and
  our own code is written from that note. And, for both tracks: "We
  should be learning from the public code, not just using it. Maybe to
  get code running at first, but then the goal would be analysis and
  reverse engineering. Knowing why something works, not just that it
  works." Recorded in `docs/RULES.md`, "Two tracks": every public piece
  we run gets a note in `docs/analysis/` that explains why it works,
  tested by predicting its figures with our own model before measuring.
- 2026-11-24, founder, on our base: "Go with the portfolio, submit it."
  The public portfolio, rebuilt from its own generators (28.71), is our
  base, not the public best's files (33.17), which are built partly on
  public circuit files the hosts rule out for prizes. On our reading the
  portfolio stays eligible; the hosts have not confirmed it (topic
  761020, on stored fit outputs and public code, is unanswered). The
  rest of the public best is added piece by piece where its generators
  are public.
- 2026-11-24, founder, on what we are here for: "our goal is not to win,
  but to learn, to improve, to adapt to a challenge. Learning is
  winning, in a real sense". And later the same day: "We have nothing
  to lose, but time, and if we are learning, the time is not lost, it
  is most valuable."
- 2026-11-24, founder, on starting from the public best: "Yes, start from
  the public best. Or do whatever you need to ensure we take advantage of
  all information available." The technical lead's reading, for prize
  eligibility: public generator code under an open licence is used, run
  by our own code and credited; a circuit file the public work publishes
  is never copied into a submission in its place (the hosts' ruling,
  `docs/RULES.md`, "Our submissions", item 2, which also lists the
  generators' other inputs). Choosing this base over the public best's
  files was put to the founder and decided the same day ("Go with the
  portfolio, submit it", above). The first use: the public
  dataset "VQCC Own-Circuit Portfolio" (Apache 2.0) rebuilt from its
  generators, Kaggle run "Involute portfolio rebuild 1".
- 2026-11-24, founder, on names: "no names, unless necessary." A licence
  that requires a name (the NOTICE of an Apache 2.0 work we build on) is
  such a case; the NOTICE is carried unchanged beside the code it covers,
  and our own writing still credits by title.
- 2026-11-23, founder: "I have switched off the learning-from-my-data
  feature." This answers the open question on the setting that lets each
  AI app train on the founder's conversations. Our designs may now go
  into the briefs for ChatGPT, DeepSeek and Gemini, marked as ours and
  private (`docs/RULES.md`). Asked whether that covers all three apps:
  "Yes, each app data sharing was switched off individually." The first
  three briefs, on decoding `dqi` inside the syndrome registers and on
  `invsqrt`, are kept in `docs/briefs/`.
- 2026-11-23, founder: "We do not have resources, but we have
  strategy." The technical lead's way of working from it: every idea is
  priced before it is built, checked exactly and cheaply first, and each
  AI model gets a narrow brief with a checker.
- 2026-11-23, founder: "And now, bless those that are freely making
  their code public, we will be more strategic, utilizing all public data
  from the leaderboards, notebooks, discussion boards, research papers,
  and our project archive. And we will keep the details of our solutions
  private until after the competition." The technical lead's reading of
  what that takes is in `docs/RULES.md`, "Ours stays private"; two points
  of it are put to the founder (Open questions).
- 2026-11-23, founder: "Also consider the discussion boards for the
  competition. We should make it a regular process to check the posted
  notebooks and ongoing discussions." Hence the daily watch
  (`docs/watch/README.md`), a scheduled task at 20:47 UTC.
- 2026-11-23, founder, on what others share: "let's see what we can
  learn from them without copying their code, just the way they approach
  solving the problems." Hence ideas, not code
  (`docs/analysis/public-approaches.md`). Changed on 2026-11-24 (above):
  public generator code may now be built on.
- 2026-11-23, founder: "You may submit from my Kaggle account and to my
  Kaggle account. You can add it to your list of official activities, and
  place managing the project Kaggle account alongside managing GitHub
  repos for the project." The grant has no conditions. The technical
  lead's own safeguards (`docs/RULES.md`, "Our submissions"; handbook
  decision 0009): every submission passes our gate first and is reported
  to the founder the same day; the two final submissions, and team
  invitations and mergers, are left to the founder. The recommendation
  the founder answered also asked that each submission beat our previous
  best; the gate drops that, since a test or a probe need not.
- 2026-11-23, founder, on the three days: "We get something up and
  running in three-days and then spend the rest of the time improving
  upon it. That is how understood the three-days idea." Hence the
  plan's first goal, a working entry of our own, met on day 1
  (`docs/PLAN.md`).
- 2026-11-23, founder, on the technical lead's recommendations: "Yeah, go
  ahead with your suggestions." Hence:
  - **Licence:** the repository stays CC0 1.0 when it becomes public, and
    submitted code is licensed under Apache 2.0 as the rules ask
    (`docs/RULES.md`).
  - **Settings:** squash merges only and head branches deleted after
    merging, as P9 asks. The founder sets these: Claude has no access to
    the repository's settings, and their attempts to delete merged
    branches were refused (HTTP 403). Changed 2026-11-24: the merge
    method is now merge commits (`AGENTS.md`; P9 lets each repository
    choose its method), so that a prediction's commit stays on `main`;
    most merges since #10 already used them. For the founder: set the
    repository to allow only merge commits.
  - **The first commit's email address** stays as it is.
  - Also: the parallel study read next, and the public best `invsqrt`
    circuit taken apart. The question of a standing go-ahead for
    submissions had no recommendation when this was said, so it stayed
    open; the founder answered it later the same day (the Kaggle entry
    above).
- 2026-11-23, founder, on the competition: "Yes, definitely an attempt. I
  have been looking for something like this to attempt. Even failing would
  be a success. A three-day attempt seems unnecessarily short." Then:
  "Every prize is possible but not likely. That is the point." And: "But
  really, the point is to learn and to push with a goal, for a purpose,
  under a deadline, with real stakes." And: "motivated by the
  *possibility* of winning and the *inevitability* of learning." Hence a
  full attempt over the 59 days to 2027-01-20 (`docs/PLAN.md`); the
  order of work and the decision points are the technical lead's.
- 2026-11-23, founder, on the team: "Yes, but we also have ChatGPT,
  DeepSeek, and Gemini." Hence briefs for each, independent attempts, and
  every contribution credited (`docs/LEDGER.md`).
- 2026-11-23, founder, on the budget: "this was done with one person and
  no budget but $150/month in AI app costs." Hence the resources ledger
  (`docs/LEDGER.md`).
- 2026-11-23, founder, on the unit: "can we make a clean pivot and turn
  this competition into a way of developing our neural unit that you
  designed? Or would you design a different unit for this purpose? Either
  way, the goal is to utilize everything we were already doing, but give
  it real data, tests, benchmarks, others doing the same, and much more.
  But this is not meant to be disconnected or something different." Hence
  the unit's quantum form, whose three costliest operations are the
  competition's three tasks (`unit/DESIGN.md`); the classical form's tests
  wait until after 2027-01-20 (the technical lead's order).
- 2026-11-23, founder: "Ok, Involute repo is up and private, with CC0 for
  when it turns public after the competition." The name was the technical
  lead's proposal.
- 2026-11-23, founder, earlier the same day (in TriNet's conversation), on
  the unit: "I would rather, at this point, let you design it from the
  ground up. Not starting with TriNet, but starting with an invitation to
  build something from scratch that takes everything we have learned and
  utilizes that knowledge to design a new basic neural processing unit."
  The full words are in `unit/DESIGN.md`.

## Noticed

<!-- Things seen in passing, not yet acted on. -->

- 2026-11-23, corrected the same day: we first noted that the
  factorization lever of `dfthcsos` looked unused in public (λ_eff 46.9
  against the baseline's 49.3). It is not. The public entry sits at both
  accuracy limits (error_1 and error_2 at 0.0199999 Ha, the limit 0.020)
  and 1.2 × 10⁻⁹ Ha above the gap floor (E_gap = 3.9148980012), with
  Λ = 283.1 at (R, B, C) = (9, 127, 46), b_rot = 7, J = 5 (the shape
  from the entry's `submission.npz`, the rest from the verifier's
  output). What is left
  there is a lower Λ at the same accuracy, which is hard.
- 2026-11-23: in the public `invsqrt` circuit, the two levers we checked
  are spent: no qubit can be shared by relabelling, and its precision
  margin is evened out across x (`docs/analysis/invsqrt-public-best.md`).
- 2026-11-23: the public best's `invsqrt` circuit runs at 99.95% of the
  error tolerance (worst at x = 252), so it has no precision margin left
  to trade.
- 2026-11-23: under our second salt the public best's `dqi` circuit
  failed once in 102,400 shots and still passed (R = 1.197 instead of
  1.191). Circuits that fail rarely do fail under new salts.

## Log

- 2026-12-26 UTC · Claude (AI): the quantum circuits work is set aside, not aborted, at the founder's word (decision 0033); a note under "Closed" says what exists, where it stopped and the next step. The competition work stays closed.
- 2026-12-25 UTC · Claude (AI): the competition work is closed, at the founder's word. The daily watch is stopped, Design B closes unbuilt, and round 8 (4.10880) stands as our own track's best. One step is left, his: choosing the two final submissions before 2027-01-20.
- 2026-12-25 UTC · Claude (AI): the daily watch ([docs/watch/2026-12-25.md](docs/watch/2026-12-25.md)). No new ruling; the public best is 33.95316. Topic 772276 has two replies from other participants and no answer from the hosts; it stays with the founder.
- 2026-12-24 UTC · Claude (AI): the daily watch ([docs/watch/2026-12-24.md](docs/watch/2026-12-24.md)). No new ruling; the public best is 33.94667. A new question to the hosts (topic 772276) on cloud AI coding assistants and Competition Data bears on how we work; raised with the founder.
- 2026-12-23 UTC · Claude (AI): the daily watch ([docs/watch/2026-12-23.md](docs/watch/2026-12-23.md)). No new ruling; the public best is 33.94354.
- 2026-12-22 UTC · Claude (AI): the daily watch ([docs/watch/2026-12-22.md](docs/watch/2026-12-22.md)). No new ruling; the public best is 33.83037.
- 2026-12-21 UTC · Claude (AI): the daily watch ([docs/watch/2026-12-21.md](docs/watch/2026-12-21.md)). No new ruling; the public best is 33.68119.
- 2026-12-21 UTC · Claude (AI): Now names the task-board ID for Design B (OP-52).
- 2026-12-20 UTC · Claude: `docs/RULES.md` records the hosts' consolidated prize rule (topic 768065). Our own track already meets it; a prize package would add rebuild instructions and a methodology document.
- 2026-12-20 UTC · Claude: [watch digest](docs/watch/2026-12-20.md), covering 1 to 20 December. Top public score 36.97325; best public notebook 33.65549. Host ruling 768065 on prize eligibility is quoted; it fits our rules, and `docs/RULES.md` is updated separately.
- 2026-12-20 UTC · Claude: found that this repository is public (since its creation on 2026-11-23; the handbook registry has said so since 2026-12-16), while its documents said private until 2027-01-20. Jason decided it stays public; AGENTS.md, README, `docs/RULES.md` and `docs/paper/QUESTIONS.md` now say so. Checked: no competition data is in the files or the history (`.gitignore` keeps it out).

- 2026-12-20 UTC · Jason returned technical leadership to Claude. Codex resumes work as a contributor. [Decision 0012](https://github.com/jasonelias144-svg/policy-handbook/blob/main/decisions/0012-claude-technical-lead.md)

- 2026-11-27: ChatGPT implemented the own-track selected-inverse cleanup, removing 840 emitted CSWAPs at unchanged 1,829-qubit width; exact local audit, full-generator counts and full local regression (264 tests plus 8 subtests) recorded. Official qualification pending (`docs/analysis/dqi-selected-inverse-cleanup.md`).
- 2026-12-07 UTC. Jason appointed Codex acting technical lead for all project repositories. [Appointment record](https://github.com/jasonelias144-svg/policy-handbook/blob/main/decisions/0011-acting-technical-lead.md)

<!-- Newest first. One line per merged change. -->

- 2026-12-20: round 8 submitted (entry 60148555): the decoder with Codex's degree-4 guard (633,294 Toffolis, 1,816 qubits); gate 75 of 75 and 6 of 6, no failed shot; public score 4.10880, as predicted.
- 2026-11-30: round 7 submitted (entry 59132779): the decoder's peak from 1,828 to 1,816 qubits (634,932 Toffolis); gate 75 of 75 and 6 of 6, no failed shot; public score 4.10526, against 4.10527 predicted.
- 2026-11-30: round 6 submitted (entry 59131008): Codex's measurement cleanup of each reverse round's discrepancy (from their Block-Schur experiment of 2026-11-26, never merged before) and ω over only the 35 words the scan reads (the top 35 had been zeroed for a Euclid dropped on 2026-11-23); `dqi` 795,102 → 633,654 Toffolis; gate 75 of 75 and 6 of 6, no failed shot; public score 4.09002, against 4.09003 predicted.
- 2026-11-30: round 5 submitted (entry 59129512): the 66-Toffoli tower inverse in the key equation (795,102 Toffolis); gate 75 of 75 and 6 of 6, no failed shot under either salt; public score 3.79200, against 3.79201 predicted.
- 2026-11-29: round 4 submitted (entry 59127063): our 42-product GF(2¹²) product; gate 75 of 75 and 6 of 6, with one failed `dqi` shot under the empty salt, traced to the decoder's two-entry stack (a shot with three retain rounds; round 3's decoder fails it too; `evidence/runs/dqi-failure-1.json`); public score 3.78797, as predicted, none failed in the hidden draw.
- 2026-11-29: rounds 2 and 3 submitted (entries 59125617 and 59125996, `docs/LEDGER.md`): each passed 75 of 75 checks and 6 of 6 verifier runs under two salts; round 2 (`invsqrt` #94, Gemini's three-product GF(8) inverse in the scan, the gauged chemistry table at λ_eff 48.0528) scored 3.61083 and round 3 (`invsqrt` #95 at 98 qubits, our fifteen-product GF(64) product) 3.75835, both as predicted.
- 2026-11-29: round 1 submitted (entry 59123312, `docs/LEDGER.md`): our own track's first full solution, every circuit built by our code; gate 75 of 75 checks and 6 of 6 verifier runs under two salts; public score 3.47307, as predicted, so no `dqi` shot failed in the hidden draw.
- 2026-11-30: daily watch (`docs/watch/2026-11-30.md`): a third-party snapshot lists 34.9573; current official standings, rule replies and notebook descriptions could not be verified.

- 2026-11-29: daily watch (`docs/watch/2026-11-29.md`): top unchanged at 34.83858; best public notebooks about 33.314, with the 37-qubit inverse square root at 60,640 (half a Toffoli a shot less; embedded, no generator) and chemistry weight refits; a new forum question (topic 762844) asks whether the chemistry bounds must hold for the weights the 10-bit alias prepares, which bears on round 2's margin; the daily briefing explains the DQI draw (seeded by the file's SHA-256 and a hidden salt); no new ruling.
- 2026-11-28: daily watch (`docs/watch/2026-11-28.md`): top 34.83858; best public notebook 33.31064, with a 37-qubit inverse square root at 60,658 (embedded, no generator; ours, the portfolio's, is 72,440); an exchange-rate notebook prices one DQI failure at about 1,450 Toffolis a shot; a public DQI design note (one shared 24-qubit denominator) to read against our decoder; no new ruling, and topics 761896, 762315 and 762400 are unanswered.
- 2026-11-28: the dqi census, temporaries, versions 13 to 17 (Kaggle "Involute dqi census 2"; `evidence/runs/census2-v13.json` to `census2-v17.json`; `docs/analysis/dqi-census.md`, section 5). A read counts only where it sees the lifetime's own content, lanes come back with the content (version 16), and each run checks its totals. On 16,384 shots the figure is 4,385 Toffolis a shot, over the 2,000 bar; with that rule off it is 783, which is not a bound. Probe F1, found after version 17, shows that a Toffoli on content a swap moved in can drop out of the count (10 against a true 11), so no figure is a proven bound. The temporaries stay open. Parking them, or a version 18 that follows each value lane by lane, is the founder's choice.
- 2026-11-27: daily watch (`docs/watch/2026-11-27.md`, covering 11-26 too, when the session was down): top 34.66186; best public notebook 33.28959, from chemistry loaders at 13,108 Toffolis a block and a new 37-qubit inverse square root at 60,774, said to be built from scratch (ours, the portfolio's, is 72,440); no new ruling; the loader-contract and prize-eligibility questions (topics 762315, 761896) are open.

- 2026-11-26: engineering item 2, avenue 1, the dqi census (`docs/analysis/dqi-census.md`; Kaggle "Involute dqi census 2", versions 1 to 12): the founder's method recorded (indexing and divide-and-conquer, "combine-up and divide-down"); the key equation by piece and all 359,597 Toffolis in 106 classes; the converter's core divided into nine levels each way; three ideas closed with their reasons (the pair queries' order, by a proof; the scan's cell, at its floor for one CCZ; renaming, all 890 qubits nonzero at once), the temporaries a measurement could clear open (the tight figure, 1,742 Toffolis a shot, rests on two rules the fourth re-review broke; the figures without them, 5,104 and 5,447, are over the bar), and a fourth, idle qubits, closed by dividing the finish's undo down (`docs/analysis/dqi-finish.md`; Kaggle "Involute dqi finish read", versions 1 and 2): the one stretch with room holds no Toffolis and each of the 16 divisions runs at the peak; the undo costs 3,973 more than its forward because it divides in place, by values no inverse can serve together. Avenue 1 has no candidate yet. Five independent reviews found the temporaries bound unsound (17, then 1,689, then 1,692, then 1,742 as first argued, then the tight 1,742 of version 12); the tool now follows exact terms, drawn shots, undos whose terms do not cancel or whose value was never used, each CSWAP as one gate, and a swap as a read only where it moves its operand, and the earlier claims were withdrawn on meetings PR #7.

- 2026-11-26: Codex added a [Google Quantum AI reading guide](docs/references/google-quantum-ai.md) for all three competition tasks, with links to the full papers and suggested circuit checks. Gemini’s follow-up expands it to 21 papers and identifies a smaller test of the P450 angle selector.

- 2026-11-25: daily watch (`docs/watch/2026-11-25.md`): top 34.34445; best public notebook 33.25229, a merge with a new `dqi` decoder of untraced origin; free (zero-amplitude) words shorten the loaders to 3,310 a pass; the board's `dqi` draw follows the file's hash; no new ruling.

- 2026-11-25: the budget recorded as changed: about $335 a month in AI apps from 2026-11-25 (ChatGPT's top plan, $200 a month with Codex, renewed itself), the founder's figures ("Decided", `docs/LEDGER.md`).

- 2026-11-25: the portfolio under eight salts (Kaggle run "Involute portfolio eight salts", `evidence/gates/portfolio-eight-salts-735d9320.json`): rebuilt again from its generators, every file check and all 24 verifications pass; `dqi` has one value error in 102,400 at two of eight salts (+0.46% on its cost there), `invsqrt` and `dfthcsos` vary by less than 0.0002% and not at all. Evidence, not a guarantee: the private salt is none of these.

- 2026-11-25: engineering item 2, second measurement (`evidence/runs/dqi-compare-2.json`): the public decoder works in place in the syndrome registers and clears temporaries by measurement (31,596 measurements of syndrome qubits outside the scan, against our 84; half to a third of our Toffoli touches on work qubits); on our side the key equation leans hardest on work qubits (71% and 72% of its Toffolis against the converter's 52% and 50%), so it is the first candidate; next, a costed design read from the generator's key-equation code.

- 2026-11-25: engineering item 2, first measurement (`evidence/runs/dqi-compare.json`): the public decoder's 41,000-Toffoli saving lies in the parts computed before the scan and undone after it (21,028 and 17,939), not in the scan; it measures more there; key equation or converter still to settle; its ten approximate rewrites save 8 Toffolis and cost 4 value errors at the default salt, so they are not for our track.

- 2026-11-25: engineering item 1 (`docs/analysis/engineering-1-public-best.md`): the public best (33.21180) rests on published circuit files in every task, so none of it can join our portfolio track; the gap (1.157 on the score) is `invsqrt` 1.059, `dfthcsos` 1.056, `dqi` 1.034; our order: an eight-salt gate, then `dqi`'s 41,000 Toffolis, then a loader compiler after the public layout, `invsqrt` as a collaborator brief.

- 2026-11-25: our flip-graph search over F₄ for a 13-product algorithm for F_{4⁶} (`evidence/audits/f4-flip-search.txt`): calibrated (5, 8 and 11 terms at n = 3, 4, 5, against bounds 5, 8, 10), it found nothing below 14 in two 40-minute runs, and the F₂ walk nothing below 42; the walks' plus move replaced by Kauers and Moosbauer's (ours had been undone by the merge rule); every algorithm found checked by separate code (`tools/check_f4_algorithm.py`). The line is parked (`docs/PLAN.md`); Gemini's brief -14 holds the lower side.

- 2026-11-25: ChatGPT's packet 050 checked here (`tools/check_packet050.py`): the 27-term Ψ block inside the 173-term query holds exactly, so a 26-term Ψ would give 172; no saving; one run of our own walk found nothing below 27, and the Ψ target is parked. The founder's turn to engineering recorded ("Decided"; `docs/PLAN.md`, "From mathematics to engineering").

- 2026-11-25: `dfthcsos` fit 3a recorded (`evidence/runs/fit3a.json`): the hosts' trainer at the public shape (8, 143, 44), two starts on two GPUs, fails at 12, 8 and 7 bits; both starts end at λ_eff 65.7, 40% above the floor, so the public table was not made by the plain trainer.

- 2026-11-25: Gemini's answer to brief -13 checked here (`tools/check_gemini_towers42.py`): no GF(2¹²) algorithm of length 41 or less in the subfield towers or among Chudnovsky-type algorithms with non-special divisors, over F₂ or through F₄; every part holds, and both 42-term constructions were built and checked; the open door is 12 ≤ μ₄(6) ≤ 14 (39 binary products at 13); Gemini's next brief (`docs/briefs/2026-11-25-14-brief-for-Gemini.md`) asks for μ₄(6) ≥ 13.

- 2026-11-25: Gemini's answers on μ₂(12) ≥ 35 checked here (`tools/check_gemini_mu12.py`): every part holds, the goal is still a conjecture; integral dual counts do not settle it either (ours); the survey's μ₂^sym(12) ≤ 42 is the decoder's length; Gemini's next brief (`docs/briefs/2026-11-25-13-brief-for-Gemini.md`) asks first for a length-41 algorithm.

- 2026-11-25: the main objects, seen elsewhere (`docs/contexts/`, the
  founder's suggestion): note 1 finds the `dqi` key equation to be
  Thiele's confluent continued-fraction interpolation with knots in
  GF(2²⁴) (checked in our own code, `tools/thiele_knots.py`), with four
  predictions committed and three answered (the decoder's shifted
  derivative, `tools/confluent_knots.py`; triple knots cost more; a
  superfast elimination needs too many qubits); the Qwen2.5-Coder probe
  finished (14B and 32B
  no better than the 7B), so the Qwen search loop is dropped.

- 2026-11-25: the `dqi` pair query read and solved for: every Toffoli is
  in one bilinear list (173 or 183 terms), D ⊕= x·N and Z ⊕= (h·x + tr x)·N²
  in GF(2²⁴) (`docs/analysis/dqi-pair-query.md`); ChatGPT's packet 049
  checked here (the same map from the source; their tables equal our own
  trace's term for term; the current recipe is at its floor; no saving), and
  their next brief (`docs/briefs/2026-11-25-12-brief-for-ChatGPT.md`); the
  first Qwen probe: the 7B cannot find Karatsuba; a flip-graph walk of ours
  found nothing shorter.

- 2026-11-25: this week's GPU hours planned and two runs sent to Kaggle
  (the Qwen2.5-Coder probe and `dfthcsos` fit 3a); the founder's note on
  a second Kaggle account, deleted the day it was opened, in
  `docs/RULES.md`.

- 2026-11-25: Gemini's next answer checked here (27 ≤ R(6, 2) ≤ 30,
  confirmed by our checks, among them 145 real [26, 6, ≥ 12] codes) and
  their next file, which recommends μ₂(12) ≥ 35
  (`docs/briefs/2026-11-25-11-brief-for-Gemini.md`); their record,
  updated from a whole-window share, is kept privately.

- 2026-11-25: ChatGPT's packet 048 checked here (no saving; a 76-gate
  local phase from one dual-number product, the converter's 17-word
  modular core priced, Cartier closed as a converter, a global norm
  identity; every finite claim we rebuilt holds), and their brief
  `docs/briefs/2026-11-25-10-brief-for-ChatGPT.md`, which replaces -9
  (not sent). Their record, updated, is kept privately.

- 2026-11-25: ChatGPT's packets 046 and 047 checked here (no saving; the
  first-Euclid shortcuts refuted, the converter an exact Bézout/Hankel
  operator, the 64-against-12 degree separation, a 79-gate controlled
  quotient phase; every finite claim we rebuilt holds, their counts
  exactly), our brief's mixed totals corrected (359,597 in our entry's
  file; 316,000 is the public best's), and their next brief
  (`docs/briefs/2026-11-25-9-brief-for-ChatGPT.md`). Their conversation
  record is kept in the private records repository.

- 2026-11-25: Gemini's next answer checked here (17 ≤ R(4, 2) ≤ 18,
  confirmed by our exhaustive check of every shape of length 15 and 16)
  and their next file, with the GF(64) overlap table
  (`docs/briefs/2026-11-25-8-brief-for-Gemini.md`).

- 2026-11-25: Gemini's next answer checked here (R(3, 2) = 12, confirmed
  by our exhaustive search, so a shared factor saves nothing in GF(8);
  26 ≤ R(6, 2) ≤ 30) and their next file
  (`docs/briefs/2026-11-25-7-brief-for-Gemini.md`).

- 2026-11-25: Gemini's tower theorem checked here (with its step recipes,
  no chain of subfields inverts in GF(2¹²) below 66 by norms; ours is the
  unique cheapest; two corrections), a flip-graph search on the smallest shared-factor
  case (nothing below 12), and their next file
  (`docs/briefs/2026-11-25-6-brief-for-Gemini.md`).

- 2026-11-25: ChatGPT's packet 045 checked here (34 ≤ μ₂(12) ≤ 42 stands;
  curve interpolation cannot beat 42; division schedules trade gates for
  qubits; no saving; their correction of our wording accepted) and the
  next brief, from arithmetic to structure: the converter, 29% of the
  decoder (`docs/briefs/2026-11-25-5-brief-for-ChatGPT.md`).

- 2026-11-25: Gemini's theorem checked here (for n ≥ 5 no derivative of
  Tr(βx⁻¹) is affine, so the inverse phase has full nullity; the
  exceptions n = 2, 3, 4 match our computation made beforehand) and their
  next file (`docs/briefs/2026-11-25-4-brief-for-Gemini.md`).

- 2026-11-25: Gemini's first bounded answer checked here (μ₂(12) ≥ 34 by
  codes, so at most 8 products below our 42; the finite parts confirmed by
  our own code) and their next file, a choice of three
  (`docs/briefs/2026-11-25-3-brief-for-Gemini.md`). Their share link kept
  every formula as LaTeX; read here by rendering it in a headless browser.

- 2026-11-25: ChatGPT's packet 044 checked here (the packed synthesis chain
  does not compose; its repair costs one product more a step; closed, with
  our own count of how often it fails), the shared field module
  `tools/gfield.py`, and two briefs: ChatGPT's first in the longer form,
  with one reading and four avenues, and Gemini's first bounded file
  (`docs/briefs/2026-11-25-1-brief-for-ChatGPT.md`,
  `docs/briefs/2026-11-25-2-brief-for-Gemini.md`); the reading log
  (`docs/references/reading-log.md`).

- 2026-11-24: briefs fitted to each collaborator: for ChatGPT, longer
  files with linked sources, one reading and avenues to choose from; for
  Gemini, small bounded mathematical questions; for DeepSeek, a daily
  audit of the day's work; room to choose in every brief
  (`docs/briefs/README.md`).

- 2026-11-24: the public `dqi` synthesis step read from its module: a
  CRT step in GF(2¹²)[x] whose head is stored as a residue modulo a
  public irreducible quadratic and recovered in the undo by a division
  in GF(2²⁴), about 341 Toffolis a step (`docs/analysis/dqi-portfolio-decoder.md`).

- 2026-11-24: ChatGPT's packet 043 checked here (packed encodings of a
  degree-one synthesis step, equal cost each way and no division; at
  least 4 gates for an inverse phase; all confirmed by our own code) and
  the next brief, a packed chain to replace the public synthesis
  (`docs/briefs/2026-11-24-8-brief-for-ChatGPT.md`).

- 2026-11-24: ChatGPT's packet 042 checked here (the synthesis step costs the
  same both ways with a live quotient; a computed quotient's information
  must be kept; the inverse's schedules and its 36-gate erasure; all
  confirmed by our own code) and the next brief for ChatGPT, a step that
  stores a degree-one quotient in place
  (`docs/briefs/2026-11-24-7-brief-for-ChatGPT.md`).

- 2026-11-24: the watch: the top at 34.26; the best public notebook at
  33.21 with shorter chemistry loaders, whose text describes the public
  loaders' layout (paired products); a forum lower bound for loaders;
  no new ruling (`docs/watch/2026-11-24.md`).

- 2026-11-24: stage 6 measured: one `dfthcsos` loader priced with our own
  compile (703 Toffolis against the public's 268.5), and a structure in
  the public table found (bit 7 = bit 6 XOR one product of address bits),
  beside the predictions committed first (72ba8a3); four prediction-log
  rows; two ledger rows.

- 2026-11-24: ChatGPT's packet 041 checked here (erasing work by
  measurement: proved by them, confirmed by our own statevector
  simulation) and the next brief for ChatGPT, the in-place step
  (`docs/briefs/2026-11-24-6-brief-for-ChatGPT.md`).

- 2026-11-24: ChatGPT's packet 040 checked here on every input (the
  42-product table, its circuit, the 66-AND inverse; no saving on the
  product itself) and the next brief for ChatGPT, Question 2 on erasing
  work by measurement (`docs/briefs/2026-11-24-5-brief-for-ChatGPT.md`).

- 2026-11-24: stage 5 measured: the `dfthcsos` λ_eff floor (46.786), a
  forum commenter's bound via the public notes, checked step by step
  against the verifier's code beside the predictions committed first
  (4c0749e); four prediction-log rows, a claims-log row and a ledger
  row; the reading script.

- 2026-11-24: a brief for ChatGPT after their packet 039, from stage 4's
  measurements (`docs/briefs/2026-11-24-4-brief-for-ChatGPT.md`); given
  to the founder. Gemini's follows ChatGPT's answers (the founder).

- 2026-11-24: stage 4 measured: the portfolio's `dqi` decoder traced at
  function entry and exit on Kaggle (the tags change nothing else),
  beside the predictions committed first (0f3bafd); four prediction-log
  rows; the stage's handout; the decoder's note
  (`docs/analysis/dqi-portfolio-decoder.md`) started; the trace script,
  `tools/stage4_parts.py` with its tests, and four records in
  `evidence/runs/`.

- 2026-11-24: the milestone of 2027-01-01 (the founder's): best results
  and a write-up by then, the final sprint after; the competition's
  rules on publication read and summarised in `docs/RULES.md`.

- 2026-11-24: stage 3 measured: the portfolio's `dqi` decoder traced by
  stage on Kaggle (its counts and registers equal to the published
  file's), beside the
  predictions committed first (506f999); two prediction-log rows; the
  trace script and its records in `evidence/runs/`.

- 2026-11-24: stages, not days: the course's days renamed stages, each
  with a planned date; finishing a stage starts the next; the plan's
  pacing section (the founder's words).

- 2026-11-24: the evidence behind the ledger moved into `evidence/`
  (20 files, with an index of hashes); the course (`docs/course/`); the
  questions a write-up might answer, with the claims and prediction
  logs (`docs/paper/QUESTIONS.md`); the founder's words on preparing
  for possibilities.

- 2026-11-24, a lapse, recorded: a notebook site that ChatGPT's Sites
  feature built from the founder's account, from a starter prompt the
  app suggested, could be read by anyone with its link for some hours.
  It held ChatGPT's checkpoints 038 and 039 (039 includes our brief of
  2026-11-24, with private results) and its summaries of them. The
  founder made it private the same day; every address on it now asks
  for a sign-in. The founder had made its link public only to share it
  with the technical lead; the record shows no other sharing of it. Our
  copies of those checkpoints hold no competition data files and no
  verifier code (searched; the code in them is our collaborators' own
  check scripts), so on our reading rule
  B4(b) is not engaged; the site's own copies could not be compared
  byte for byte once it was private. A rule added (`docs/RULES.md`,
  "Ours stays private"); the three leads it raised and its two scales
  are in the ledger.
- 2026-11-24: the public portfolio submitted (28.70796) with the
  founder's go-ahead; the founder's words on our base, our aim and two
  tracks; the ledger's ideas given evidence and stage, and three new
  leads.

- 2026-11-24: the public portfolio rebuilt from its generators and gated
  (28.71; held for the founder's answer on our base).

- 2026-11-24: `dfthcsos` fit 1c's results (both shapes 22.2 mHa, no
  pass); our own training route closed.

- 2026-11-24: starting from the public best: the founder's decisions
  (public generator code, names only where necessary), the rules that
  follow, and the Kaggle run that rebuilds the public portfolio.

- 2026-11-24: `dfthcsos` fit 1b's results (no arm passes; the best,
  (12, 127, 46), 35.8 mHa unrounded) and the fit 1c run (R = 15 and 18).

- 2026-11-24: `dfthcsos` fit 1's results; fit 2 not run; the fit 1b run
  (L-BFGS, schedules, a larger shape) and its tools.

- 2026-11-24: a brief for ChatGPT after their packet 034 (`docs/briefs/`): the in-place
  `dqi` schedule, round by round.
- 2026-11-24: our sixth submission, with `dqi` design A1.1, recorded.
- 2026-11-23: `dqi` design A1.1: the locator stage's counter and stack
  undone before the inverse opens, and normalisation through the tower:
  1,829 qubits, 866,634 Toffolis (#27).
- 2026-11-23: our fourth and fifth submissions, with our own `dqi`
  designs A0 and A1, recorded; the Log's missing lines (#14 to #24) added.
- 2026-11-23: `dqi` design A1: every inverse through GF(8) < GF(64) <
  GF(2¹²), 866,918 Toffolis on 1,843 qubits (#24).
- 2026-11-23: `dqi` design A0: the scan and the whole circuit in the
  verifier's layout, 1,515,083 Toffolis on 1,864 qubits (#23).
- 2026-11-23: the evening watch: the top at 34.15; a host ruling (no
  public kmx/kmb as input) recorded in `docs/RULES.md`; four notebooks
  and two papers noted (`docs/watch/2026-11-23.md`) (#25).
- 2026-11-23: `dqi`: the GF(2¹²) product in 44 Toffolis, the inverse,
  and Berlekamp–Massey with the stages, built and traced (#22).
- 2026-11-23: the founder's answer on the training setting, and the
  first three briefs kept (#20); a mistaken correction withdrawn and
  ChatGPT's `invsqrt` arithmetic checked on every input (#21).
- 2026-11-23: `dqi`: Berlekamp–Massey measured on the verifier's shots,
  and design A priced (#19).
- 2026-11-23: `dfthcsos`: training the rows on the 7-bit word grid, and
  the fit 2 run (#15).
- 2026-11-23: CI installs scipy, jax and optax, which the tests need (#18).
- 2026-11-23: `dqi`: a bit-exact classical model of the task (#17).
- 2026-11-23: `dqi` scoped: the reference measured, the public route, the
  risks, a plan (#16).
- 2026-11-23: `dfthcsos`: a cost model, a one-body word optimizer, and two
  Kaggle runs (#14).
- 2026-11-23: the v2 estimate corrected: about 85 to 95 qubits built
  plainly, not 75 (#13).
- 2026-11-23: `invsqrt` v2 studied: v1's levers priced, and an exact
  model of v2 that fixes its arithmetic (#12).
- 2026-11-23: our second and third submissions, with our own `invsqrt`
  v1 and v1.1, recorded (#11).
- 2026-11-23: `invsqrt` v1.1, 35 division steps: 351,532, 3.7% better
  (#10).
- 2026-11-23: our own `dfthcsos` loaders, and what the baseline
  factorization leaves (#8).
- 2026-11-23: angles written as kickmix reads them, with a point (#9).
- 2026-11-23: our own `invsqrt` circuit v1 and its generator, the circuit
  builder, and the fixes carried from #5's review (#7).
- 2026-11-23: the founder's decisions, what others share, the daily
  watch and its first digest (#6).
- 2026-11-23: the public `invsqrt` circuit taken apart, and the tools
  `vqcc/` (#5).
- 2026-11-23: the parallel study (#4): notes on arXiv:2610.22367 as
  paper 6 in `docs/references/`.
- 2026-11-23: the founder's decisions (#3): CC0 and Apache 2.0, settings,
  the first commit; the public best verified under two salts, in the
  ledger.
- 2026-11-23: the reading list (#2): notes on the six papers in
  `docs/references/`; the reference `invsqrt` cost in the ledger.
- 2026-11-23: the repository set up (#1): governance, the plan, the
  rules we keep, the ledger, the unit's design with its quantum form,
  the GF(2) delta rule and its tests.

