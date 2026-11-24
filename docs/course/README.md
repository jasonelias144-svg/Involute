# The course

The founder's idea (2026-11-24): run the 59 days as a course. Each stage
has a topic and reading known in advance, so that everyone on the team
starts the stage from the same sources before building; the knowledge
is written down as we go; there are assignments and a final. Over two
months it should add up to a crash course in the subjects the
competition draws on.

**Stages, not days** (the founder, the same day: "We need not be limited
by calendar days"). Each stage is planned for a date, and the dates line
up with the roadmap, but a stage takes as long as its work does. When a
stage's goals are met, the next stage starts at once; a stage that needs
longer than its date gets it, and the later dates move. `SYLLABUS.md`
shows each stage's planned date and, once it is done, its actual dates.

The course follows the roadmap (`docs/PLAN.md`, "The roadmap from day
2"): each spiral is about a week of stages (spiral 7, twelve days), and each stage's reading is
chosen for that stage's work, so it is used at once.

## How a stage runs

1. **Read.** One or two core sources, linked in `SYLLABUS.md`, and our
   own earlier notes where they bear. ChatGPT and Gemini get the links.
   DeepSeek, who cannot follow links reliably, gets the stage's handout
   as text: our own summary and short quotations, never whole papers.
   A handout that goes to ChatGPT, Gemini or DeepSeek is a brief, under
   the rules for briefs (`docs/RULES.md`, "Ours stays private"): it
   marks whatever of ours is in it as ours and private, and it is kept
   in `docs/briefs/`.
2. **Assignment.** The stage's step from the roadmap, put so that it has
   a checkable answer: most often a prediction from our own model,
   written down before the measurement.
3. **Note.** When the stage ends, `stages/stage-NN.md`: what was read and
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

One stage in each spiral may go to a wider subject that the work
touches but does not need that week: error correction and the surface
code, quantum hardware, information theory, how AI search for
algorithms works. That stage still has a reading, an assignment and a
note.

## The final

For each circuit in the final submissions (up to six: two submissions of
three tasks each), a written account of how it works and why, with our
own model's prediction of its qubits, Toffolis (or T count) and error,
set down before that circuit is first verified, and the measured figures
beside it. A write-up of the whole course and competition, decided by
the founder on 2026-11-24, is drafted for the milestone of 2027-01-01
(`docs/PLAN.md`).
