# Questions a write-up might answer

The founder (2026-11-24): this competition may be written up later, for
scientific reasons. Nothing here is a paper. It names the questions we
might answer and the data each needs, so that the data is collected
while it can be, rather than reconstructed afterwards. The work is not
steered by it.

| # | Question | Data we keep for it | Where |
|---|---|---|---|
| 1 | How far can one person with general-purpose AI assistants get on verified circuit compilation, at about $150 a month? | Every submission and verified result; resources and effort by week | `docs/LEDGER.md` |
| 2 | How reliable are the AI collaborators' technical claims? | Every claim checked: its source, how it was checked, and whether it held, failed or could not be checked | the claims log below |
| 3 | Does understanding first work? | Every prediction, written down and committed before its measurement, with the measurement and the gap | the prediction log below |
| 4 | What did each task teach that carried over to the others? | The course's day notes and the spirals' look-backs | `docs/course/`, `docs/analysis/spirals.md` |
| 5 | How does the public frontier move, and what moves it? | A dated snapshot each spiral: the board, the public best per task, both our tracks | the Observe step, `docs/watch/` |

## How the data is kept

- **Evidence** behind the ledger's numbers (gate reports, run records,
  fit summaries, audits) lives in `evidence/`, not in a session's
  scratch space, which a cloud machine deletes when it is reclaimed.
  Large outputs stay on Kaggle; the ledger names the notebook version.
- **Predictions** are committed before the measurement they predict, so
  that the commit's time shows the order.
- **Claims** from collaborators are logged as they are checked, failures
  included. A claim that cannot be checked is logged as such.
- **Effort:** the founder's hours, roughly, each week; compute hours
  from Kaggle's records.
- **Conversations:** claude.ai keeps this project's sessions, and each
  commit links to its session; the founder keeps the records of
  ChatGPT, Gemini and DeepSeek. What may be published is decided at the
  end. Some venues (aiXiv, for one) ask for whole agent sessions, so
  competition work goes to sessions that hold nothing else where we can
  manage it.

## Before anything is written

- The competition's rules on publication are checked in full.
- The repository stays private until 2027-01-20 (the founder).
- References cite their authors, as academic practice requires (the
  founder: "no names, unless necessary").

## The claims log

| Date | Claim (source) | How checked | Outcome |
|---|---|---|---|
| 2026-11-23 | Gemini's `invsqrt` theorems: 11 items (Gemini's record) | Lean, exhaustive runs, reading (`evidence/audits/`) | 5 proved, 1 holds on every input, 1 not proved, 1 conditional, 3 open or not checked |
| 2026-11-24 | ChatGPT's packet 039: the residual-quotient identities of a forward `dqi` decoder (ChatGPT) | Our own check, 350,000 rounds (`docs/LEDGER.md`) | Held; the route costs too much, closed |
| 2026-11-24 | Gemini's Theorem 19: 44 qubits × 1,499 = 65,956 for `invsqrt` (Gemini's record) | Not yet | Open: spiral 1 |

## The prediction log

| Date committed | What is predicted | Prediction | Measured | Gap |
|---|---|---|---|---|
| 2026-11-24 (not committed; said in conversation before the score came) | The portfolio's public score, from the gate's figures | "about 28.7", a little lower if a `dqi` shot failed in the hidden evaluation (worked out exactly afterwards: 28.708, or 28.664 with one failure) | 28.70796 | within the stated rounding |

The log starts properly from spiral 1: from then on, a prediction is
committed before its measurement.
