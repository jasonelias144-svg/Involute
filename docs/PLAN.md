# The plan for the competition, 2026-11-23 to 2027-01-20

Written by Claude (technical lead), 2026-11-23, day 1 of 59; updated the
same day for the founder's three days and their Kaggle go-ahead
(`STATUS.md`, "Decided"), and on 2026-11-24 for the roadmap below. Counting
2026-11-23 as day 1, the final submission deadline (2027-01-20) is day
59, and the entry and team-merger deadline (2027-01-13) is day 52.

## November 29 closeout decision

Jason chose to review the own-design rounds week by week, beginning December 6. The submission milestone has been met. Give priority to ideas we can implement and test, including Gemini’s proposals, while they continue to teach us something or improve a circuit. Close when the work is done or the useful ideas are exhausted. Both final entries will come from that track. January 1 is the target for the wider project website. The dated roadmap below preserves the original plan. Current assignments, receipts and the conditions for ending the competition work are in the [closeout](paper/competition-closeout.md#handoff).

## What we aim at

The founder: "Every prize is possible but not likely. That is the point."

And on 2026-11-24: "our goal is not to win, but to learn, to improve, to
adapt to a challenge. Learning is winning, in a real sense", and "We
have nothing to lose, but time, and if we are learning, the time is not
lost, it is most valuable."

"The public best" is the best public notebook's score (33.17 on
2026-11-23; 33.10 two days earlier). The right-hand column is **our
estimate on day 1**; the bar will rise as other teams improve.

| Outcome | What it takes (day-1 estimate) |
|---|---|
| Bronze medal (top 10% of about 3,600 teams) | The public best, with circuits that pass under many salts |
| Silver (top 5%) or gold (about the top 17) | Beating the public best on at least one task |
| A single-task prize ($10,000 each) | The best result on one task among the selected submissions |
| Places 1 to 6 ($5,000 to $50,000) | Beating all but at most five teams (first place: every team) |

Whatever the place, the write-up (decided by the founder, 2026-11-24:
"The milestone of 2027-01-01", below) tells what one person with a small
team of AIs and $150 a month (about $335 from 2026-11-25) did in 59 days,
with every number verified and every failure kept (`docs/LEDGER.md`).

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

## The roadmap from day 2: eight spirals

Written by Claude on 2026-11-24, day 2, at the founder's request: "a
comprehensive plan to approach the problems over time, spiraling back,
as we do". It follows the founder's decisions of the same day: two
tracks, and learning from public code rather than only using it
(`docs/RULES.md`, "Two tracks"). The day-1 phases are replaced. Their
first goal, a working entry of our own, was met on day 1; the decision
points stay. It is an honest effort, open to pivots, and each pivot is
written down here with its reason.

### Where we stand on day 2

| Task | The frontier (the public best, measured) | Portfolio track | Our own track |
|---|---|---|---|
| `invsqrt` | 60,955: 37 qubits, 34.07× | 72,440: 43 qubits, 28.67× | 351,532: 115 qubits, 5.91× (v1.1) |
| `dqi` | 3.050 × 10¹¹: 900 qubits, about 80.1× | 3.368 × 10¹¹: 890 qubits, 72.55× | 3.454 × 10¹²: 1,829 qubits, 7.08× (A1.1) |
| `dfthcsos` | 2.525 × 10⁸: 7-bit words, 405 qubits, 13.29× | 2.950 × 10⁸: 8-bit words, 427 qubits, 11.38× | the competition's sample, 1× |
| Score | 33.10 (the board's best public notebook: 33.17) | 28.70796 | 3.47068 |

The ratios are to the reference circuits, from `docs/LEDGER.md`. The
score is the cube root of the product of the three ratios, so the
weakest task gains the most.

### The loop every spiral runs

Most spirals are about a week (spiral 7 is twelve days). Each visits all three tasks on both tracks,
in five steps (the founder named the OODA loop; the fifth step is the
look back):

1. **Observe**, on its first day: the board, new versions of public
   notebooks and datasets, forum threads (read only), the hosts'
   answers (topic 761020 above all), and our ledger.
2. **Orient:** bring the table above, the notes in `docs/analysis/` and
   the closed routes in the ledger up to date.
3. **Decide:** for each task, one step of learning and one of building,
   written into `STATUS.md`, "Now".
4. **Act:** build; predict with our own model before measuring, and
   commit the prediction first; pass the gate; submit when a track
   improves (at most five a day). The evidence goes into `evidence/`.
   Each stage's reading and assignment are in `docs/course/`.
5. **Look back**, on its last day: what we learned and what it changes,
   as a dated entry in `docs/analysis/spirals.md`. The next spiral's
   steps follow from it.

Every day: the daily watch (`docs/watch/`), and at least one verified
result or one recorded failure.

### Pacing

The founder (2026-11-24): "We need not be limited by calendar days."
Spirals and their stages are units of work, not of time. Their dates
are a plan, kept so that we can see whether we are ahead or behind:

- when a stage's goals are met, the next stage starts at once, the same
  day if there is time;
- a stage that needs more time than its date gets it; the later dates
  move, and `STATUS.md` says so;
- what does not move: the competition's deadlines (2027-01-13 and
  2027-01-20), the weekly renewal of Kaggle's GPU quota, the two
  reviews (2026-12-06 and 2026-12-22), which look at the calendar on
  purpose, to ask whether the pace is right, and the milestone of
  2027-01-01 below.

### The milestone of 2027-01-01

The founder, 2026-11-24: our best results "targeted for Jan 1, one week
before the application deadline. That way we can provide a paper on
this competition as well." The date is an intermediate goal, with a
demonstration output to mark the stage; it is not the end. In the
founder's words: "If we are making progress and still improving
designs, of course we will continue to work until the competition
deadline. ... We will have almost three full weeks in that final
sprint."

- **The main attack aims its best results at 2027-01-01** (spirals 5
  and 6 below).
- **The demonstration output is a write-up,** drafted from 12-22, for
  a funding application due 2027-01-07. Its shape is the technical
  lead's proposal, which the founder agreed to ("Agreed, record it and
  check the rules"): the method (predictions committed first, claims
  checked, failures kept, independent review), with this competition as
  its case study and results as of 01-01. Its material is already in
  `evidence/` and `docs/paper/QUESTIONS.md`.
- **The final sprint, 01-02 to 01-20,** continues the work for as long
  as designs keep improving (spirals 7 and 8 below).
- **Before 2027-01-20 the full write-up stays inside the team.** What
  goes with the application leaves out our circuits' designs (the
  technical lead's proposal, under the rules as read in `docs/RULES.md`,
  "Publication and write-ups"; one risk there is the founder's to
  weigh). After 01-20 the write-up is updated with the final results and
  may be published.

### The spirals

**Spiral 1, days 2 to 8 (2026-11-24 to 11-30): understand the frontier.**
- Learn, `dqi`: the portfolio's decoder taken apart, in
  `docs/analysis/dqi-portfolio-decoder.md`: its register map over time,
  how it keeps the decoder's state inside the 840 syndrome qubits, and
  the cost of each round.
- Learn, `dfthcsos`: the public chain of tables. Derive the λ_eff floor
  (46.786, a figure in the public portfolio's chemistry notes, read as
  text) and check it ourselves; why (8, 143, 44); and
  how the public best passes with 7-bit words when, by the portfolio
  team's own measurements, plain 7-bit tables fail.
- Learn, `invsqrt`: Gemini's Theorem 19 checked by an exhaustive model.
- Build, our own track: `dfthcsos` fit 3 at (8, 143, 44) on Kaggle's GPU,
  from the competition's data only.
- Build, portfolio track: Theorem 19 in the generator, if it holds.
- Done when: three notes, each with its predictions beside the
  measurements; fit 3's error before rounding; Theorem 19's verdict.

**Spiral 2, days 9 to 14 (12-01 to 12-06): our own versions.**
- Own `dfthcsos`: fit 3 rounded with our encoder and our one-body
  optimizer, our own loaders, the gate, a submission. If it fails: the
  reason, and fit 4.
- Own `dqi`: a written design for decoding inside the syndrome
  registers, from spiral 1's note, each gadget priced; the first gadgets
  built and checked.
- Own `invsqrt`: v2 (estimated at 260,000 to 290,000), or a new design
  learned from the 43-qubit generator, whichever the note favours.
- Learn, `invsqrt`: the portfolio's 43-qubit generator, in
  `docs/analysis/invsqrt-portfolio-generator.md`.
- **Day 14 review (12-06)**, as below.
- Done when: our own `dfthcsos` passes. Estimate: about 7 times the
  reference with our plain loaders at 8-bit words (the portfolio's 11.38
  scaled by 8.05 against 13.3, what our loaders reach against compiled
  ones at 7 bits, `docs/analysis/dfthcsos-starter-kit.md`), which would
  put our own track near 6.6.

**Spiral 3, days 15 to 22 (12-07 to 12-14): close the gaps.**
- Learn: what separates the portfolio from the frontier on each task
  (37 against 43 qubits; 7-bit chemistry on 405 qubits; 316,000 against
  357,000 Toffolis in `dqi`), one note each.
- Build, our own track: the `dqi` decoder inside the syndrome registers,
  built and gated.
- Build, portfolio track: the first of those differences that we
  understand and can build within the rules.
- Done when: our own `dqi` decodes in place. Estimate: about 30 times
  the reference for a first version with A1.1's Toffolis on 900 qubits
  (`docs/analysis/dqi-scope.md`), which, with `dfthcsos` at about 7,
  would put our own track near 11.

**Spiral 4, days 23 to 30 (12-15 to 12-22): first attempts beyond the frontier.**
- On the task the day-14 review chose: new algorithms rather than
  polish.
- On the other two: a second pass of spirals 1 to 3, with what has been
  learned since.
- **Day 30 review (12-22)**, as below. The write-up starts the same day
  ("The milestone of 2027-01-01", above).

**Spirals 5 and 6, days 31 to 40 (12-23 to 2027-01-01): the main attack.**
- The chosen task: the attack itself, its best results aimed at
  2027-01-01 ("The milestone of 2027-01-01", above).
- The other two: upkeep, and whatever new public work teaches us.
- Briefs for the holiday weeks go out early.
- Alongside: the write-up, drafted from 12-22 and finished on 01-01.

**Spiral 7, days 41 to 52 (01-02 to 01-13): the final sprint, first
part.**
- Improvement continues on every design that is still improving.
- 01-07: the funding application goes in (the founder's).
- Robustness: many salts (20 for `dqi`, where a rare failure costs R).
- The documentation the rules ask of a winner (`docs/RULES.md`)
  drafted, and the NOTICE question settled (`STATUS.md`, "Open
  questions").
- Day 52 (01-13) is the entry and merger deadline, the founder's to
  decide on.

**Spiral 8, days 53 to 59 (01-14 to 01-20): the final sprint, second
part, and the finish.**
- Improvement continues until day 55 (01-16): no new design starts
  after it, only fixes.
- The final candidates gated again under many salts. The founder
  chooses the two final submissions by day 58 (01-19), leaving a day in
  hand; only a track the hosts' rules allow goes in.
- The write-up, drafted by 2027-01-01, updated with the final results:
  what we learned, every number verified, every failure kept. It and
  the repository may be published after 2027-01-20.
- The unit's quantum form, built from the library the competition
  produces (`unit/DESIGN.md`, "The quantum form"), checked and priced in
  Toffolis × qubits by 2027-01-20. Its pieces are gathered in every
  spiral as the circuits are built.

**Decision points: day 14 (2026-12-06) and day 30 (2026-12-22).** At
each, an honest review: keep course, change task, or propose to the
founder that we join a stronger team before the merger deadline
(2027-01-13). A merger changes who works on the project, so it is the
founder's decision; and until a merger is complete, no code may be
shared with another team (rules C5(d) and C6(a)).

### From mathematics to engineering (2026-11-25)

The founder: "I also favor a pivot to engineering now, keeping our
mathematical work in the background" (`STATUS.md`, "Decided"). The rule,
taken from ChatGPT's answer (packet 050's last turn) and Claude's to the
same question:

- **Now:** engineering is the main work, about 80% of effort; mathematics
  keeps about 20%, for questions with a direct route back to a circuit.
- **2026-11-27:** open-ended mathematical exploration ends. A line still
  without a constructive route is recorded and parked, unless the
  engineering work needs its answer. The lines open today close sooner
  when their landmark comes: the F4 search for μ₄(6) ≤ 13 when its runs
  are in, Gemini's answer to brief -14 when it is checked, and the Ψ
  search of packet 050 after one run of our own walk.
- **A line moves to engineering at once** when it can say: what it
  replaces (operation, insertion point, inputs, outputs, restoration);
  how it is built; why it might help, with preparation, cleanup and
  workspace priced; and which experiment decides it.
- **A line stops** at the first of: a proved obstruction covers it; its
  complete cost loses with no mechanism to close the gap; the next attempt
  would repeat an earlier search without new structure; its best case
  falls below about 0.1% of the score. A search that finds nothing is
  recorded with its coverage, not as impossibility.
- **2026-12-01, the first engineering checkpoint:** one reproducible
  retained entry; one proposed change taken through a complete cost
  comparison and its correctness checks; a decision to integrate, revise
  or stop it; and the time that first cycle took.
- **What a change is worth.** The score is the geometric mean of three
  ratios, so a 10% cut in one task's cost raises the score by about 3.6%.
  `dqi`'s cost goes as Q² × T: one peak qubit fewer (of 890) is worth
  about 0.22% of the task, 0.075% of the score; 210 Toffolis fewer (of
  about 357,000), 0.059% and 0.020%.
- **Where engineering goes first:** which newer public works ship
  generator code under an open licence (the portfolio track's rule); the
  `dfthcsos` loaders (703 Toffolis a loader in our generic compile against
  268.5); robustness under many salts; `dqi`'s peak width and its
  converter (31% of the decoder).

### What counts as progress

- **Learning:** a note for each public piece we run, with our
  predictions beside the measurements (qubits exact, Toffolis within 2%,
  errors within 1 mHa). A wrong prediction is recorded too; it shows
  what we had not understood.
- **Our own track:** its score after each spiral. The figures above are
  estimates and are labelled so.
- **The portfolio track:** only gains we understand.

### Collaborators

In each spiral, one brief per collaborator, each a narrow piece for our
own track with an exact checker (`docs/briefs/`). The founder relays
them, and every claim is checked before it counts. A starting split, to
be changed by results: ChatGPT on the `dqi` decoder inside the syndrome
registers (their work since packet 034), Gemini on `invsqrt` (Theorems
11 to 19 of their record, kept outside the repository; the ledger lists
Theorem 19), DeepSeek on `dfthcsos` numerics (fitting and rounding).

### Limits

- Kaggle's GPU: 30 hours a week (108,000 seconds), renewed weekly,
  around the start of Saturday UTC by our reading; unused hours do not
  carry over. On 2026-11-25 Kaggle showed 22 h 58 min left (the
  founder's screenshot), so 7 h 02 min used, which matches our own
  25,312 seconds of 2026-11-24. The founder, 2026-11-25: "we should
  maximize every resource provided to us, which means finding ways to
  use the available GPU time before it resets." This week's budget, in
  GPU hours:
  - the Qwen2.5-Coder probe, speed and skill by model size: about 1;
  - `dfthcsos` fit 3a, started now rather than after the renewal: 5 to 6;
  - a search with Qwen2.5-Coder on the `dqi` pair query, every candidate
    verified: about 10. Dropped on 2026-11-25 after the probe: no model
    size found even Karatsuba (`docs/LEDGER.md`). These hours go to the
    `dfthcsos` fits that follow 3a, and to any Kaggle runs the
    `docs/contexts/` questions need;
  - a reserve for reruns, or for whichever of these is paying: about 5.
- Kaggle's AI quota: $10 a day and $100 a month, for Kaggle's Community
  Benchmarks. Not used: the founder decided on 2026-11-25 that the only
  model in our loops is Qwen2.5-Coder, the one the competition provides
  (`STATUS.md`, "Decided").
- Five submissions a day.
- The founder's time, for relays and decisions; every question goes
  with a recommendation.
- This session's memory does not last; `STATUS.md` carries the state
  from one session to the next.

### Risks, and how we would turn

- **The portfolio may be ruled ineligible.** Our own track is the
  hedge. If topic 761020 is still unanswered at the day-14 review, a
  question to the hosts goes to the founder (a forum post needs their
  agreement).
- **Rare failures under the hidden salts** (`dqi`'s R): the many-salt
  runs in spiral 7.
- **A large public release:** the Observe step meets it every spiral;
  we learn from it, under the same rules.
- **A breakthrough on one task:** the next spiral goes to it.
- **A collaborator's claim we cannot check:** it stays in the ledger,
  marked "Reported", and nothing is built on it.

## How circuits are checked

On Kaggle's machines, where the verifiers and `kickmix` are meant to run.
This session's safety check refused to run the competition's compiled
library here, and to build it from Qualtran's public source (2026-11-23);
a faster local loop would need the founder to allow it. Scoring a full
submission takes about 45 minutes; single tasks with fewer shots, minutes.

## The team

- **The founder:** decisions, the relay to the other AIs, people (team
  invitations and mergers), and the choice of the two final submissions.
- **Technical lead (Claude):** building, checking, integration, the plan, the records, and
  the project's Kaggle account: notebooks, datasets and submissions,
  under the founder's standing go-ahead of 2026-11-23 and the gate in
  `docs/RULES.md` ("Our submissions").
- **Codex** contributes research, experiments and reviews of work they did not author.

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
