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

To follow: the trace with tags at function entry and exit, and the gap to
each prediction.
