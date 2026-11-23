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
- Last check: 2026-11-23, the 8 tests pass (`python -m pytest -q`)

## Now

- Claude: the reading list, notes on all six papers (this pull request,
  `docs/references/`)
- Claude: the public best `invsqrt` circuit under two salts, on Kaggle's
  machines (running); then taking it apart. The verifier itself is shown
  to work: the reference `invsqrt` circuit passes under two salts at the
  official shot count, with the companion paper's exact numbers
  (`docs/LEDGER.md`).

## Next

1. **Days 1 to 4: set up.** The official verifiers running on Kaggle's
   machines; the public best (33.10 on 2026-11-23) reproduced and checked
   under several salts; one test submission, with the founder's go-ahead,
   to prove the pipeline.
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

Decision points on day 14 and day 30 (`docs/PLAN.md`). Also: list Involute
in the handbook's registry (P9), naming it private.

## Open questions

- For the founder: a standing go-ahead for verified submissions that the
  technical lead reports, or a go-ahead for each one (asked 2026-11-23).
- For the founder: the rules may already license every submission's code
  under Apache 2.0, not only a winner's (`docs/RULES.md`, "If we win
  anything"). CC0 when public is compatible either way. Recommendation:
  keep CC0 for the repository, and accept Apache 2.0 for submitted code
  as the rules ask.
- For the founder: the repository's settings. The handbook (P9) asks for
  squash merges only and branches deleted after merging; now all three
  merge methods are allowed and branches are kept. Recommendation: set
  them as P9 asks (Settings, General: allow squash merging only; turn on
  "Automatically delete head branches").
- For the founder: the repository's first commit carries an email
  address; before the repository becomes public, decide whether that
  matters. Recommendation: leave it, as in the founder's other public
  repositories, unless the founder wants it gone; removing it means
  rewriting the history of `main`.

## Decided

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

- Nothing yet.

## Log

<!-- Newest first. One line per merged change. -->

- 2026-11-23: the reading list (#2): notes on the six papers in
  `docs/references/`; the reference `invsqrt` cost in the ledger.
- 2026-11-23: the repository set up (#1): governance, the plan, the
  rules we keep, the ledger, the unit's design with its quantum form,
  the GF(2) delta rule and its tests.
