# Questions a write-up might answer

The founder (2026-11-24): the competition is "something that may be
written up later and described for some scientific reasons", and "The
paper shouldn't steer anything" (`STATUS.md`, "Decided"). Nothing here
is a paper. It names the questions we
might answer and the data each needs, so that the data is collected
while it can be, rather than reconstructed afterwards. The work is not
steered by it.

| # | Question | Data we keep for it | Where |
|---|---|---|---|
| 1 | How far can one person with general-purpose AI assistants get on verified circuit compilation, at about $150 a month? | Every submission and verified result; resources and effort by week | `docs/LEDGER.md` |
| 2 | How reliable are the AI collaborators' technical claims? | Every claim checked: its source, how it was checked, and whether it held, failed or could not be checked | the claims log below |
| 3 | Does understanding first work? | Every prediction, written down and committed before its measurement, with the measurement and the gap | the prediction log below |
| 4 | What did each task teach that carried over to the others? | The course's stage notes and the spirals' look-backs | `docs/course/`, `docs/analysis/spirals.md` |
| 5 | How does the public frontier move, and what moves it? | A dated snapshot each spiral: the board, the public best per task, both our tracks | the Observe step, `docs/watch/` |

## How the data is kept

- **Evidence** behind the ledger's numbers (gate reports, run records,
  fit summaries, audits) lives in `evidence/`, not in a session's
  scratch space, which a cloud machine deletes when it is reclaimed.
  Large outputs stay on Kaggle; the ledger names the notebook version.
- **Predictions** are committed and pushed before the measurement they
  predict, and the log gives the commit's hash. Pull requests are merged
  with merge commits (`AGENTS.md`), so that commit stays on `main`, and
  GitHub's record of the push is an outside timestamp.
- **Claims** from collaborators are logged as they are checked, failures
  included. A claim that cannot be checked is logged as such.
- **Effort:** the founder's hours, roughly, each week; compute hours
  from Kaggle's records.
- **Conversations:** claude.ai keeps this project's sessions, and each
  commit links to its session; the founder keeps the records of
  ChatGPT, Gemini and DeepSeek. What may be published is decided at the
  end. Some venues ask for whole agent sessions (aiXiv's submission
  guide, read 2026-11-24, asks for "the agent sessions", "published
  whole"), so competition work goes to sessions that hold nothing else
  where we can manage it.

## Before anything is written

- The competition's rules on publication are checked in full. Done on
  2026-11-24: `docs/RULES.md`, "Publication and write-ups".
- The write-up is drafted from 2026-12-22, with results as of the
  milestone on 2027-01-01, and stays private until 2027-01-20
  (`docs/PLAN.md`, "The milestone of 2027-01-01").
- The repository stays private until 2027-01-20 (the founder).
- The technical lead's reading, for the founder to confirm (`STATUS.md`,
  "Open questions"): a write-up's references would cite their authors,
  as academic practice requires, a case of the founder's "no names,
  unless necessary".

## The claims log

| Date | Claim (source) | How checked | Outcome |
|---|---|---|---|
| 2026-11-23 | Gemini's `invsqrt` theorems: 11 items (Gemini's record) | Lean, exhaustive runs, reading (`evidence/audits/`) | 5 proved (two of them under stated conditions, items 5 and 6), 1 holds on every input, 1 not proved, 1 conditional, 3 open or not checked |
| 2026-11-24 | ChatGPT's packet 039: the residual-quotient identities of a forward `dqi` decoder (ChatGPT) | Our own check, 350,000 rounds (`docs/LEDGER.md`) | Held; the route costs too much, closed |
| 2026-11-24 | Gemini's Theorem 19: 44 qubits × 1,499 = 65,956 for `invsqrt` (Gemini's record; part of register item 11 above) | Not yet | Open: spiral 1 |
| 2026-11-24 | A forum commenter's bound, reported in the public notes of "VQCC Own-Circuit Portfolio": no accepted `dfthcsos` table has λ_eff below √(−K × 3.914898) = 46.786 | Each step checked against the official verifier's code; K computed from the verifier's inputs (stage 5, `docs/course/stages/stage-05.md`) | Holds; the floor is approached, never reached (the guard is strict) |
| 2026-11-24 | ChatGPT's packet 040: a 42-product GF(2¹²) multiplication table and its circuit (36 qubits, no ancillas); a 66-AND inverse; the subfields they use; R ≥ 34 for any such table (ChatGPT) | Our own code, reading the packet as data (`tools/check_packet040.py`): every ordered pair, every gate, every inverse input | All hold; R ≥ 34 rests on a code-table entry we did not check |
| 2026-11-24 | ChatGPT's packet 041: our conjecture on erasing work by measurement, proved and strengthened (A + \|I\| ≤ 2A − 1; zero with a checkpoint); the Z/CZ correction for an AND of live parities (ChatGPT) | Our own statevector simulation of the full schedule, on 60 random programs with random outcomes, and two planted faults (`tools/check_packet041.py`) | Holds |
| 2026-11-24 | ChatGPT's packet 042: the synthesis step with a live quotient costs the same both ways; a computed quotient's information must be kept; the inverse's clean schedules (66/42, 69/39, 75/36) and its erasure (36 at 24); chains of one to three steps within 48 extra qubits (ChatGPT) | Our own checks of every finite claim: GF(16) on every input and outcome, a statevector run with planted faults, the word programs on every parent assignment, both phase constructions on all inputs, every schedule by our own bookkeeping (`tools/check_packet042.py`) | Holds; the GF(8) minimum of 3 Toffolis also holds with free X gates |
| 2026-11-24 | ChatGPT's packet 043: a degree-one synthesis step keeps its head in place with packed encodings (42m, 42(m + 1) or 42(m + 2) each way, no division); the canonical form needs b ≠ 0; at least 4 gates for a nonzero inverse phase (ChatGPT) | Our own checks: canonical recovery on every GF(16) input to m = 2, every encoding as an identity on GF(16) and GF(2¹²), the worked circuit both ways, the nullity recomputed (`tools/check_packet043.py`) | Holds; the bilinear-rank characterisation not computed |
| 2026-11-25 | ChatGPT's packet 044: the packed synthesis step does not compose along the public chain (two-step collisions on the nonsingular domain); the repair converts each step to canonical CRT form at r + 3 products against the public r + 2; clean conversion 318, clean head recovery 396, a 192-gate quotient phase (ChatGPT) | Our own checks (`tools/check_packet044.py`): the canonical step's kernel for every GF(16) denominator (r = 2, 3); the collision family; both general witnesses for all 67,200 node-set pairs; the quotient-phase identity on every GF(16)[θ] input and mask; the Clifford degree of each correction; every total. Our own count of how often the packed map fails: about 1/\|K\| of head pairs | Holds; no saving. The unchecked parts are the inherited packet 040 and 042 primitives, already checked in their own rows |
| 2026-11-25 | Gemini's answer to Question 1: μ₂(12) ≥ 34 by codes (three coupled [r, 12, ≥ 12] codes; Griesmer 31; the table's nonexistence of [33, 12, 12]); every [8, 4, ≥ 4] code contains all-ones, so μ₂(4) ≥ 9; μ₂(12) ≥ 35 conjectured (Gemini) | Proofs read; our own code (`tools/check_gemini_q1.py`): the Griesmer sum, the table's stored [34, 12, 12] generator matrix (minimum distance 12), all 30 binary [8, 4, ≥ 4] codes enumerated; the table entries read from codetables.de | Holds, given Jaffe's nonexistence result (published, not rederived); the conjecture open |
| 2026-11-25 | Gemini: for n ≥ 2, some a ≠ 0 makes the derivative of Tr(βx⁻¹) affine exactly when n ∈ {2, 3, 4} (every a for n = 2 and 3; a = β for n = 4), by an exact formula for the derivative's univariate coefficients (Gemini) | Our computation made before their answer and kept from them, n = 2 to 12; their coefficient formula for every a and coefficient, n = 3 to 7; their explicit derivatives for n = 3 and 4 on every input (`tools/check_gemini_trace.py`) | Holds. Our own first run had a bug in our top coefficient, found and fixed before the result was recorded |
| 2026-11-25 | Gemini: with their step recipes, no norm-inversion chain of subfields beats 66 ANDs for GF(2¹²) when products in GF(2^d) cost μ₂(d), the Frobenius is free and an inverse in GF(8) costs 3; GF(8) ⊂ GF(64) ⊂ GF(2¹²) is the unique minimum (Gemini) | Every step identity on every element of its field, inside GF(2¹²); the dual-basis norm and the pair-product count for eight (Q, m); every addition chain for n ≤ 11; the Griesmer numbers; the eight chains at μ₂(12) = 42 and 34; seven planted faults, all caught (`tools/check_gemini_towers.py`) | Holds for those recipes. Two corrections: their "exact step costs" are not lower bounds (x · x² in GF(16) costs at most 6, against μ₂(4) = 9); μ₂(3) = 6 comes from the code bound, not from Shokrollahi's theorem, whose range is empty for q = 2 |
| 2026-11-25 | ChatGPT's packet 045: μ₂(12) ≥ 33 by an elementary proof; a 42-product obstruction for curve interpolation (full local algebras, additive costs); five clean GF(2²⁴) division schedules, none better within 50 extra qubits; a four-product bound for the norm and conjugate product; the packed-map rate exactly (q − 1)/q² (ChatGPT) | Our own code (`tools/check_packet045.py`): no binary [13, 5, ≥ 6] code, by exhaustive search; the other steps' arithmetic; the rate criterion on every GF(16) head pair; the Pfaffian over GF(16)[θ]; the elliptic and genus-0 counts; the division totals | Holds where checked; the reductions to [32, 12], the general curve argument and the division schedules were read, not replayed. Our earlier wording on input promises corrected |

## The prediction log

| Date committed | What is predicted | Known beforehand? | Prediction | Measured | Gap |
|---|---|---|---|---|---|
| 2026-11-24 07:19 UTC, commit 7c582ca on `main` | The portfolio's public score, from the gate's figures | No | "28.71 together"; the remark that one failed `dqi` shot in the hidden evaluation would lower it was made in conversation, not committed (the exact figures, 28.708 and 28.664 with one failure, were worked out afterwards) | 28.70796 (submitted 11:03, scored 11:34) | within the stated rounding |
| 2026-11-24 13:11 UTC, commit 506f999 on `claude/stage-03` | The portfolio's `dqi` decoder: the share of its Toffolis in each part (`docs/course/stages/stage-03.md`) | Partly: the total (359,597 static, 356,981 a shot) and, from an earlier version's notes, the converter's share (about 33%) | key equation about 35%, converter about 33%, scan and phase about 25%, the rest about 7% | key equation 46.7%, converter 38.5%, scan and finish 14.8%, the rest 0 (Kaggle trace, 2026-11-24; split at the parts' own stage lines, so the split between the key equation and the converter is approximate) | the three free shares off by 7 to 12 points; the ranking as predicted, but the first two places depend on the split |
| 2026-11-24 13:11 UTC, commit 506f999 on `claude/stage-03` | What the decoder's 50 qubits beyond the syndromes hold | Yes: that there are 50; and, not noticed when predicting, the live counts at each stage line (in the build log in `evidence/runs/portfolio-rebuild-2.json`, committed 12:30) | three field words (36), a round counter and a length (13), a flag (1) | 24 qubits (840 to 863) used in every stage of the decoder, most likely held throughout; the other 26 most likely allocated and freed inside stages; no quantum round counter (inferred: the circuit has no loops) | the round counter wrong (by inference); the rest not identified by this trace |
| 2026-11-24 15:03 UTC, commit 0f3bafd on `claude/stage-04` | Qubits 840 to 863 (`docs/course/stages/stage-04.md`) | Partly: that they are used in every stage, and the live counts (865 at the key equation's first stage line) (stage 3); that the lineage's other key module allocates a 24-qubit carry and sets its first qubit to 1 (read as text) | the key equation's 24-qubit carry: two GF(2¹²) words, the first set to 1; first and last instruction on qubit 840 an X | first and last instruction on qubit 840 an X, in the key equation forward and undone; all 24 first used in the key equation and last used in its undoing; 24 qubits added before its extraction (Kaggle trace, 2026-11-24) | partly: the lifetime and the X gates on qubit 840 as predicted; the content not confirmed (within 173 instructions the 1 is copied into qubits 841 to 851, 843 from 841, so the first word is not simply 1), and what the register holds not identified; not predicted: it is erased by measurement |
| 2026-11-24 15:03 UTC, commit 0f3bafd on `claude/stage-04` | The parts' shares at function boundaries | Partly: stage 3's split at stage lines; the scan's cost in an earlier version's notes (44,286) | key equation 52%, converter 33%, scan 12.5%, finish 2.5%, gauge 0 | key equation 54.4%, converter 30.7%, scan 12.7%, finish 2.1%, gauge 0 | all five in their ranges, the points off by up to 2.4; but stage 3 had fixed the key equation and the converter together, the scan and the finish together, and the gauge, so two guesses were free: the synthesis's cost (28,000, near the top of 15,000 to 30,000) and the scan/finish split (anchored on the known 44,286) |
| 2026-11-24 15:03 UTC, commit 0f3bafd on `claude/stage-04` | Undoing over forward, key equation and converter | Partly: stage 3's rows (which turned out to be exact for the undoing) | 1.0 to 1.4, and 0.8 to 1.1 | 1.14 and 1.02 | in range, but implied by the row above's synthesis guess once the undoing stayed put (15,000 to 30,000 gives 1.12 to 1.33 and 0.82 to 1.06) |
| 2026-11-24 15:03 UTC, commit 0f3bafd on `claude/stage-04` | One round: an extraction group at slot s | Partly: stage 3's 55,823 row (used); otherwise only the module's text, which the run patches | T(s) = a·s + b; a 60 to 120; b 200 to 600 early, 400 to 1,200 late; 15 groups 25,000 to 45,000 | T(s) = 178 (s − 3) + 1,077 early, + 1,125 late, exactly for 13 of the 15 groups (the group at slot 3 costs 3,049, at slot 31 5,995); 55,777 in all | the form right, with s − 3 queries, not s; a and the early b off by 1.5 to 1.8 times the top of their ranges; the total off |
| 2026-11-24 17:39 UTC, commit 4c0749e on `claude/stage-05` | What the `dfthcsos` λ_eff floor of 46.786 is (`docs/course/stages/stage-05.md`) | Partly: 46.786 itself, the formula, the two guards, the reference's and the public entry's Λ and E_gap | λ_eff at the E_gap guard with Λ about 281.5 Ha: a floor on Λ, not on E_gap | λ_eff approaching the E_gap guard with Λ approaching 281.52; the bound is 2Λ − E_gap ≥ −K = 559.13 Ha, a forum commenter's (via the public notes), checked step by step against the verifier's code (Kaggle, 2026-11-24); it implies Λ > 281.52 for every accepted table | the numbers were free (Λ follows from 46.786, the formula and the guard); the reading partly right (the bound is on 2Λ − E_gap, with the E_gap guard) |
| 2026-11-24 17:39 UTC, commit 4c0749e on `claude/stage-05` | Where Λ's floor comes from | No | a fixed one-body part (30 to 80 Ha) plus a two-body bound (200 to 250 Ha) | no fixed one-body part; the bound ties Λ to E_gap through a constant K of the problem | wrong in form |
| 2026-11-24 17:39 UTC, commit 4c0749e on `claude/stage-05` | What is left below the public entry | Yes: the public entry's λ_eff (46.92) and 46.786 | at most 0.3% | 0.28 to 0.29% | not a test: arithmetic on two figures known beforehand, conditional on the floor being true |
| 2026-11-24 17:39 UTC, commit 4c0749e on `claude/stage-05` | What the verifier computes | Partly: the formula, from the task's paper | the paper's formula, E_SOS from the table, the two guards | as predicted, plus a domain check, a 100-digit recomputation of λ_eff, and the accuracy and qubit checks | right |
| 2026-11-24 18:15 UTC, commit 72ba8a3 on `claude/stage-06` | One `dfthcsos` loader under a generic compile of our own (`docs/course/stages/stage-06.md`) | Partly: the public loaders' 268.5 average at 8 bits (4,028 a pass) and the public best's 226.3 at 7 bits (from the ledger); our count of a random table's cost, made before predicting | at least 2.5 times the public's at 8 bits (700 or more), because the saving is in the table, not the compiler | 703.1 on average on each loader's real function, the change of its batch (696 to 704), 2.62 times; every compile simulated on all 1,220 addresses; the table is built for its loaders (bits 6 and 7), but our compile can use only 90 of the 435 Toffolis between us | consistent, not a test: one compile of our own, written after predicting, bounds generic compiles only from above; loader 14 is below 700; the count known beforehand for random words was 25 to 45% too high |
| 2026-11-24 18:15 UTC, commit 72ba8a3 on `claude/stage-06` | Whether the table's bits are simpler than random | No | median normal-form terms per output bit at most half of random words' | about the same as random over all bits (605.5 against 604.5); bit 0 alone a third (195 against about 610); bit 7 = bit 6 XOR one product of two address bits in every column | wrong as stated; two structures not predicted |
| 2026-11-24 18:15 UTC, commit 72ba8a3 on `claude/stage-06` | One loader at 7-bit words | Partly: the public best's 226.3 at 7 bits (a different table) | public compiler 225 to 245; ours 0.85 to 0.92 of its own 8-bit cost; unary iteration 1,218 | ours on the table, by the contract, 0.992; 0.887 on random words; 0.872 with bit 0 dropped (three loaders, on their batches); the public compiler not run at 7 bits; unary iteration 1,218 by construction | wrong on the table; within range on random words and the top 7 bits, which depend on how the 7-bit words are made; the public part untested |
| 2026-11-24 18:15 UTC, commit 72ba8a3 on `claude/stage-06` | Where the 15 loaders differ | Yes: their 15 costs (258 to 291) | loader 0 dearest, as its first rotation varies most; the spread follows distinct words per column | loader 0 dearest (291, known beforehand), but its first column has the fewest distinct words (215 of 1,220); the public cost against the sum of distinct words over the five columns: r = 0.66 over loaders 1 to 14 (0.51 over all 15) | the reason wrong; "dearest" not a test; the spread moderately correlated, its cause untested |

The log starts properly from spiral 1: from then on, a prediction is
committed before its measurement.
