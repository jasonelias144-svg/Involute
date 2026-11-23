# Status: Involute

<!-- The working memory of this repository (handbook P1). Read it at the
start of every session; update it on your branch at the end. Keep it short
and true. -->

**What this is:** a neural unit with two back ends, and its first proving
ground, the Verifiable Quantum Circuit Compilation competition; details in
README.md **State:** active since 2026-11-23; private until 2027-01-20
**Updated:** 2026-11-23 by Claude

## Live

- Where: nothing live. Nothing has been submitted to the competition yet.
- Version: none
- Last check: 2026-11-23, the 29 tests pass (`python -m pytest -q`)

## Now

- Claude: the public best `invsqrt` circuit taken apart
  (`docs/analysis/invsqrt-public-best.md`), and our first tools, which
  check an `invsqrt` circuit on every input in seconds (`vqcc/`; this
  pull request)
- Claude: a three-day sprint, 2026-11-23 to 2026-11-25, if the founder
  confirms (open question below); next, designing our own `invsqrt`
  circuit with these tools

## Next

1. **Days 1 to 4: set up.** Done: the official verifiers run on Kaggle's
   machines, and the public best (33.10) passes under two salts
   (`docs/LEDGER.md`). Left: one test submission, with the founder's
   go-ahead, to prove the pipeline.
2. **Days 5 to 14: `invsqrt` (phasing by 1/√x),** the smallest and
   fastest to check. Target: the public best on it beaten. Then the
   first briefs for ChatGPT, DeepSeek and Gemini.
3. **Days 15 to 40: the main attack,** on the task with the most room by
   day 14, with new algorithms rather than gate-level polish.
4. **Days 41 to 59: robustness and finish:** every circuit passing the
   verifier, with no rejections, under many salts; the final two
   submissions chosen; the documentation winners must give written.
5. **The unit's quantum form,** built from the library the competition
   produces (`unit/DESIGN.md`, "The quantum form"), checked and priced in
   Toffolis × qubits by 2027-01-20.

Decision points on day 14 and day 30 (`docs/PLAN.md`).

## Open questions

- For the founder: "Yes, let's start with a three-day competition
  attempt" (2026-11-23), after "A three-day attempt seems unnecessarily
  short" earlier the same day. Asked which is meant: three days to start,
  with a checkpoint on 2026-11-25 and the founder's decision whether to go
  on, or three days in all. Recommendation: the first, which keeps the
  59-day plan.
- For the founder: a standing go-ahead for verified submissions that the
  technical lead reports, or a go-ahead for each one (asked 2026-11-23).
  Recommendation: a standing go-ahead for any submission that passes all
  three official verifiers under at least two salts and beats our own
  previous best, each reported to the founder the same day; the first,
  a test, to be the competition's own sample submission (the reference
  circuits), so that no one else's work goes in under our name. Choosing
  the final two submissions stays the founder's.

## Decided

- 2026-11-23, founder, on the technical lead's recommendations: "Yeah, go
  ahead with your suggestions." Hence:
  - **Licence:** the repository stays CC0 1.0 when it becomes public, and
    submitted code is licensed under Apache 2.0 as the rules ask
    (`docs/RULES.md`).
  - **Settings:** squash merges only and head branches deleted after
    merging, as P9 asks. The founder sets these: Claude has no access to
    the repository's settings, and their attempts to delete merged
    branches were refused (HTTP 403).
  - **The first commit's email address** stays as it is.
  - Also: the parallel study read next, and the public best `invsqrt`
    circuit taken apart. The question of a standing go-ahead for
    submissions had no recommendation when this was said, so it stays
    open, now with one.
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
  from the entry's `submission.npz`, the rest from the verifier's output;
  the gap is 1.2 × 10⁻⁹ Ha above the floor of 3.914898). What is left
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

<!-- Newest first. One line per merged change. -->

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
