# The course

The founder's idea (2026-11-24): run the 59 days as a course. Each day
has a topic and reading known in advance, so that everyone on the team
starts the day from the same sources before building; the knowledge is
written down as we go; there are assignments and a final. Over two
months it should add up to a crash course in the subjects the
competition draws on.

The course follows the roadmap (`docs/PLAN.md`, "The roadmap from day
2"): each week is one spiral, and each day's reading is chosen for that
day's work, so it is used the same day.

## How a day runs

1. **Read.** One or two core sources, linked in `SYLLABUS.md`, and our
   own earlier notes where they bear. ChatGPT and Gemini get the links.
   DeepSeek, who cannot follow links reliably, gets the day's handout
   as text: our own summary and short quotations, never whole papers.
   A handout that goes to ChatGPT, Gemini or DeepSeek is a brief, under
   the rules for briefs (`docs/RULES.md`, "Ours stays private"): it
   marks whatever of ours is in it as ours and private, and it is kept
   in `docs/briefs/`.
2. **Assignment.** The day's step from the roadmap, put so that it has
   a checkable answer: most often a prediction from our own model,
   written down before the measurement.
3. **Note.** At the end of the day, `days/day-NN.md`: what was read and
   which parts, the key ideas in our own words, the assignment's answer
   (predicted, measured, and the gap), what it changes in our work, and
   the questions left open.

A wrong prediction is a result too: it shows what we had not
understood, and the note says so.

## Rules for the reading

- Every link is checked before it goes out (the arXiv page's title
  against the citation), so that nobody reads a reference that does not
  exist.
- We link to papers; we do not keep other people's PDFs in this
  repository (as for `docs/references/`).
- Each note says which parts of a source were read. A paper skimmed is
  not reported as read.
- Claims are the authors'; our readings are labelled as ours.

## Breadth

One day a week may go to a wider subject that the work touches but does
not need that week: error correction and the surface code, quantum
hardware, information theory, how AI search for algorithms works. The
day still has a reading, an assignment and a note.

## The final

For each circuit in the final submissions (up to six: two submissions of
three tasks each), a written account of how it works and why, with our
own model's prediction of its qubits, Toffolis (or T count) and error,
set down before that circuit is first verified, and the measured figures
beside it. A write-up of the whole course and competition follows only
if the founder decides on one (`STATUS.md`, "Decided").
