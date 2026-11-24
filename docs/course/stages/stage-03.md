# Stage 3: `dqi` I, the problem, and why decoding matters

Planned for 2026-11-25; started 2026-11-24, as soon as stage 2 was done
(`docs/course/README.md`, "Stages, not days"). The handout:
`docs/briefs/2026-11-24-2-stage-03-handout.md`.

## Prediction, committed before tracing

Written by Claude on 2026-11-24, before the portfolio's `dqi` circuit is
traced with our own tools. This commit's hash goes in the prediction log
(`docs/paper/QUESTIONS.md`) when the measurement is made.

**What is known beforehand.** The circuit runs on 890 qubits, 840 of
them the 70 syndrome words of 12 bits, with 356,981 Toffolis on average
per shot (`evidence/gates/07-portfolio-582d0acb.json`). Partly known:
an earlier version of the same lineage reports its "converter" at about
119,000 of about 366,000 static Toffolis (its design 60 notes, read as
text on 2026-11-24), so the converter's share is not a free prediction.

**Prediction 1: what the other 50 qubits hold.**

| Part | Qubits |
|---|---|
| Three GF(2¹²) words of working space: the discrepancy, a product or inverse in progress, and the retained "head" word its notes mention | 36 |
| The round counter (70 rounds: 7 bits) and the current length L (up to 35: 6 bits) | 13 |
| A control flag (whether a round swaps) | 1 |
| Total | 50 |

Confidence: low on the split, high that most of the 50 are field words
rather than counters, because each Berlekamp–Massey round needs at
least one field product of two quantum words, and a product needs a
fresh output word.

**Prediction 2: where the Toffolis go** (shares of the 356,981).

| Stage | Share |
|---|---|
| The key equation (Berlekamp–Massey's rounds, in place) | about 35% |
| The converter (a change of representation, partly known: about 33%) | about 33% |
| The scan over the 4,095 positions, and the phase | about 25% |
| Everything else (setup, padding, cleanup) | about 7% |

The scan is the weakest guess. Our own design A1.1 spends 92 Toffolis
per position, which over 4,095 positions is more than this whole
circuit, so the portfolio's scan must work differently. A quarter of
the total would be about 22 Toffolis per position.

## Measurement

Measured by Claude on 2026-11-24, in the Kaggle run "Involute stage 3
dqi trace" (version 1, 13:28 to 13:42 UTC). The script is
`tools/kaggle/stage3_trace.py`, and its records are
`evidence/runs/stage3-dqi-trace.json` and
`evidence/runs/stage3-dqi-stage-events.jsonl`.

**How.** The circuit file carries no stage markers, but its generator
prints a line at each stage while it builds. The run built the decoder
again, as the generator's `build.py` does (profile stack100), with emit.py
under a wrapper of ours. At each of those lines, the wrapper appended
`INFO_TAG "@stage:<name>"` to the generator's circuit builder. A tag
changes nothing the circuit computes. Our own counter then read the
tagged circuit as text, and counted the Toffoli-like gates (CCX, CCZ and
CSWAP, one each) between tags. Checks, all passed:

- all 14 stage lines were tagged;
- at all 14, the builder's count of live qubits equalled the count the
  line printed;
- with the tags removed, and the generator's later Fredkin lowering
  added back (2 × 10,320), the instruction count is exactly the
  published file's, 105,702,547;
- the Toffoli-like count, 359,597, equals both the generator's own count
  and the published file's;
- the registers are the published ones.

These compare counts, per kind of instruction and in total, and the
registers. They do not compare the instruction stream itself.

Which stage is which comes from the generator's top-level emit function,
read as text. The lane-B builder calls it as `Full.emit`, and it emits,
in order:

1. the mask gauge;
2. the key equation forward;
3. the converter (its module is `transpose_handoff_outer`);
4. the finish's prefix;
5. the scan over the 4,095 positions, with 4,026 point tests, a figure
   the function asserts;
6. the finish's closing;
7. the converter undone;
8. the key equation undone;
9. the gauge closed.

All figures below are static counts. The mean per shot is 356,981
(`evidence/gates/07-portfolio-582d0acb.json`), 2,616 fewer: some
Toffolis are under classical conditions.

| Generator's stage line | Part | Toffolis | Share |
|---|---|---:|---:|
| `hybrid_adaptive_mask_gauge` | gauge, opened | 0 | 0 |
| `repeated_first3_prefix` | key equation, forward | 1,171 | 0.33% |
| `repeated_axis_prefix` | key equation, forward | 55,823 | 15.52% |
| `repeated_local_prefix` | key equation, forward | 6,354 | 1.77% |
| `odd_border_and_elimination` | converter, forward | 29,577 | 8.23% |
| `odd_full_preimage` | converter, forward | 53,217 | 14.80% |
| `raw_boundary` | converter, forward | 0 | 0 |
| `hybrid_finish_prefix` | finish, prefix | 1,752 | 0.49% |
| `hybrid_shared_finish_return` | the scan, then the finish's closing | 51,559 | 14.34% |
| `shared_seam_undo_odd_full_preimage` | converter, undone | 1,470 | 0.41% |
| `shared_seam_restored_raw_inputs` | converter, undone | 54,234 | 15.08% |
| `repeated_local_return` | key equation, undone | 37,193 | 10.34% |
| `repeated_first3_return` | key equation, undone | 67,247 | 18.70% |
| `hybrid_all_original_inputs_restored` | gauge, closed | 0 | 0 |
| Total | | 359,597 | 100% |

Each row counts the gates between the previous line and its own; the
generator prints a stage's line when the stage ends.

**A limit of this split.** The lines are printed from inside the parts.
Claude matched each line to its part by its name and its place in the
order, without reading the parts' own code. So any work a part does
after its last line is counted with the next part. Four cases:

- the converter's first row may hold the end of the key equation's
  forward pass;
- the finish's prefix may hold the end of the converter;
- the key equation's first undoing row may hold the end of the
  converter's undoing;
- the gauge's closing row holds 252,894 CX, 568 SWAP and one X on
  qubits, most likely the end of the key equation's undoing (no
  Toffolis).

The undoing of the `axis` stage prints no line of its own, so it is
counted in one of the two undoing rows of the key equation. Tags at
function entry and exit would settle all of this; that is the first task
of stage 4. Until then, every split between neighbouring parts below
carries this limit.

**Prediction 2 against the measurement.**

| Part | Predicted | Measured | Gap |
|---|---:|---:|---:|
| The key equation (forward 63,348; undone 104,440) | about 35% | 46.7% (167,788) | 11.7 points low |
| The converter (forward 82,794; undone 55,704) | about 33% | 38.5% (138,498) | 5.5 points low |
| The scan and the phase, with the finish | about 25% | 14.8% (53,311) | 10.2 points high |
| Everything else (gauge, setup, cleanup) | about 7% | 0 | 7 points high |

The converter's share was partly known beforehand, from an earlier
version's notes (about 33%). The other three were free predictions, and
all three were wrong by 7 to 12 points. As split here, the ranking came
out as predicted: the key equation first, then the converter, then the
scan, then the rest. But the first two depend on the split's limit: if
most of the first undoing row of the key equation (37,193 Toffolis)
belonged to the converter, their order would reverse. Two figures do not
depend on the limit: the scan with the finish's closing, 51,559 Toffolis
(14.3%), which has stage lines on both sides; and the gauge's zero.

**Prediction 1 against the measurement.** Known beforehand, and not
noticed when the prediction was written: the generator's stage names and
the live counts at each line were already in our records. They are in the
build log kept in `evidence/runs/portfolio-rebuild-2.json`, committed at
12:30, 41 minutes before the prediction. So the counts below are not new
findings of this trace; the per-qubit use is.

The prediction assumed that the 50 qubits hold fixed things. Most
likely about half do. The live counts at the stage lines:

- 840 at the start and at the end;
- 864 to 866 through the key equation and the converter, so 24 to 26
  beyond the syndromes;
- 877 when the finish ends, so 37 beyond;
- the peak, 890, which is the circuit's width. This trace does not show
  where in the circuit the peak falls, or what the extra qubits do there.

The per-qubit use (`evidence/runs/stage3-dqi-qubits.json`) matches these
counts. Qubits 840 to 863 (24) are used in every stage of the decoder,
from about the key equation's first Toffoli to the end of its undoing, so they
are most likely held throughout. Qubits 864 to 889 (26) are used in 10
or 11 of the 12 stages (867 in only 3). With only 1 or 2 of them
allocated at each stage line before the finish, they are most likely
allocated and freed inside the stages.

24 qubits are exactly two field words of 12 bits, and 24 to 26 would fit
two words and up to two single qubits; 37 would fit three words and
one. That is a count, not an identification.

The round counter is inferred, not traced. The generator writes the
circuit out instruction by instruction, with no loops in the file, so a
round's number is fixed when its instructions are written. A quantum
round counter would then serve no purpose. If that holds, the
prediction's 7 counter bits were wrong. Whether any of the 24 hold the
length L, this trace does not show.

**What this changes in our work.**

1. **The work outside the decoder costs no Toffolis.** The two gauge
   segments are 65.0 million instructions, 61.5% of the circuit. They
   hold no Toffolis: almost all of it is classical bit operations on the
   masks and classical conditions (about 11.0 million `PUSH_CONDITION`
   and `POP_CONDITION`), done afresh in every shot. On qubits they hold
   only 7,288 Z gates when the gauge opens and, when it closes, the CX
   tail listed under the limit above. The gauge's own share of the instructions is therefore a
   little less than 61.5% (about 61.3% without that tail). It leaves 69
   of the 4,095 positions without a point test (4,026 tests). How it
   picks them is not yet read.
2. **The scan is cheap.** The scan together with the finish's closing
   costs 51,559 Toffolis, at most 12.8 a point test, where our design
   A1.1 spends 92 a position. The lineage's own ledger, read as text
   from an earlier version of its pipeline, prices the scan alone at
   44,286 (11.0 a point test). That figure is not measured here: no
   stage line falls between the scan and the finish's closing.
3. **Undoing may not be symmetric.** As split here, undoing the key
   equation costs 1.65 times its forward pass, and undoing the converter
   0.67 times. But the split's limit moves work in exactly that
   direction: the end of the key equation's forward pass may sit in the
   converter's row, and the end of the converter's undoing in the key
   equation's. So this is a question for stage 4, not a finding. Of the
   circuit's 72,073 measurement-and-reset operations (`HMR`), 44,078
   fall in the scan and the finish's closing (44,486 with the finish's
   prefix).
4. **The predictions undervalued the decoder's middle.** Whatever the
   split between them, the key equation and the converter together are
   85% of the Toffolis. The scan, where our own designs spent most of
   theirs, is 15%.

**Open, for stage 4.** Tag at function entry and exit, not only at the
stage lines, to:

- separate the scan from the finish's closing;
- settle the four boundary cases above;
- with them, settle the ranking and the asymmetry.

Also, read how the gauge chooses its 69 positions, and what qubits 840
to 863 hold.

**Records.** The run's full profile (`profile.npz`, 2.0 MB: the window
counts, every Toffoli's position and qubits, and per-stage use of every
qubit) stays with the Kaggle run's output. The per-qubit figures above
are drawn from it into `evidence/runs/stage3-dqi-qubits.json`. The
record's field `conditioned` counts only Toffolis with an inline `if`
guard (none). Toffolis inside `PUSH_CONDITION` blocks are not counted
there. So it does not contradict the 2,616-Toffoli gap above between
the static count and the mean per shot. At least 1,712 Toffolis sit
inside condition blocks; how many in all is not counted.
