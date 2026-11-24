# Stage 4: `dqi` II, decoding in reversible circuits, and undoing work cheaply

Planned for 2026-11-26; started 2026-11-24, when stage 3 was done. The
handout: `docs/briefs/2026-11-24-3-stage-04-handout.md`.

## What the code says, read as text before predicting

Read by Claude on 2026-11-24, as text only. These are files of the
portfolio's `dqi` generator ("VQCC Own-Circuit Portfolio", v17,
Apache 2.0), and the reading is ours.

- **There is no Berlekamp–Massey round loop.** The syllabus's
  assignment assumed one. The key equation in this lineage (the
  "repeated" key) works in three parts:
  - An **extraction** over 15 groups. Group g takes the next pair of
    syndrome words, at slot s = 3 + 2g (s = 3, 5, ..., 31). It reduces
    the pair against every earlier slot with one "pair query" per slot,
    s in all, and then divides. The early groups (s < 17) divide with a
    deferred inverse; the late ones (s ≥ 17) use a controller that
    carries a one-qubit "rolling flag" from group to group. A special
    first part handles the first three slots.
  - An **axis** and a **local** step.
  - A **synthesis** over the nodes. Each node maps the pair (N, D) to
    (D, N + P), like a continued fraction. It ends with a numerator of
    35 words and a denominator of 36.

  So "one round" here is one extraction group, and its cost should
  grow with s.
- **Stage 3's split had a gap the code explains.** The synthesis runs
  inside the key equation, after the last stage line the key equation
  prints. So stage 3 counted it with the converter's first row
  (`odd_border_and_elimination`).
- **The other key module of the lineage** ("hybrid key") opens by
  allocating a 24-qubit "carry" register and setting its first qubit to
  1. The repeated key used here was not read that far.

## Predictions, committed before the trace

Written by Claude on 2026-11-24, before the stage-4 trace. This commit's
hash goes into the prediction log.

**Prediction 1: qubits 840 to 863.** They are the key equation's 24-qubit
carry register: two GF(2¹²) words, the first set to 1. It is allocated
when the key equation starts, and the first instruction on qubit 840 is
an X. It is freed when the key equation's undoing ends, and the last
instruction on qubit 840 is an X. Known beforehand: the hybrid key's
code does this; whether the repeated key does was not read.

**Prediction 2: the parts at function boundaries** (shares of the
359,597 static Toffolis; stage 3's split by stage lines in brackets).

| Part | Prediction | Range | Stage 3 |
|---|---:|---|---:|
| Key equation (forward and undone) | 52% | 48 to 58% | 46.7% |
| Converter (forward and undone) | 33% | 28 to 37% | 38.5% |
| Scan alone | 12.5% | 11.5 to 13.5% (about 45,000) | with the finish, 14.3% |
| Finish (prefix and closing) | 2.5% | 0.5 to 4% | |
| Mask gauge (opened and closed) | 0 | | 0 |

The key equation gains, and the converter loses, about the synthesis's
forward cost, which I put at 15,000 to 30,000 Toffolis. Known
beforehand: stage 3's segment totals, and the lineage's own ledger,
which prices the scan at 44,286 in an earlier version (read as text).

**Prediction 3: undoing.** With function boundaries, the key equation's
undoing costs 1.0 to 1.4 times its forward pass (stage 3: 1.65), and the
converter's 0.8 to 1.1 times (stage 3: 0.67). Most of stage 3's
asymmetry was the boundary.

**Prediction 4: one round** (one extraction group at slot s). The cost
is T(s) = a·s + b:

- a, the cost of one pair query: 60 to 120 Toffolis, about one or two
  GF(2¹²) products at 51 each;
- b, the fixed cost of a group: 200 to 600 for the early groups, and
  400 to 1,200 for the late ones with the rolling-flag controller;
- the 15 groups' forward total: 25,000 to 45,000 of the 55,823 in stage
  3's `repeated_axis_prefix` row, with the axis making up most of the
  rest.

Confidence: high on the form a·s + b, low on a and b.

## Measurement

Kaggle run "Involute stage 4 dqi calls" (version 1, 2026-11-24 15:12 to
15:30 UTC, script `tools/kaggle/stage4_trace.py`, SHA-256 f0e45905…).
Its records are in `evidence/runs/` (`stage4-dqi-*`), and
`tools/stage4_parts.py` turns them into the figures below. Two kinds of
figure need files that stay with the Kaggle run's output: the live
counts between the key equation's halves (the full list of calls), and
single instructions on qubits 840 to 889 (the run's profile). The tool
takes each qubit's first and last instruction from the profile; the
fan-out from qubit 840 was read from it by hand.

### Method

The decoder was built again from its generator, as in stage 3, under a
wrapper of ours. Inside the generator's full emit, the wrapper added an
`INFO_TAG` to the circuit when a function of the generator started and
when it returned (Python's `sys.monitoring`; Python 3.13 on Kaggle).
That covered every call down to depth 4 below the full emit, and calls
of 26 named functions down to depth 8: the key equation's pieces, the
stage function, and the gauge's and the scan's entry points. Generator
functions were not followed, and the depth counts only the calls that
were, so a call made inside a generator reads one level shallower. A
call's cost is the count of Toffoli-like gates between its two tags. The
stage lines were tagged too, as in stage 3.
`tests/test_stage4_wrapper.py` runs the wrapper, taken from the script
as it ran, on a small made-up generator.

### Checks

- **The tags change none of the counts checked.** With the tags removed
  and the Fredkin lowering applied, the instruction count is the
  published file's (105,702,547), and so is the count of each kind of
  instruction. The Toffoli-like count is 359,597, as the generator says,
  and the registers equal the published file's. These are counts; the
  instructions were not compared one by one.
- **The Toffolis between stage lines equal stage 3's,** in all 15
  segments. (Their instruction counts differ by this run's function
  tags.) At each of the 14 stage lines, the live-qubit count the
  generator printed equals the builder's.
- **Every tagged call was closed.** 120,900 calls were tagged and
  measured, with no tag missing or repeated. Over the whole run, 56
  calls the wrapper followed ended in an exception, and it closed each
  of them.
- **Two helpers reached the cap** of 25,000 tagged calls per function:
  an attribute lookup in the gauge's lender and a mask-scaling helper in
  the gauge. Their tagged calls have no Toffoli gates, and the calls past
  the cap are counted in their callers.
- **Work outside every tagged call is still counted.** A function deeper
  than the trace followed is counted in its caller's total, and between
  its neighbours' tags. In the forward key equation, 5,418 Toffolis lie
  outside its tagged calls, in two pieces. The undoing has two tagged
  calls ("endpoint queries") of the same total, 5,418. In the
  extraction, 12,463 lie outside tagged calls.
- **The extraction that runs is not the module's text.** The generator
  patches it before the emit ("70B1"), so the code read before the
  predictions was not the code that ran. The trace records what ran.

### The parts at function boundaries

The full emit's ten pieces, in order (the gauge's are classical bits
only):

| Work | Toffolis | Measurements (HMR) |
|---|---:|---:|
| Mask gauge, opened (59,772,594 instructions) | 0 | 0 |
| Key equation, forward | 91,348 | 5,292 |
| Converter, forward | 54,794 | 6,270 |
| Finish, forward | 1,752 | 408 |
| Scan (4,095 positions) | 45,834 | 42,320 |
| Finish, undone | 5,725 | 1,758 |
| Converter, undone | 55,704 | 6,774 |
| Converter's carrier, cleaned | 0 | 0 |
| Key equation, undone | 104,440 | 9,251 |
| Mask gauge, closed (4,988,999 instructions) | 0 | 0 |
| **All** | **359,597** | **72,073** |

**Prediction 2** (the parts' shares):

| Part | Predicted | Range | Measured | |
|---|---:|---|---:|---|
| Key equation | 52% | 48 to 58% | 54.4% (195,788) | in range |
| Converter | 33% | 28 to 37% | 30.7% (110,498) | in range |
| Scan alone | 12.5% | 11.5 to 13.5% | 12.7% (45,834) | in range |
| Finish | 2.5% | 0.5 to 4% | 2.1% (7,477) | in range |
| Mask gauge | 0 | | 0 | as predicted |

The key equation gained 28,000 Toffolis from stage 3's split, and the
converter lost them: the synthesis's forward cost, exactly 28,000
(predicted 15,000 to 30,000). It runs after the key equation's last
printed stage line, so stage 3 counted it in the converter's first row.

The five hits are not five independent ones. Stage 3's totals, known
beforehand, already fixed the key equation and the converter together
(306,286, 85.2%), the scan and the finish together (53,311, 14.8%), and
the gauge (0). Two things were free to guess: the synthesis's cost,
which moves Toffolis between the key equation and the converter (28,000,
near the top of its range), and the split between the scan and the
finish (anchored on the known 44,286). Both were in range.

**Prediction 3** (undoing over forward): the key equation 1.14
(predicted 1.0 to 1.4), the converter 1.02 (predicted 0.8 to 1.1). Both
are in range. But the undone totals turned out to be exactly stage 3's
rows (37,193 + 67,247 and 1,470 + 54,234). Only the forward boundary
moved, so stage 3's asymmetry (1.65 and 0.67) was all that one
boundary. With the undoing fixed, both ratios follow from Prediction 2's
synthesis guess (15,000 to 30,000 gives 1.12 to 1.33 and 0.82 to 1.06),
so Prediction 3 adds no evidence of its own.

### Qubits 840 to 863

**Prediction 1** holds in part. The register's lifetime and the X
gates on qubit 840 are as predicted. Its content ("two GF(2¹²) words,
the first set to 1") is not confirmed, and what it holds is not
identified:

- The first instruction on qubit 840 is an X, in the forward key
  equation; its last is an X, in the key equation's undoing.
- All of qubits 840 to 863 are first used in the forward key equation
  and last used in its undoing.
- 840 qubits are live when the key equation starts and 864 when its
  extraction starts: 24 were added before the extraction. The live count
  returns to 840 across the undoing.

Two things were not predicted:

- Within 173 instructions, the 1 is copied into qubits 841 to 851
  (their first instructions are CX gates from qubit 840, or for 843 from
  841). So the register does not start as simply the field element 1 in
  its first word. This trace does not say what it represents.
- The register is erased by measurement: the last instruction on each of
  qubits 841 to 863 is a measurement (HMR). In all, 43 of the 50 qubits
  beyond the syndromes end with a measurement. All 50 are first used in
  the forward key equation and last used in its undoing.

The trace sees use, not allocation, so it does not prove that the same
register is held from start to end. Between the key equation's two
halves, the live count is at least 865 at the entry and exit of every
tagged call.

### One round: the extraction's groups

The groups cost (forward):

| Slot s | Toffolis | Pair queries | Their Toffolis | The rest |
|---:|---:|---:|---:|---:|
| 3 | 3,049 | 0 | 0 | 3,049 |
| 5 to 15 (6 groups) | 1,433 rising by 356 a group to 3,213 | s − 3 | 178 (s − 3) | 1,077 each |
| 17 to 29 (7 groups) | 3,617 rising by 356 a group to 5,753 | s − 3 | 178 (s − 3) | 1,125 each |
| 31 | 5,995 | 28 | 4,984 | 1,011 |
| **All 15** | **55,777** | **210** | **37,380** | |

So T(s) = 178 (s − 3) + 1,077 for the early groups and + 1,125 for the
late ones, exactly, apart from the first and the last group. A pair
query costs 173 or 183 Toffolis (183 when its connection constant is
not zero). In an early group, 780 of the 1,077 are one "reciprocal
packet" (the division).

**Prediction 4** against this:

| | Predicted | Measured | |
|---|---|---|---|
| The form a·s + b | high confidence | exact for 13 of the 15 groups (not those at slots 3 and 31), with s − 3 queries, not s | right form |
| a, one pair query | 60 to 120 | 173 or 183 | wrong: about 1.5 times the top |
| b, early groups | 200 to 600 | 1,077 | wrong: about 1.8 times the top |
| b, late groups | 400 to 1,200 | 1,125 | in range |
| The 15 groups' total | 25,000 to 45,000 | 55,777 | wrong |
| The rest of the 55,823 row | mostly the axis | the axis is 46 | wrong |

The predictions read the module's loop (`for old in range(slot)`, s
queries a group). The patched extraction that ran makes s − 3. In the
call's own numbering, the group whose new node is t (t = 3 + g, from 3
to 17) queries each earlier node from 3 to t − 1 twice: once with a
zero constant (173 Toffolis) and once with a non-zero one (183). That
is (s − 3)/2 nodes and s − 3 queries, which is why a group's queries
sum to exactly 178 (s − 3). The first three slots have their own step
before the groups. Pricing a pair query
at one or two field products was too low. The generator's field product
(`xor_product`) costs 42 Toffolis in 147 of its 149 tagged calls (15 in
the other two), all in the converter and the finish. A pair query's 173
or 183 is about four times 42; that is arithmetic, not a count of the
products inside a pair query, which were not tagged.

### The rest of the key equation

- **Forward (91,348):** the first three slots 1,171; the 15 groups
  55,777; between the extraction and the synthesis 6,400 (the axis 46,
  two seeds 168, the local step 768, and 5,418 in two untagged pieces of
  2,646 and 2,772); the synthesis 28,000 over 33 nodes. The untagged
  pieces are most likely the endpoint queries: the undoing makes them as
  two tagged calls of the same two amounts.
- **A synthesis node** costs about 42 Toffolis per degree of the
  numerator: exactly 42 (d + 1) for degree d from 19 to 35, and 203 +
  42 (d − 3) or 210 + 42 (d − 4) below, for odd and even d.
- **Undone (104,440):** the extraction 61,433 (1.08 times its forward;
  it makes the same 210 pair queries at the same 37,380), the synthesis
  36,206 (1.29 times), the endpoint queries 5,418, and 1,383 in the local
  step, seeds and axis.

## What changes

- **Where the Toffolis are.** The key equation is 54% of the decoder.
  The largest piece the trace does not break down is the converter's
  core (`transpose14_core`), one call each way: 104,380 (29.0%). (The key
  equation's extraction, also one call each way, is larger at 118,381,
  32.9%, but splits into the pieces below.) In the key equation, the
  pair queries are 74,760 (210 forward and 210 undone, 20.8%) and the
  synthesis 64,206 (28,000 forward and 36,206 undone, 17.9%). A cheaper
  decoder of ours has to price these three first.
- **The predicted ranking holds, and the order is no longer in doubt:**
  key equation, converter, scan, finish.
- **The next stage that touches `dqi`** should start from the numbers
  here, not from the module text: the run patches what it imports, and
  a reading of the text missed it.

## Records

- `evidence/runs/stage4-dqi-trace.json`: the run's record (its register
  lists replaced by a one-line summary, as in stage 3).
- `evidence/runs/stage4-dqi-calls.jsonl`: 9,547 of the run's 120,900
  calls: every call that is at depth 0 or 1, or has any Toffoli, or
  carries a stage label, each with its running Toffoli count at entry
  and exit.
- `evidence/runs/stage4-dqi-parts.json`: the figures above that
  `tools/stage4_parts.py` computes (all but the two kinds named at the
  start of "Measurement"); its qubit section needs the run's profile,
  which stays on Kaggle.
- `evidence/runs/stage4-dqi-stage-events.jsonl`: the 14 stage lines as
  the wrapper saw them.
