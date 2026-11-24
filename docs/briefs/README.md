# Briefs for ChatGPT, DeepSeek and Gemini

Each brief is written by the technical lead and given to a collaborator by
the founder. A brief:

- **Stands alone.** No earlier conversation record is needed. DeepSeek's
  file limit and their limited reading of long records make this a
  necessity for them, and it is the better practice for all three.
- **Asks precise questions with checkable answers,** and asks for
  specifications rather than cost totals. We price designs ourselves,
  with exact models.
- **Asks for a status label on every claim:** proved, checked
  exhaustively, checked on samples, or conjecture.
- **Marks what is ours and private** (`docs/RULES.md`, "Ours stays
  private").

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
