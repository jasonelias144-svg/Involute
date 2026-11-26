# The `dqi` decoder's census: combining up and dividing down

Claude, 2026-11-26. Engineering item 2's first avenue, as meeting 4 agreed
it after Claude's correction (meetings, PR #7): a census of the decoder's
Toffolis by kind, looking for a saving of 2,000 Toffolis a shot or more
that needs no new construction, and a candidate for Codex's check if one
is found. The decoder is the portfolio's
(`docs/analysis/dqi-portfolio-decoder.md`). Part 1 (sections 1 to 3) works
from our own stage-4 trace (`evidence/runs/stage4-dqi-calls.jsonl`); part 2
(sections 4 to 7) from Kaggle runs of our code, with the evidence named in
each section. `tools/dqi_census.py` and `tools/dqi_temporaries.py` compute
every number, and their tests pin them. The generator's source was read as
text only.

## The method: the founder's perspective

The founder, 2026-11-26, in four messages:

> Ok, so this may be unrelated, but I had a life changing moment when I
> first indexed a massive database. Operations began running 1000x
> faster, literally. Since then, I have utilized that strategy, as well as
> divide-and-conquer in various ways to optimize algorithms. Maybe those
> old tricks might pay off, unless that is already being done, and is
> completely obvious. To me, it is like turning your computer off and then
> on when troubleshooting, it is where I start.

> Sounds good. Try them out. The concept behind each optimization strategy
> often has multiple implementations within the same problem. So I have
> used divide-and-conquer in completely different ways, on completely
> different parts within the same problem, and indexing as well. I think
> of indexing as related to equivalence classes in set theory and
> equivalence relations. Also related to tokens and information chunking.

> Indexing and divide-and-conquer cover the ways to combine-up and
> divide-down.

> Probably not mentioned in the book, more of a personal perspective, now
> shared for the first time, but worth recording and working from, if it
> leads to anything useful.

**How the census uses it** (Claude's procedure, built on the founder's
idea). For each chunk of the decoder:
1. **Combine up.** Find the chunk's class and how many times it occurs.
   That says what a saving there is worth.
2. **Divide down.** Break the class into its parts. That says where its
   cost sits.
3. **Alternate** until the chunk gives either a saving or a proof that it
   has none.

**Where each strategy already appears.** Both run through the decoder, as
the founder says, in several forms:
- **Dividing down:**
  - fields built in layers, from GF(2²⁴) to GF(2¹²);
  - the 173-term splitting of the pair query's product;
  - the synthesis's point-by-point products (the Chinese remainder
    theorem);
  - the converter's recursive Euclid.
- **Combining up:** the shared norms, where one value serves several steps.
- **Both, in sequence:** the synthesis splits a product into point products,
  then combines them back by interpolation.

What the circuit can't use is the classic trade of memory for speed. The
cost is qubits² × Toffolis × R. At 890 qubits, one more qubit costs about
as much as 800 Toffolis. So keeping one synthesis head (24 qubits, worth
about 19,000 Toffolis) to save its 338-Toffoli recovery doesn't pay.

## 1. Dividing down: the key equation by piece

| Piece | Forward | Undone |
|---|---:|---:|
| Pair queries | 37,380 | 37,380 |
| The rest of the extraction (first three slots, divisions, shear, other work) | 19,568 | 24,053 |
| Endpoint queries¹ | 5,418 | 5,418 |
| Axis, seeds, local step | 982 | 1,383 |
| Synthesis (33 steps) | 28,000 | 36,206 |
| **Key equation** | **91,348** | **104,440** |

¹ In the forward they run untagged at the top of the key equation. The
undo tags them as two calls of 2,646 and 2,772, the same total.

**By kind:**
- **Forward computation:** 91,348.
- **Reversal paid in Toffolis:** most of the undo. By our reading, 141,352
  of the key equation's 195,788 Toffolis (72%) act inside recurrences that
  run in place on live data. These are the pair queries (74,760), the
  endpoint queries (10,836), and the synthesis steps less the undo's
  divisions (55,756). A register holding live data can't be cleared by a
  measurement, so as the decoder is built these reversals have to be paid
  in Toffolis. The rest is mostly divisions, whose temporaries the
  decoder already clears by measurement.
- **Erasure by measurement, and its repayment:** the forward measures away
  values it can recover later: the synthesis heads and the divisions'
  intermediates. The undo pays to recover them. Its excess over the
  forward, 13,092, is that price:
  - synthesis +8,206; the 25 fused steps each spend 338 on a division
    in GF(2²⁴) (8,450 in all);
  - the rest of the extraction +4,485;
  - axis, seeds and local step +401.

So the candidate meeting 4 named doesn't appear at the function level: a
register reversed by Toffolis while it holds only a low-degree function of
what is still held. If such a register exists, it is below the level of a
function call.

## 2. Combining up: the decoder's chunks

Each call's own Toffolis, the ones none of its tagged children account
for, put into classes by (function, Toffolis per call). All 359,597 fall
into 106 classes. Five carry 61%:

| Chunk | Calls × Toffolis each | Toffolis | Share |
|---|---:|---:|---:|
| The converter's core, undone | 1 × 52,633 | 52,633 | 14.6% |
| The converter's core, forward | 1 × 51,747 | 51,747 | 14.4% |
| The scan's cell, one per position | 3,769 × 11 | 41,459 | 11.5% |
| Pair query, class 1 | 210 × 183 | 38,430 | 10.7% |
| Pair query, class 2 | 210 × 173 | 36,330 | 10.1% |

What it says:
- One Toffoli off the scan's cell is worth up to 3,769 a shot (the calls
  with exactly 11 own Toffolis; section 6 counts 4,026 cells in all). Many
  of the scan's Toffolis run only on some shots, so a saving there has to
  be priced on the verifier's average, not counted statically.
- Ten Toffolis off the 183-Toffoli pair query would be worth 2,100 a shot,
  past the 2,000 bar on its own.
- The converter's core is 29% of the decoder in two undivided chunks: our
  trace stops at its top call. (Divided down in part 2, section 4.)
- *Corrected in part 2:* the first version of this table had the
  converter's two calls the wrong way round. The forward is the smaller,
  51,747, run inside the key equation's prefix; the undo is 52,633
  (`tests/test_dqi_census.py` now pins which is which).

## 3. One full cycle: the pair query's two classes

**Divided down.** The two classes differ only in the query's connection
constant h. This part is already known (`docs/analysis/dqi-pair-query.md`,
confirmed by our check of packet 049):
- **The map.** A pair query computes D ⊕= x·N and Z ⊕= (h·x + tr x)·N²,
  where x is the head evaluated at the target node.
  - With h = 0 the second coefficient, tr x, lies in K = GF(2¹²), and the
    list has 173 terms.
  - With h ≠ 0 it is a whole element of GF(2²⁴): 183 terms, for each of
    the 29 nonzero values that occur.
- **Removing h by a change of gauge doesn't pay.** Q_h = G_h Q_0 G_h
  costs 99 + 173 + 99 = 371, against 183.
- **Flip-graph walks** of about 10 million steps from both lists found
  nothing shorter.

What is new here is the order of the queries.

**Combined up.** The queries come in 14 groups, of 2, 4, …, 28 queries
(each way). In every group, h is 0 at every other query: in the forward,
starting with the first; the undo runs the same queries in reverse. That
is 105 zeros in 210, each way.

**Bound.** Within a group, the connection at a query is the sum of the
inverses of the step constants still to come, its own included. From one query to the next
it changes by one such inverse, which is never zero, because every step
constant is nonzero. So two pair queries in a row can never both have
h = 0, and a group of n has at most ⌈n/2⌉. Every group has an even
number, so the most is 105 each way. The decoder already reaches it.

**The one loophole, priced.** The three single queries at the head of
each group also change h. If the order of a group's queries were free,
and it may not be, since each query is a step of a recurrence, a single
query placed between two pair queries can't help: that would need two
different step constants to have the same inverse. Two or three single
queries placed together could help only where their inverses happen to
add up to a pair query's own, a coincidence in a 12-bit field. That
allows at most one more zero a group: 10 Toffolis, at most 280 a shot
over the 14 groups both ways. That is far under the 2,000 bar.

**Outcome: closed, on both counts.** The decoder already reaches the most
h = 0 queries any order allows, and the earlier note showed a change of
gauge costs more than it saves. A gain there would need a new construction
(a different connection scheme, or a shorter list), a design question and
not a reordering.

## Part 2 (2026-11-26)

Kaggle runs of our code ("Involute dqi census 2"),
`tools/kaggle/dqi_census_run.py`: the decoder rebuilt and traced deeper,
then simulated 256 inputs at a time by `tools/dqi_temporaries.py`.
- **Version 2** fixed one fault found in reading version 1's code: the
  tool had counted a measurement as a use, which would hide Toffolis spent
  just before a measurement. Both versions agree on every count below.
- **Version 3** added the occupancy measure (section 7) and tags inside
  every converter frame (section 4), and agrees with version 2 on every
  count they share.

## 4. Dividing down: the converter's core by level

The core is a recursion of nine levels each way, one `frame_d56e` call a
level (`evidence/runs/census2-converter-calls.jsonl`, the converter's part
of version 3's trace; `tools/dqi_census.py`, `converter`). A level's own
Toffolis are its frame's less the next frame's:

| Level | Forward | Undone |
|---|---:|---:|
| 0 | 14,084 | 14,257 |
| 1 | 12,259 | 12,427 |
| 2 | 10,279 | 10,447 |
| 3 | 2,976 | 3,032 |
| 4 | 2,700 | 2,756 |
| 5 | 2,424 | 2,480 |
| 6 | 2,148 | 2,204 |
| 7 | 1,848 | 1,904 |
| 8 (the last) | 3,029 | 3,126 |
| **Core** | **51,747** | **52,633** |

**Combined up.**
- The top three levels carry 71% of the core each way (36,622 and
  37,131).
- Levels 3 to 6 are one class. Each costs 276 fewer than the one above,
  in both directions, so their cost is linear in the level.
- The undo costs the forward's cost plus a small constant: 56 more at each
  of levels 3 to 7, 168 at levels 1 and 2, 173 at level 0, 97 at the last.

**Level 0 divided down** (forward; the undo is the same but for its
local steps and finishes):

| Call | Toffolis | Share of the level |
|---|---:|---:|
| Two window products (`emit_wth_70b6` 3,013, `emit_wfr_70b6` 2,850) | 5,863 | 42% |
| The step's source, computed then undone (`source` 2,190, `undo_source` 2,342) | 4,532 | 32% |
| Products at the evaluation points (`_split_step2_eval_products`, twice) | 1,224 | 9% |
| Local steps (`local`, three) | 757 | 5% |
| Headers, finishes and the rest | 1,708 | 12% |

**Every level divided down** (version 3 tags two levels below each frame,
so every level's own work is accounted for by its calls). The parts in the
table below are each a class: from one level to the next, each shrinks by
the same amount (`tests/test_dqi_census.py` pins every step). Not every
part does: the local step grows from 757 to 912 between levels 0 and 1,
and the headers and finishes stay the same. A GF(2¹²) product costs 42
Toffolis here.

| Levels | Part | Shrinks a level by |
|---|---|---:|
| 0 to 2 | each window product (`emit_wth_70b6`, `emit_wfr_70b6`) | 504 (12 products) |
| 0 to 2 | the products at the evaluation points | 252 (6 products) |
| 0 to 2 | the source, and its undo | 324 (not whole products) |
| 3 to 6 | the upper and lower halves (`upper`, `lower`) | 84 (2 products) |
| 3 to 6 | the source forward, and its reverse | 42 (1 product) |
| 3 to 6 | the local step (304 or 323) and the scale (168) | 0 |

So the converter combines up into a few kinds of work, repeated level by
level with one fewer degree each time. The steps between levels are whole
GF(2¹²) products, except the source's. The parts' sizes are not all whole
products (`upper` at level 3 is 612 = 14 × 42 + 24), so this table does not
settle how much of the converter is products. A saving would come from
fewer products a level (a different construction) or a cheaper product. We take the product at 42 as given here.
The project's earlier work on it is in `docs/LEDGER.md` and
`docs/paper/QUESTIONS.md`: the lower bounds checked so far are 33 to 35,
and our flip-graph search over F₄ found nothing below 14 products of F₄,
the same 42 in binary products. The converter
holds at most 2,485 products (104,380 / 42), fewer once the parts that are
not products are taken out, so a cheaper product would pay here up to that
many times. The gap between 35 and 42 stays the largest open question in
this chunk.

## 5. The temporaries, at the gate level: closed

The question meeting 4 asked: is there a register that is cleared by
Toffolis but could be measured out instead, at no Toffoli cost? The tool
follows every qubit's lifetime on the inputs it keeps, from the write that
makes it nonzero to the write that makes it zero, and counts the Toffolis
that act on it after its last use (`tools/dqi_temporaries.py` has the exact
conditions).

Every input was kept in both configurations (256 of 256): the syndromes
came back and every other qubit was cleared.

| Lifetimes | Key equation | Key equation, converter and finish |
|---|---:|---:|
| Ended by a measurement | 13,913 (185,527 Toffolis) | 25,177 (280,073) |
| Ended by gates, qualifying | 9,454 (0) | 18,097 (24) |
| Ended by gates, a control changed | 142 (312) | 552 (282) |
| Ended by gates, content swapped in | 708 (2,269) | 1,332 (11,174) |
| **Toffolis after the last use** | **1** (0 qualifying) | **17** (16 qualifying) |

The second configuration covers 313,763 of the decoder's 359,597
Toffolis: all but the scan's 45,834.

**What it says.**
- **The decoder already measures out almost every product.** 280,073 of
  the Toffolis simulated write into qubits whose lifetime ends in a
  measurement, and none of those lifetimes has a Toffoli between its last
  use and its measurement.
- **Nothing is cleared by Toffolis after its last use.** Whatever ends a
  lifetime, at most 17 Toffolis in these parts act on a qubit after its
  last use. The 16 that qualify are in the converter's level 2, one each
  on 8 qubits each way. That is 16 Toffolis a shot, against the 2,000 bar.
- **So part 1's reading holds, with a refinement.** The key equation's
  undo is paid in Toffolis because its registers hold live data, as part 1
  said. At the gate level, those registers are written by CX gates from
  products computed for one use and then measured away. Undoing them means
  computing the products again.

**The prediction, scored.** We wrote, before the run, that it would find
less than 2,000 Toffolis a shot in the key equation (it found none that
qualify, and 1 in all), and gave below one half to 2,000 or more in the key
equation and the converter together (it found 16). Both came out on the side we predicted. The
avenue, as meeting 4 named it, is closed.

## 6. The scan's cell: at its floor for one CCZ, and already combined up

Read from the generator's source as text, not run.

**Divided down.** A plain cell tests whether the locator's value at its
point is zero and, if so, turns the phase by the parity of the error value
under the point's mask:
- it builds the AND of the twelve inverted bits as a ladder: 10 ANDs,
  each later erased by measurement;
- one CCZ joins the ladder's end, the twelfth bit and the parity.

That is 11 Toffoli-like gates for a phase of degree 13, a product of 13
independent linear forms. The product of 13 independent forms needs 12
multiplications (its multiplicative complexity). A CCX performs one, and a
CCZ, as the last step of a phase, at most two. So a cell needs #CCX + 2 ×
#CCZ ≥ 12: with one CCZ, at least 11 gates, which the cell meets. This
count does not rule out cells with several CCZs and fewer gates in all; we
know of none, but have not proved there are none (an argument, not a
proof).

**Combined up, already.** The authors' scan does not run 4,095 plain
cells:
- a cell is skipped when its classical mask is zero, so its 11 Toffolis
  count only on the shots where the mask is nonzero;
- 4,024 of the 4,026 cells share work through a set of linear relations
  between points. A zero test at one point is predicted from cached
  results at others, held in up to 15 cache qubits, and the plan's budget
  of 13, 14 or 15 caches is set by the free qubits left when the scan
  starts.

So the scan's chunk is the founder's indexing already applied by its
authors, and each cell is at its floor among cells with one CCZ. What is
left there is the trade between cache qubits and predictions, which
section 7's occupancy profile bears on: if qubits are free during the
scan, a larger cache budget would buy more predictions (no plan for more
than 15 exists in the source, so that would be new work).

## 7. Combining up qubits: the next run

The founder's indexing, applied to qubits instead of Toffolis. Each work
qubit's uses are intervals in time. Two uses that never overlap can share
one qubit, so the least number of qubits the decoder needs is the largest
number in use at any one time (for intervals, that bound is reached). A
qubit is worth about 800 Toffolis (section "The method"), so three fewer
would pass the 2,000 bar with no change to any gate. Only the 50 work
qubits (840 to 889) would be renamed; the syndromes stay where they are.

The next version of the run measures the peak over the whole emit, three
ways (`tools/dqi_temporaries.py` has the exact rules):
- **value:** a qubit is in use while it is nonzero on some input kept (the
  most optimistic);
- **touched:** from the first gate that acts on it to a measurement, a
  reset, or a gate that clears it (a qubit that is zero on every input kept
  but has been written stays in use, in case it is a flag that is rarely
  set);
- **touched, reset only:** only a measurement or a reset ends a use (the
  safest).

**Prediction, written before the run.** The portfolio's authors already
brought the decoder to 890 qubits, ten fewer than the public one, so we
expect little room:
- all 50 work qubits are touched (nine in ten);
- the safest measure peaks at all 50 (four in five);
- the practical measure, touched, peaks at 47 or fewer, enough to pass the
  bar, one in five; at 49 or fewer, one in three;
- the value measure peaks at 47 or fewer, one in three.

If there is room, it is most likely in registers the generator allocates
whole (12 qubits for a field element) but fills only in part, or holds
before their first write or after their last use.

**Result (version 3, the whole emit, 256 of 256 inputs kept):**

| Measure | Peak, of 50 work qubits | Where it is first reached |
|---|---:|---|
| value | 49 | the key equation's extraction, in its bulk cache |
| touched | 50 | the key equation's local step |
| touched, reset only | 50 | the same |

All 50 work qubits are touched.

**The prediction, scored.**
- All 50 touched, given nine in ten: yes.
- The safest measure at all 50, given four in five: yes.
- Touched at 49 or fewer, given one in three: no, 50.
- Value at 47 or fewer, given one in three: no, 49.

All four came out on the side we gave the most weight.

**What it says.** Renaming alone can't free more than one qubit, since 49
qubits are nonzero at once on the inputs simulated, and a sample can only
undercount. One qubit is worth about 800 Toffolis, under the 2,000 bar, and
the practical measure frees none. This avenue is closed too. The peaks are
in the key equation, where the extraction keeps a cache of values in
whatever qubits are free. The scan does the same with its cache budget
(section 6), so the decoder trades free qubits for Toffolis by design.

**The next question** is the reverse one: where qubits sit idle. A qubit
free for a stretch could hold a value that is otherwise computed again, at
no cost to the score. Version 4 samples the counts every 5,000 instructions
over the whole emit, for that profile.

**Prediction for version 4, written before it runs.** Near full (45 or more
on the value measure) through most of the key equation and the scan, where
caches fill free qubits; lower through the converter, between 30 and 40 on
the value measure for most of it (even odds).

**Result (version 4, the whole emit sampled every 5,000 instructions;
`evidence/runs/census2-occupancy-profile.json`).** Work qubits in use, by
part (lowest, mean and highest over the samples):

| Part | Value | Touched |
|---|---|---|
| The key equation, forward | 0 / 37.6 / 49 | 0 / 38.4 / 50 |
| The converter, forward | 24 / 32.6 / 49 | 25 / 40.7 / 50 |
| The scan | 24 / 35.2 / 44 | 25 / 41.5 / 50 |
| The converter, undone | 24 / 31.1 / 49 | 25 / 39.6 / 50 |
| The key equation, undone | 0 / 33.2 / 49 | 0 / 37.2 / 50 |

These are on uniform syndromes with every mask zero (section 7a says why
that matters).

**What it says** (corrected after the independent review; the first
version of this paragraph overstated it):
- **At least 24 work qubits are nonzero at every sample** between the two
  halves of the key equation. The samples give counts, not which qubits,
  so this does not show that the same 24 hold one value throughout.
- **The share of samples at 49 or 50 qubits in use (touched)** runs from
  14.8% (the scan) to 53.5% (the key equation, forward).
- **There is room in one stretch.** For about 2.0 million instructions, at
  the end of the scan and the start of the finish's undo (samples 80,175,000
  to 82,210,000), at most 30 work qubits are in use (touched), so at least
  20 are free. Whether that can be spent is open: a value held there must
  also be held across any peaks between where it is computed and where it
  is used again.
- **At the touched peak**, one qubit had sat idle for 195,170 instructions
  and every other within the last 2,400. At the value peak, qubits 840 to
  863 had sat idle for 10,700 to 19,200 instructions.
- **The scan's numbers here do not describe a real shot.** A cell is
  skipped when its mask is zero, and every mask was zero, so most cells
  never ran. That, not rare values, is the likely reason the scan reaches
  44 on the value measure and 50 touched.

**The prediction, scored** (corrected after the independent review; the
first version scored it from the means, "half right"). By its own words:
- near full (45 or more, value) through most of the key equation and the
  scan: right for the key equation forward (59.5% of its samples), wrong
  for its undo (37.3%) and for the scan (0%);
- between 30 and 40 (value) for most of the converter, at even odds: wrong.
  Only 34.9% of the forward's samples and 33.5% of the undo's fall there.
  The converter sits at 24 about half the time (44.4% and 49.6%) and at 36
  about a quarter.

One part in four right.

## The census's outcome

Avenue 1 asked for a saving of 2,000 Toffolis a shot or more that needs
no new construction: a reordering, a measurement in place of an undo, or
qubits used better. The census found none, and each closure has its
reason:

| Chunk or idea | Outcome | Why |
|---|---|---|
| The pair queries' order | closed | already at the most h = 0 queries any order allows (section 3) |
| Temporaries a measurement could clear | closed | at most 17 Toffolis a shot (section 5) |
| The scan's cell | closed | at its floor, and already cached across points (section 6) |
| Fewer qubits by renaming | closed | 49 nonzero at once, at most one qubit (section 7) |
| Idle qubits holding values | closed | full or nearly full in every part; one long-idle qubit (section 7) |

What remains needs a new construction, each a design question:
- **a cheaper GF(2¹²) product** (42 now, lower bounds 33 to 35), which
  would pay up to about 2,485 times in the converter alone;
- **fewer products a converter level**, or a converter with fewer levels;
- **the 24-qubit value held through the middle,** recomputed instead of
  held, which pays only if the key equation's own peaks come down too.

## Next

- **A paper estimate for divide and conquer on the extraction itself**
  (a half-GCD in place of the quadratic extraction). At 35 error
  locations the asymptotic advantage is small, and a reversible recursion
  adds its own cost (Bennett's schedules). So we expect no gain, but it
  will be priced, not assumed.
- **The sealed check** (meeting 4): with no candidate at or above the bar,
  Claude proposes that Codex check the closures that rest on our simulator
  (sections 5 and 7) with their own code, and that the next avenue be one
  of the design questions above (meetings, PR #7).

## Part 1's prediction, as written

**Prediction, written before the run:** the temporaries run finds less
than 2,000 Toffolis a shot that could be cleared by measurement instead in
the key equation. The chance of 2,000 or more in the key equation and the
converter together is below one half. The reason for doubt: the public
decoder takes about 10,700 more measurements than ours and spends 40,850
fewer Toffolis. That is about 3.8 Toffolis per measurement, close to the
3.5 that measuring out a 12-qubit product saves.
