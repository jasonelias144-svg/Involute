# The plan for the competition, 2026-11-23 to 2027-01-20

Written by Claude (technical lead), 2026-11-23, day 1 of 59; updated the
same day for the founder's three days and their Kaggle go-ahead
(`STATUS.md`, "Decided"). Counting
2026-11-23 as day 1, the final submission deadline (2027-01-20) is day
59, and the entry and team-merger deadline (2027-01-13) is day 52.

## What we aim at

The founder: "Every prize is possible but not likely. That is the point."

"The public best" is the best public notebook's score (33.17 on
2026-11-23; 33.10 two days earlier). The right-hand column is **our
estimate on day 1**; the bar will rise as other teams improve.

| Outcome | What it takes (day-1 estimate) |
|---|---|
| Bronze medal (top 10% of about 3,600 teams) | The public best, with circuits that pass under many salts |
| Silver (top 5%) or gold (about the top 17) | Beating the public best on at least one task |
| A single-task prize ($10,000 each) | The best result on one task among the selected submissions |
| Places 1 to 6 ($5,000 to $50,000) | Beating all but at most five teams (first place: every team) |

Whatever the place, the work is written up at the end: what one person
with a small team of AIs and $150 a month did in 59 days, with every
number verified and every failure kept (`docs/LEDGER.md`).

## Where things stood on day 1

- 3,597 teams; the leader 33.90, and 175 of the top 200 between 33.17 and
  33.18 (2026-11-23, 04:49 UTC). The public best was 33.17, a notebook
  that ran at 01:52 UTC; we first wrote 33.10, its value two days
  earlier.
- The best public circuits, per task, as ratios to the reference: about
  34× on `invsqrt` (37 qubits), about 80× on `dqi` (900 qubits), and about
  13× on `dfthcsos` (derived from the geometric mean).
- Google committed to its own best circuits by hash and says all three
  tasks can be improved further.

## Phases

| Days | Phase | Goal |
|---|---|---|
| 1–3 | A working entry of our own | The official verifiers running; the public best reproduced and checked under several salts; a test submission; our own `invsqrt` circuit and `dfthcsos` loaders from our own generator code (`dqi` stays the reference for now) |
| 4–14 | Improve, starting with `invsqrt` | The public best on it beaten |
| 15–40 | Main attack | The task with the most room by day 14, with new algorithms rather than gate-level polish |
| 41–59 | Robustness and finish | Every circuit passing the verifier, with no rejections, under many salts; final two submissions; documentation. Day 52 (2027-01-13) is the entry and merger deadline |

**Decision points:** day 14 (2026-12-06) and day 30 (2026-12-22). At each,
an honest review: keep course, change task, or propose to the founder
that we join a stronger team before the merger deadline (2027-01-13). A
merger changes who works on the project, so it is the founder's
decision; and until a merger is complete, no code may be shared with
another team (rules C5(d) and C6(a)).

## How circuits are checked

On Kaggle's machines, where the verifiers and `kickmix` are meant to run.
This session's safety check refused to run the competition's compiled
library here, and to build it from Qualtran's public source (2026-11-23);
a faster local loop would need the founder to allow it. Scoring a full
submission takes about 45 minutes; single tasks with fewer shots, minutes.

## The team

- **The founder:** decisions, the relay to the other AIs, people (team
  invitations and mergers), and the choice of the two final submissions.
- **Claude:** building, checking, integration, the plan, the records, and
  the project's Kaggle account: notebooks, datasets and submissions,
  under the founder's standing go-ahead of 2026-11-23 and the gate in
  `docs/RULES.md` ("Our submissions").
- **ChatGPT, DeepSeek, Gemini:** independent attempts on self-contained
  briefs, then cross-review of our best circuits before they are
  submitted. A starting split, to be changed by results: Gemini on
  `dfthcsos` (long context, numerics), DeepSeek on `dqi` (coding theory,
  finite fields), ChatGPT on `invsqrt` arithmetic and on review.

The briefs come after the public best has been reproduced and taken apart,
so that nobody works on a problem already solved.

## Rules of work

- Nothing counts until it passes the official verifier, under more than
  one salt. (`dqi` allows a decoder that sometimes fails, priced by
  R(ε); "passes" means the verifier accepts it.)
- A verified small gain every day, rather than an untested big rewrite.
- Every attempt is kept, failures included. Who wrote each part is said,
  and the published work we learn from is cited by title (the handbook's
  decision 0008).
- Every submission passes our gate first and is reported to the founder
  the same day (`docs/RULES.md`, "Our submissions").
