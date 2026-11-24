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
- at all 14, the builder's count of live qubits equalled the count the line printed;
- with the tags removed, and the generator's later Fredkin lowering
  added back (2 × 10,320), the instruction count is exactly the
  published file's, 105,702,547;
- the Toffoli-like count, 359,597, equals both the generator's own count
  and the published file's;
- the registers are the published ones.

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

**A limit of this split.** The lines are printed from inside the parts,
and I matched each line to its part by its name and its place in the
order, without reading the parts' own code. So any work a part does
after its last line is counted with the next part. Three cases:

- the converter's first row may hold the end of the key equation's
  forward pass;
- the finish's prefix may hold the end of the converter;
- the key equation's first undoing row may hold the end of the
  converter's undoing.

The undoing of the `axis` stage prints no line of its own, so it is
counted in one of the two undoing rows of the key equation. Tags at function entry and exit would
settle all of this; that is the first task of stage 4.

**Prediction 2 against the measurement.**

| Part | Predicted | Measured | Gap |
|---|---:|---:|---:|
| The key equation (forward 63,348; undone 104,440) | about 35% | 46.7% (167,788) | 11.7 points low |
| The converter (forward 82,794; undone 55,704) | about 33% | 38.5% (138,498) | 5.5 points low |
| The scan and the phase, with the finish | about 25% | 14.8% (53,311) | 10.2 points high |
| Everything else (gauge, setup, cleanup) | about 7% | 0 | 7 points high |

The converter's share was partly known beforehand, from an earlier
version's notes (about 33%). The other three were free predictions, and
all three were wrong by 7 to 12 points. The ranking was right: the key
equation first, then the converter, then the scan, then the rest. The
sizes were not.

**Prediction 1 against the measurement.** The prediction assumed that
the 50 qubits hold fixed things. They do not: the generator allocates and
frees qubits as it goes. At the stage lines inside the decoder, only 24
to 37 of the 50 are allocated, yet 48 to 50 different ones are used
within each of its stages but one (`raw_boundary`, which uses 24), so the
same qubits serve different parts at different times.
The live counts at the stage lines:

- 840 at the start and at the end;
- 864 to 866 through the key equation and the converter, so 24 to 26
  beyond the syndromes;
- 877 when the finish ends, so 37 beyond;
- the peak, 890, which is the circuit's width. This trace does not show
  where in the circuit the peak falls, or what the extra qubits do there.

No qubit is a round counter: the rounds are written out one by one when
the circuit is built, so the round number is known classically. The
prediction's 7 counter bits were therefore wrong. 24 to 26 qubits would
fit two field words of 12 bits and one or two single qubits, and 37 would
fit three words and one; that is a count, not an identification. Six
qubits (858 to 863) are used together in every stage, as a 6-bit
register would be, but this trace does not show whether they hold the
length L.

**What this changes in our work.**

1. **The work outside the decoder costs no Toffolis.** The gauge is 65.0
   million instructions, 61.5% of the circuit, all classical bit
   operations and Clifford gates on the classical masks, done afresh in
   every shot. It leaves 69 of the 4,095 positions without a point test
   (4,026 tests). How it picks them is not yet read.
2. **The scan is cheap.** The scan together with the finish's closing
   costs 51,559 Toffolis, at most 12.8 a point test, where our design
   A1.1 spends 92 a position. The lineage's own ledger, read as text
   from an earlier version of its pipeline, prices the scan alone at
   44,286 (11.0 a point test). That figure is not measured here: no
   stage line falls between the scan and the finish's closing.
3. **Undoing is not symmetric.** Undoing the key equation costs 1.65
   times its forward pass; undoing the converter costs 0.67 times its
   forward pass. Why is open. Of the circuit's 72,073
   measurement-and-reset operations (`HMR`), 44,078 fall in the scan and
   finish.
4. **The predictions undervalued the key equation and the converter.**
   Together they are 85% of the Toffolis. The scan, where our own designs
   spent most of theirs, is 15%.

**Open, for stage 4.** Separate the scan from the finish's closing, by
tagging at function entry and exit, not only at the stage lines. Find
out why the key equation's undoing costs more than its forward pass.
Read how the gauge chooses its 69 positions, and what the 24 to 26 qubits
held through the key equation are.
