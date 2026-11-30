# Briefs for ChatGPT, DeepSeek and Gemini

Each brief is written by the technical lead and given to a collaborator by
the founder. A brief:

- **Fits its reader.** Each collaborator gets a file shaped to what they
  can take in (the table below). A small file that stands alone is the
  form every collaborator can read, and it stays the form for Gemini and
  DeepSeek. ChatGPT opens links and has no input limit we know of, so
  their briefs are longer: background, links to the sources, and room to
  choose. Each link comes with a line on what it holds, at a pinned
  version, so a dead link costs only that one source.
- **Leaves room to choose.** Besides its precise questions, a brief offers
  avenues: what each might pay, what it would take and what to read, with
  our recommendation marked as ours, and room for an avenue of the
  collaborator's own. The collaborator picks, says why, and says what they
  set aside. How results come back does not change (the labels below, the
  code they ran, Toffoli and qubit counts), so whatever route is taken, we
  can check it.
- **Asks precise questions with checkable answers,** and asks for
  specifications rather than cost totals. We price designs ourselves,
  with exact models.
- **Asks for a status label on every claim:** proved, checked
  exhaustively, checked on samples, or conjecture.
- **Marks what is ours and private** (`docs/RULES.md`, "Ours stays
  private").
- **Carries one reading** where the reader opens links (ChatGPT, from the
  brief after their packet 044): one paper matched to the brief's
  question, checked here before it is assigned (that it exists, who wrote
  it, that it is free to read), with the sections that matter. The answer
  starts with a short reading note: what applies, what does not, one idea
  to test, or a plain statement that they could not read it. The readings
  are logged in `docs/references/reading-log.md`.

## What each collaborator can take

| Collaborator | Links | Limits | Form of their brief |
|---|---|---|---|
| ChatGPT | Opens them (the founder, 2026-11-24) | No limit found; the widest view of the whole project and the competition (the founder, 2026-11-29) | The main line, one step at a time: longer files, linked sources, avenues to choose from, one reading; second opinions on the plan and on what the competition shows |
| Gemini | Has internet (the founder, 2026-11-29) | Files up to 300 KB; strongest at mathematics (the founder, 2026-11-29). Long or slow answers fail and must be started again | Small mathematical explorations: a choice of two or three bounded questions (a theorem and its proof), a fixed limit on the answer, the statement before the proof so that an answer cut short keeps it, in LaTeX |
| DeepSeek | None: no internet (the founder, 2026-11-29), so papers are summarised in the text | Files up to 150 KB (the founder, 2026-11-29); two or three turns a day | Closed problems that stand alone (a specification, our code it needs, synthetic data of the same shape), or once a day an audit of the day's work: every claim of the day in one line, the few that matter most with their evidence; DeepSeek chooses what to attack |

**Pace.** A ChatGPT round takes much longer than a Gemini one, so we plan
a few Gemini rounds for each ChatGPT round (the founder, 2026-11-25):
ChatGPT's briefs carry the larger questions, and Gemini's the small steps
that can be checked in between.

The code is written here (Claude). A collaborator's code is read and its
claims rebuilt with our own; it is not run as given. Proofs are checked by
reading, by exhaustive computation on small cases, and in Lean where that
is worth its cost.

## Answers, and the briefs so far

Answers are checked here before anything is built on them: proofs by
reading, and designs on every input (`invsqrt`) or on a small code case by
case and on the verifier's shots (`dqi`). The conversation records
themselves stay outside this repository.

| File | For | Questions |
|---|---|---|
| `2026-11-23-1-brief-for-ChatGPT.md` | ChatGPT | `dqi` in place (proofs, a solver, exhaustive checks); their `invsqrt` packets checked on every input, and tapered widths asked for |
| `2026-11-23-2-brief-for-Gemini.md` | Gemini | Specifications: the in-place `dqi` solver; an `invsqrt` design using phase additivity |
| `2026-11-23-3-brief-for-DeepSeek.md` | DeepSeek | Six claims to attack (5.7 KB, for their file limit) |
| `2026-11-24-1-brief-for-ChatGPT.md` | ChatGPT | After their packet 034: a round-by-round schedule for Berlekamp–Massey inside the syndrome registers, priced with our gadget costs; the scan on (σ, τ); one `invsqrt` construction priced |
| `2026-11-24-2-stage-03-handout.md` | all three | The course's stage 3 (`docs/course/`): the two `dqi` papers by link, a text summary for DeepSeek, three questions, and the stage's prediction |
| `2026-11-24-3-stage-04-handout.md` | all three | The course's stage 4: a reversible DQI circuit and the temporary logical-AND by link, a text summary for DeepSeek, four questions on undoing work, and the stage's prediction |
| `2026-11-24-4-brief-for-ChatGPT.md` | ChatGPT | After their packet 039 (checked; its route closed): the public `dqi` decoder's costs as measured in stage 4, marked ours; the GF(2¹²) product's lowest Toffoli count; undoing a synthesis-like step cheaply; how few products a key equation needs. Gemini's brief follows ChatGPT's answers (the founder, 2026-11-24) |
| `2026-11-24-5-brief-for-ChatGPT.md` | ChatGPT | After their packet 040 (checked here on every input: the 42-product table, its circuit, the 66-AND inverse; no saving on the product itself): Question 2, erasing work by measurement, applied to the product, the inverse and a synthesis-like step |
| `2026-11-24-6-brief-for-ChatGPT.md` | ChatGPT | After their packet 041 (Question 2(a): erasing work by measurement, proved; confirmed by our own statevector simulation): 2(b) derived and checked here, so skipped; 2(d), the in-place step, with our reading to prove or refute; then 2(c) |
| `2026-11-24-7-brief-for-ChatGPT.md` | ChatGPT | After their packet 042 (2(d) and 2(c): the step with a live quotient, the information a computed quotient carries, the inverse's schedules; all confirmed by our own checks): Question 3, a step that stores a degree-one quotient in place, with what we know of the public synthesis step |
| `2026-11-24-8-brief-for-ChatGPT.md` | ChatGPT | After their packet 043 (packed encodings of a degree-one step, confirmed by our own checks): the public synthesis step as read from its module, and Question 4, a packed chain to replace it, with the conversion at its end |
| `2026-11-25-1-brief-for-ChatGPT.md` | ChatGPT | After their packet 044 (the packed chain does not compose; confirmed by our own checks, with our count of how often it fails): the first brief in the longer form, with one reading (Ballet et al., arXiv:1906.07456) and four avenues to choose from: a GF(2¹²) product below 42 (our recommendation), a cheaper GF(2²⁴) division, a joint encoding, their own |
| `2026-11-25-2-brief-for-Gemini.md` | Gemini | The first bounded file (4 KB): one theorem of three, statement first, about two pages: a lower bound on μ₂(12) by codes (our recommendation, with one link and a quotation to test it), inversion through a tower of subfields, derivatives of the inverse's trace |
| `2026-11-25-3-brief-for-Gemini.md` | Gemini | After their answer to Question 1 (μ₂(12) ≥ 34 by codes; confirmed where finite by our own code): the check, the survey's statement they could not open (Corollary 4.3, quoted), and a choice of the next step: tower inversion, the inverse's trace derivatives, or a step toward their conjecture μ₂(12) ≥ 35 |
| `2026-11-25-4-brief-for-Gemini.md` | Gemini | After their theorem on the derivatives of Tr(βx⁻¹) (exceptions only at n = 2, 3, 4; confirmed against our computation made beforehand): the check, and a choice of the next step: tower inversion, a step toward μ₂(12) ≥ 35, or a bounded question of their own |
| `2026-11-25-5-brief-for-ChatGPT.md` | ChatGPT | After their packet 045 (the product's bounds 33/34 to 42, the interpolation obstruction, division schedules; no saving; confirmed by our own checks, with their correction of our wording accepted): from arithmetic to structure. Reading: the DQI circuits paper (Khattar et al., arXiv:2510.10967). Avenues: the converter, a second Euclid that might not be needed (our recommendation); the pair queries; another task; their own |
| `2026-11-25-6-brief-for-Gemini.md` | Gemini | After their tower theorem (with its step recipes, no norm-inversion chain beats 66; confirmed by our own checks, two corrections): a choice of the next step: one factor shared by two products, whether R(3, 2) is 11 or 12 (our recommendation); a step toward μ₂(12) ≥ 35; a question of their own |
| `2026-11-25-7-brief-for-Gemini.md` | Gemini | After their proof of R(3, 2) = 12 (confirmed by our exhaustive search) and 26 ≤ R(6, 2) ≤ 30: a choice of the next step: the next field, R(4, 2) ≥ 16 (our recommendation); a first step toward R(6, 2) ≥ 27; a step toward μ₂(12) ≥ 35; a question of their own |
| `2026-11-25-8-brief-for-Gemini.md` | Gemini | After their proof of 17 ≤ R(4, 2) ≤ 18 (confirmed by our exhaustive check of every shape of length 15 and 16): the GF(64) overlap table computed here, and a choice of the next step: R(6, 2) ≥ 27 (our recommendation); settle R(4, 2); their Lemma 1 for one product, toward μ₂(12) ≥ 35; a question of their own |
| `2026-11-25-9-brief-for-ChatGPT.md` | ChatGPT | **Not sent: replaced by -10 when packet 048 arrived.** After their packets 046 and 047 (the converter as an exact structured operator, the 64-against-12 degree separation, a 79-gate controlled quotient phase; no saving; confirmed by our own checks): our brief's totals corrected (359,597 in our entry's file, not the public best's 316,000); the modules and qubit allocation they asked for, as far as we have them. Reading: the competition paper (arXiv:2610.23832). Avenues: the converter closed or beaten; the pair queries (our recommendation); another task; their own |
| `2026-11-25-10-brief-for-ChatGPT.md` | ChatGPT | Replaces -9. After their packets 046 to 048 (no saving; confirmed by our own checks; 048 adds a 76-gate local phase, the converter's 17-word modular core and a global norm identity): our brief's totals corrected; the modules, qubit allocation and run-time masks as far as we know them. Reading: the competition paper (arXiv:2610.23832). Avenues: the converter or the global phase, priced first at h = Cω mod σ; the pair queries (our recommendation); another task; their own |
| `2026-11-25-11-brief-for-Gemini.md` | Gemini | After their proof of 27 ≤ R(6, 2) ≤ 30 (confirmed by our checks, among them 145 real [26, 6, ≥ 12] codes): our sampling of Lemma 1's condition at length 27 (at most 13 of 27 coordinates pass), and a choice of the next step: μ₂(12) ≥ 35 (our recommendation, the product the decoder uses most); R(6, 2) ≥ 28; settle R(4, 2); a question of their own |
| `2026-11-25-12-brief-for-ChatGPT.md` | ChatGPT | After their packet 049 (the pair queries from the public source: the same map, all tables verified, the recipe at its floor of 183, no 180-term variant; confirmed by our own checks, and our own Kaggle trace matches their tables term for term; they also caught our swapped D and Z): asks for a term list below 173 or 183 from outside the recipe, which we check on all 576 basis pairs (recommended), or the schedule across targets, another part of the decoder, or an avenue of their own |
| `2026-11-25-13-brief-for-Gemini.md` | Gemini | After their answer to -11 and its "Route 1" (the matrix lemma, coset caps R(3, 4) ≥ 22 and R(4, 3) ≥ 24, kernel packing; no doubly-even intersecting [34, 12, 12] code; the Delsarte LP cannot exclude the rest; confirmed by our own checks, μ₂(12) ≥ 35 still a conjecture): our integral-dual extension of their barrier, the survey's μ₂^sym(12) ≤ 42 (the decoder's length), and a choice: a length-41 algorithm or why a natural family stops at 42 (our recommendation); Route 2; m(12, 2) ≥ 35 by geometry; their own |
| `2026-11-25-14-brief-for-Gemini.md` | Gemini | After their answer to -13 (no length 41 or less in the subfield towers or among Chudnovsky-type algorithms with non-special divisors, over F₂ or through F₄; confirmed by our own checks, with both 42-term constructions built): the survey's μ₄^sym(6) ≤ 14, the open problem a 12 would answer, a code argument over F₃ and an automated lower-bound method; and a choice: μ₄(6) ≥ 13 or a reduction to a finite search (our recommendation); a length-13 F₄-algorithm; the binary side as before; their own |
| `2026-11-25-15-brief-for-ChatGPT.md` | ChatGPT | After packet 050 (the Ψ block in the 173-term query, local bounds, integral enumerators; confirmed by our own checks, no saving) and the founder's turn to engineering: the working rule and dates; what a change is worth (a `dqi` peak qubit about 800 Toffolis); what we know of the 50 work qubits; and a choice: peak width in `dqi` (our recommendation); the converter's core; shared preparation; their own engineering |
| `2026-11-30-1-brief-for-Gemini.md` | Gemini | Hybrid 2 (the Block-Schur decoder, 1,146 qubits by their table) toward a circuit: a DONE rule that survives Codex's weight-7 counterexample to Theorem 24's lookahead, then the whole B = 5 schedule; or the fused Chien–Forney kernel. Codex's counterexample and our BM code attached. Draft for Codex's read |
| `2026-11-30-2-brief-for-DeepSeek.md` | DeepSeek | Ten claims of 2026-11-29 and 30 to attack (the 42- and 15-AND products, the 3-AND GF(8) inverse, the 66-Toffoli inverse, the gauge and its best angle, the decoder's rare failure, and round 6's and 7's three decoder changes), with the code (about 110 KB). Draft for Codex's read |
| `2026-11-30-3-brief-for-ChatGPT.md` | ChatGPT | A second opinion before the review of 2026-12-06 (the idea list, a third week's lever, the competition now) and the chemistry gap (why our fits stall above 20 mHa). Draft for Codex's read |
