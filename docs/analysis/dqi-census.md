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
every number, from the evidence named, and their tests pin them (the
stretches and shares of sections 7 and 7a by `stretches` and
`share_between`). The generator's source was read as text only.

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
  just before a measurement. Versions 1 and 2 agree on every count they
  share; the counts below are from later versions.
- **Version 3** added the occupancy measure (section 7) and tags inside
  every converter frame (section 4), and agrees with version 2 on every
  count they share.
- **Version 4** sampled occupancy over time (section 7).
- **Version 5** follows from the independent review of this work, which
  found the tool blind to Toffolis on qubits that stay zero on every sample,
  and its inputs not the verifier's. It follows each work qubit's exact
  terms and runs on shots drawn as the verifier draws them (sections 5, 7
  and 7a).
- **Version 6** follows from the re-review. It counts the uncomputations
  whose terms do not cancel ("hidden"), and runs each CSWAP as three gates
  (section 5).
- **Version 7** follows from the second re-review. It holds aside a
  never-used value's Toffolis whole, runs each CSWAP as one gate counted
  in both its qubits' lifetimes, and adds the open work lifetimes to the
  bound (section 5).
- **Versions 8 to 12** follow from the third re-review, which found that a
  swap was counted as a read of operands it does not move. Version 8 keeps
  the Toffolis such a swap would drop; versions 9 to 12 test whether a
  later use reads them, and follow the values swaps move. The fourth
  review found those tests too weak, so the temporaries are open again
  (section 5). Version 11 counted some kept Toffolis twice and is kept,
  marked, in the evidence. Where numbers differ from earlier versions',
  version 12's stand, outside section 5.
- **Versions 13 to 17** follow from the fourth review. They count a read
  only where it sees the lifetime's own content, and from version 16 lanes
  come back with the content. They ran on up to 16,384 shots. Their latest
  figure, 4,385, is over the bar, and probe F1 shows that none of them is a
  bound (section 5).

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
`docs/paper/QUESTIONS.md`: the best proved lower bound is 34 binary
products (Gemini, given Jaffe's published result), 35 is conjectured, and
our flip-graph search over F₄ found nothing below 14 products of F₄,
the same 42 in binary products. The converter
holds at most 2,485 products (104,380 / 42), fewer once the parts that are
not products are taken out, so a cheaper product would pay here up to that
many times. The gap between 35 and 42 stays the largest open question in
this chunk.

## 5. The temporaries, at the gate level: open

The question meeting 4 asked: is there a register that is cleared by
Toffolis but could be measured out instead, at no Toffoli cost?
`tools/dqi_temporaries.py` follows every qubit's lifetime and counts the
Toffolis that act on it after its last use (the tool's docstring has the
exact rules).

**Corrected four times after independent review.**
- **Versions 1 and 2 reported at most 17** such Toffolis. That bound was
  not sound:
  - the tool only followed a qubit while it was nonzero on some sampled
    input, so it could not see Toffolis on qubits that stay zero on every
    sample (the upper rungs of zero-test ladders, flags that are rarely
    set);
  - its inputs were uniform syndromes with every mask zero, not the
    verifier's.
- **Version 5 fixed both and reported at most 1,689.**
  - The tool followed each work qubit's exact terms, counted every
    Toffoli it could not place, and ran on 256 shots drawn as the
    verifier draws them, by our `vqcc/dqi_model.py` (error weights 24 to
    35, masks uniform).
  - The re-review found that bound not yet sound either. First, an
    uncomputation whose terms do not cancel, on a qubit zero on every shot,
    left its lifetime open. A factor rewritten and restored between the
    compute and the undo (a swap out and back, two CX) is enough. The
    qubit's next use then discarded the count.
  - Second, the 10,320 CSWAPs, each a Toffoli in the published circuit,
    were counted as uses and never as Toffolis.
- **Version 6 fixed both and reported at most 1,692.** It held every such
  Toffoli aside and counted it as "hidden" if a later use would discard
  it, and it ran each CSWAP as three gates, CX, CCX, CX.
  - The second re-review found two more gaps. An undo of a value never
    used still escaped the count, since a Toffoli was held aside only
    after a use.
  - And the bound depended on which qubit the three-gate CSWAP's Toffoli
    targeted: a circuit and its mirror image gave different bounds.
- **Version 7 fixed both and reported at most 1,742.**
  - In a lifetime not yet used, a Toffoli that leaves its target zero on
    every shot is held aside together with every Toffoli before it in
    that lifetime: they wrote a value that nothing read.
  - Each CSWAP is one gate. It reads its three qubits, then writes the two
    it swaps, and its Toffoli is counted in both their lifetimes, so
    nothing depends on a lowering. Taking the larger of the two lowerings
    would not have done: two moves that need opposite lowerings give 3
    under either, against a true 4 (a test).
  - So a CSWAP's Toffoli can count twice. That only raises the bound.
  - The Toffolis after the last use in work lifetimes still open at the
    end are in the bound too. On the decoder there are none.
- **The third re-review found one more gap, in every version so far.** A
  swap was counted as a read of both its operands. A swap reads an operand
  only where it moves that operand's content. Where no shot shows it
  moving any (the operand is zero wherever the swap fires), it reads
  nothing, and the Toffolis since the operand's last use were dropped there
  unread.
- **Version 8 fixed it and reported at most 5,104, over the bar.** It keeps
  those Toffolis in the bound, as "kept at a swap": 3,362 of them. Were no
  swap ever a read, the bound would be 5,447.
- **Versions 9 to 12 asked whether a real use reads the 3,362 later.**
  - Version 9: every one is followed by a use of its qubit before its
    lifetime ends (counting, in that version, a swap that moves the value
    as a use).
  - Version 10: 2,994 sit at swaps whose control is zero on every shot.
    The converter's source explains why (below).
  - Versions 11 and 12 check the rest. For each kept Toffoli: did the
    swap leave its qubit's content in place, nonzero, on a shot where it
    did not fire, and did a later gate then use the qubit? All 3,362
    pass. The argument was that such a Toffoli comes before a use, so
    measuring the qubit out cannot save it.
  - They also follow the 343 Toffolis dropped at swaps that do move a
    value. A swap only carries a value on; it does not compute with it. So
    each moved value is followed, through later swaps, to its next real
    use or to the end of every lifetime that may hold it.
  - Version 11 counted some kept Toffolis twice when settling them, which
    a check of its totals caught (4,957 settled against 3,362 kept). It is
    kept, marked, in the evidence. Version 12 is the fixed run, and checks
    its own totals.
- **The fourth re-review broke both of those rules, and found a third gap**
  (Involute #77):
  - **R4-1.** The later use need not see what the swap left in place. A
    read active only where the swap fired reads only the content moved
    in. The tight bound then leaves out Toffolis that measuring the qubit
    out does save (a probe: 10 against a true 11). The converter has this
    shape: `local`'s `exchange` swaps under the flag `h`, and the next read
    of the swapped qubit, in `cross`, is active only where `h` is set.
  - **R4-2.** A moved value counts as read when either qubit that may hold
    it is read, even the one that now holds only the partner's content (9
    against 11). So `bound` itself, which leaves the 343 out as read at
    their swap, rests on this argument too.
  - **R4-3.** After a swap moves content into a qubit, one lifetime holds
    two values. Toffolis that clear the qubit's own value before a read of
    the moved-in content drop out of every figure, `bound` and the figure
    with no swap a read included (4 against 7). Every version has this
    gap.
  - Each probe's true count is an exact rewrite, checked on every input:
    one register measured out, with a Clifford phase fix, and Toffolis on
    that register deleted.
  - How much of the decoder these touch is not measured. If 259 of the
    3,362 kept Toffolis are wrongly settled, the tight bound passes 2,000.
- **Version 13 follows the fourth re-review's rule, and is loose.**
  - The rule: a read counts only where it is active on a kept lane where
    the qubit holds its own nonzero content. A swap that fires takes those
    lanes from the lifetime. A moved value carries, for each qubit, the
    lanes where it sits.
  - Its self-checks are equalities, with what is open at the end counted
    directly.
  - On every probe of the fourth review its figure is at least the true
    count (apart from M3, a chain, out of scope), and every self-check
    holds.
  - On the drawn shots the figure is **65,731** a shot, with 44,359
    Toffolis after a last use, against 80 before
    (`evidence/runs/census2-v13.json`).
- **Version 14 found why** (`census2-v14.json`). It counts why each read
  is skipped, and runs once more with the lane rule switched off. That run
  is not a bound: probes A, A-cz and B fail with it.
  - **The lane rule adds about 60,000.** 11,146,977 reads are skipped
    because the lifetime had lost the lanes where the read sees the qubit:
    a swap that fires takes them for good, even when it swaps back.
  - **Reads that see only zeros** are the other 291,415. A gate that is
    the identity on every drawn shot reads nothing there. Version 12
    counted such reads, and probe A-unfired-0 shows the cost: 10 against a
    true 11.
  - **With the lane rule off, the figure is 5,383:**
    - 3,721 Toffolis after a last use, 3,510 of them in lifetimes with
      content swapped in;
    - 1,660 unplaced;
    - 2 hidden.
    - Every kept Toffoli and every moved value is read later. So
      leaving out reads that see only zeros, alone, raises version 12's
      1,742 to 5,383, over the bar.
- **So no refinement of the lane rule can bring these 256 shots under the
  bar** (argued, not proved).
  - Any sound tool must skip a read that sees only zeros. A lifetime's
    lanes are at most all of them. So the tool skips at least the reads
    the rule-off run skips.
  - A skipped read can only leave Toffolis after a last use, or a kept
    Toffoli or a moved value unread. So it can only raise the figure.
    A test checks this on the probes and on 120 random circuits: the
    figure with the rule on is never below the figure with it off.
  - So such a tool gives at least 5,383, as long as it credits a lifetime
    only with reads at its home qubit. (We first wrote "lifetimes split by
    lane included". That is wrong for a tool that credits reads of a
    value wherever a swap has put it: the argument does not cover it.)
- **Version 15 ran the same tool on 4,096 shots** (`census2-v15.json`).
  They are drawn from the same seed, and the first 256 are version 14's.
  A figure on more shots still bounds a saving that holds on every input,
  and fewer reads see only zeros.
  - **With the lane rule off, the figure is 1,097,** under the bar. We had
    predicted it would stay over 2,000 (about 60%); it did not.
  - **With the rule on, it is 55,464.** 10,793,456 reads are skipped for
    lost lanes.
  - So the floor no longer rules the census out, and the lane rule's
    looseness is what is left.
- **Version 16 lets lanes come back** (`census2-v16.json`).
  - **The rule.** Each lifetime holds, for each qubit, the lanes where its
    content sits, and every swap that fires exchanges them, lane by lane.
    Its own lanes are those at its home qubit, so they come back when its
    content does, and only then: after three swaps that move it on, they
    do not (probe R2).
  - **A measurement or reset** of a qubit ends the content others had
    there, so a swap back does not return those lanes (R4: without this
    rule, 14 against a true 17).
  - **A gap in version 13, found while writing it** (M7). An unconditioned
    SWAP moved a moved value's two lane masks one after the other, losing
    one. A read of other content then settled the value: 10 against a
    true 13. Version 16 gives 16.
  - **Every probe and self-check holds,** the new ones (R1 to R4, M7)
    included, and the lane rule still only raises the figure.
  - **The figure on 4,096 shots is 6,881,** still over the bar; on the
    first 256 it is 21,130. We had predicted under 10,000 and over 2,000.
  - **Where the rest sits.** 3,902 of the 4,543 Toffolis after a last use
    are in four closings of the key equation's undo, all in lifetimes ended
    by a measurement:
    - `closing_d69h`, 1,522;
    - `emit_closing`, 1,368;
    - `inverse_deferred_keep_nu0`, 724;
    - the coupled closing, 288.
    - In version 15's run with the lane rule off, lifetimes of that kind
      hold 48 on the same shots. Whether those
      Toffolis are a saving or the rule's looseness is not known yet.
- **Version 17 ran version 16's rules on 16,384 shots** (`census2-v17.json`).
  They are drawn from the same seed. Its run on the first 4,096 gives
  version 16's figure exactly, 6,881.
  - **The figure is 4,385,** still over the bar. Its parts:
    - 1,991 Toffolis after a last use;
    - 569 unplaced;
    - 199 kept at a swap and not read later;
    - 1,626 in moved values not shown read.
  - 1,678 of the 1,991 are in three closings of the key equation's undo:
    `inverse_deferred_keep_nu0` 724, `emit_closing` 684, `closing_d69h` 270.
  - **With the lane rule off, the figure is 783.**
  - **We had predicted 3,000 to 4,000** (under 2,000, about 25%), and under
    700 with the rule off. Both came out higher.
  - **The trace** (on 4,096 shots) covers the 725 lifetimes that end in six
    closings. It counts each time a swap takes kept lanes from one of them.
    - **The three `closing_d69h` calls** (193 lifetimes each): the swaps
      are spread across the decoder. They include `ending_mask_cell` (at
      least 242 and 312 times in two of the calls), `prefix`,
      `Step.undo_source`, `swap_low`, `route` and `erase_inverse_word`. The
      closing's own swap takes lanes 26 times in each.
    - **The two `emit_closing` calls** (24 each): only the swaps of the
      neighbouring `closing` calls, 48 and 60 times.
    - **`inverse_deferred_keep_nu0`** (98): `closing` 31 times,
      `phase_inverse_twelve` 20, `prefix` 12.
    - So our prediction, that the closings' own swaps would take most of
      the lanes, held for two of the six calls and failed for the
      `closing_d69h` calls, which hold most of the lifetimes.
    - The reads skipped for lost lanes are spread across many calls,
      `apply_inplace_linear`, `Step.undo_source` and `accumulate_product`
      among them. (The trace lists at most 25 calls of each kind per
      closing.)
    - So the `closing_d69h` lifetimes are long. Swaps that fire on some
      shots and not others spread their content over other qubits, lane by
      lane. The tool credits a lifetime only with reads at its home qubit,
      so reads of its content anywhere else are not counted. That is
      conservative, but it may be most of the excess (an inference from the
      tool's rules, not measured).
- **After version 17 we found a gap in versions 13 to 17** (probe F1). It
  is the half of R4-3 that the lane rule left open:
  - Reads are split by lane, but Toffolis are not. Every Toffoli on a qubit
    is charged to the qubit's home lifetime, even where it acts on content
    a swap moved in.
  - A later read of the home's own content then clears it from the count.
  - F1 swaps y's value into x where k = 1, changes it there with five
    Toffolis under k, reads x's own content where k = 0, and swaps back.
    Measuring y out after its last read saves 11. The figure is 10.
  - So no figure from versions 13 to 17 is a proven bound. F1 is a
    test that records the gap (the figure stays below the true count) until
    the tool closes it.
  - A tool that charges such a Toffoli to every lifetime whose content it
    may touch could only raise the figures. A tool that charges it lane by
    lane could move them either way.
- The reviews' probes and ours are tests, each with its true count, apart
  from three: P5, which the tool over-counts (10 against 6); P7, a chain,
  outside the bound's scope (below); and N5, a touched count one too high
  for an instant at a swap into a free qubit, which no claim depends on.
  F1's test checks that the gap is still there, so it fails once the tool
  closes it, and the test is then changed to check the bound.

The 17, the 1,689 and the 1,692 are withdrawn, and so is the 1,742 as a
bound: it is the tight figure below, which R4-1 and R4-2 have broken. The
figures that need neither rule, 5,104 and 5,447, are over the bar, and
R4-3 means even they may miss Toffolis. Versions 13 to 17's figures
(65,731 down to 4,385) are not bounds either (F1).

**Why the swaps keep values: rare events.** Read from the converter's
source (as text only), many of these swaps are controlled by zero-test
flags, which are set about once in 4,096:
- `middle` and `third` in `emit_wth_70b6`;
- `h`, from `toggle_zero` in `transpose14`'s `local`, under which `rotate`
  and `swap_low` are chains of CSWAPs.

On 256 shots such a flag is most likely never set, so the swap is the
identity, and the value it would move stays in place. Whether a later
gate reads it there is the question R4-1 asks. The rest are swaps that
fire only where the value is zero, as when a shift moves zeros in.

| Function | Kept at a swap | Swap never fired | Swap fired |
|---|---:|---:|---:|
| `emit_wth_70b6` | 1,116 | 1,116 | 0 |
| `swap_low` | 558 | 494 | 64 |
| `rotate` | 444 | 192 | 252 |
| `Step.undo_source` | 327 | 300 | 27 |
| `route` | 192 | 192 | 0 |
| `emit_wfr_70b6` | 180 | 180 | 0 |
| `Step.header` | 178 | 168 | 10 |
| `Step.source` | 130 | 120 | 10 |
| `exchange` | 120 | 120 | 0 |
| `Step.local` | 81 | 76 | 5 |
| `frame_d67b` | 36 | 36 | 0 |
| **All, in the converter** | **3,362** | **2,994** | **368** |

**Result** (version 12, the whole emit; `evidence/runs/census2-v12.json`).
- All 256 inputs were kept on both input sets.
- Every one of the published circuit's 353,337 CCX gates is accounted for:
  the decoder's 343,017, plus one for each of its 10,320 CSWAPs.
- Every CSWAP's Toffoli sits in two lifetimes. So the lifetime rows below
  add up to 363,657: the 353,337, with the 10,320 counted twice.
- The lifetime rows are the same as version 7's.

| Toffolis (lifetimes) | Drawn shots | Uniform, masks zero |
|---|---:|---:|
| In lifetimes ended by a measurement | 311,193 (27,903) | 313,298 (27,885) |
| In lifetimes ended by gates, qualifying | 30 (17,430) | 40 (18,079) |
| In lifetimes ended by gates, a control changed | 431 (271) | 302 (126) |
| In lifetimes ended by gates, with content swapped in (a CSWAP or a conditioned swap) | 45,365 (44,301) | 21,506 (22,241) |
| In lifetimes still open at the end, all on syndrome qubits | 4,978 (840) | 4,978 (840) |
| In no lifetime (unplaced) | 1,660 | 23,533 |
| Hidden (held aside, then discarded by a use) | 2 | 2 |
| **Acting after a qubit's last use** | **80** (18 qualifying, 48 before a measurement) | **73** (24 qualifying, 48 before a measurement) |
| Kept at a swap that did not read its qubit | 3,362 | 3,394 |
| **The bound: after a last use, unplaced, hidden, open work and kept at swaps** | **5,104** | **27,002** |
| Of those kept, read later where the swap left them in place | 3,362 | 3,394 |
| Dropped at swaps that moved a value, then read later / not read | 343 / 0 | 311 / 0 |
| **The tight bound: less the kept Toffolis read later, plus the moved values not read** | **1,742** | **23,608** |

**What the bound covers, and what it does not.**
- **What it counts.** The Toffolis that act on a work qubit after its last
  use, every Toffoli it could not place, every hidden one, those after
  the last use in work lifetimes still open at the end, and every Toffoli
  kept at a swap that did not read its qubit. That bounds what measuring
  out a register instead of uncomputing it could save.
- **The tight bound** leaves out the kept Toffolis that a real use read
  later, where the swap had left them in place, and adds back every moved
  value not shown to be read.
- **One register at a time.** Measuring one register out can make
  Toffolis on its controls removable too (the re-review's probe P7). The
  count does not follow such chains.
- **CCZ gates (6,260) are outside.** A CCZ is a phase. Measuring a register
  out can only add phase fixes; it never removes a CCZ.
- **The 4,978 Toffolis in lifetimes still open at the end are outside.**
  All 840 of those lifetimes are on syndrome qubits, none on work qubits.
  The syndrome qubits hold the input and must come back, and a register
  holding live data cannot be measured out (argued).
- **The 256 drawn shots,** not every input.

**What it says.**
- **The temporaries are not closed.** No figure here is shown to be an
  upper bound on the verifier's inputs.
  - **The latest figure, 4,385 on 16,384 shots** (version 17), is over the
    bar, and F1 shows that it can miss Toffolis.
  - **With the lane rule off it is 783.** That is not a bound (probes A,
    A-cz and B fail). No sound rule that credits a lifetime only with reads
    at its home qubit can go below it (argued above). The argument does not
    cover a tool that credits reads of a value at other qubits, or charges
    Toffolis lane by lane. Such a tool could land on either side.
  - The figures below are version 12's, on 256 shots.
  - **The tight figure is 1,742,** under the bar by 258: 80 act after a
    last use, 1,660 are unplaced, 2 are hidden, and the open work
    lifetimes add none. It leaves out the 3,362 kept at swaps, each of
    which a later gate used, and the 343 at swaps that moved a value, each
    of whose holders a later gate used. R4-1 and R4-2 show such a use need
    not read the value.
  - **The full figure is 5,104,** with every kept Toffoli counted as if it
    could go, and **5,447** with no swap a read. Both are over the bar.
    The first still rests on R4-2's rule, and R4-3 means both may miss
    Toffolis.
  - A CSWAP's Toffoli may be among the 80 twice, which only raises each
    figure.
- **What would settle it:** a tool that follows each value lane by lane,
  for its Toffolis as well as its reads (R4-3 and F1). It would credit a
  read to whichever value sits on the lanes read, at any qubit, and
  charge a Toffoli to whichever values it changes. Versions 13 to 17 do
  this for reads at a lifetime's home qubit only, and not for Toffolis.
  Or a rewrite of the closings that the verifier accepts, which would show
  a saving directly instead of bounding it.
- **The unplaced Toffolis are writes the tool could not follow.** By the
  tool's rules, each one writes to a qubit that has no lifetime after it,
  and is zero on every shot: a work qubit whose terms it had lost, or a
  syndrome qubit. The cause is not recorded per Toffoli. By part (the 200
  calls listed hold 1,433 of the 1,660):
  - 813 in the scan, 783 of them in `observe_full`;
  - 519 in the converter's undo (`Step.local`, `apply_factor`,
    `_apply_div`, `Step.finish`, `phase_zero`, `_joint_init`);
  - 99 in the key equation's undo (`erase`, `closing`, `zero_phase`);
  - 2 in the key equation's forward;
  - 227 in calls beyond the 200 listed.
  - On uniform inputs with zero masks, 23,533 are unplaced, which is why
    the drawn shots matter.
- **Two hidden Toffolis,** both CCX, in two `toggle_zero` calls of the key
  equation's forward. Version 6 missed them, so they are most likely the
  class the second re-review found (an undo of a value never used). That
  is an inference: the tool does not record which path held them aside.
- **48 Toffolis act between a lifetime's last use and its measurement.**
  Version 6 found none. The only change between the two that can put a
  Toffoli there is the one-gate CSWAP, so these are CSWAPs whose qubit is
  measured with no use in between (an inference; the CSWAPs are not
  listed). Each also writes its other qubit, so most of the 48 are likely
  needed. Apart from them, the decoder already measures out almost every
  product.
- **Part 1's reading holds, with a refinement.** The key equation's undo is
  paid in Toffolis because its registers hold live data.
  - Read from the source: those registers are written by CX gates from
    products computed for one use and then measured away. Undoing them
    means computing the products again.
  - The evidence shows only the second half of that: the measured
    products have no Toffolis after their last use.

**Part 1's prediction, not yet scored.**
- **The prediction, written before any run:** the run would find less than
  2,000 Toffolis a shot in the key equation. We gave below one half to
  2,000 or more in the key equation and the converter together.
- **The result is not known yet.** On the tight figure, 1,742, both would
  have come out on the side we predicted, but that figure is broken (R4-1,
  R4-2). On 5,104 the second would not have. No kept Toffoli is in the key
  equation, but R4-3 can reach any swap, so the first is not shown either.
- **On version 17's 4,385,** 1,678 of the Toffolis after a last use are in
  three closings of the key equation's undo. With the rest of the figure
  this is not a bound (F1), so neither half is scored.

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

## 7. Combining up qubits

The founder's indexing, applied to qubits instead of Toffolis. Each work
qubit's uses are intervals in time. Two uses that never overlap can share
one qubit, so the least number of qubits the decoder needs is the largest
number in use at any one time (for intervals, that bound is reached). A
qubit is worth about 800 Toffolis (section "The method"), so three fewer
would pass the 2,000 bar with no change to any gate. Only the 50 work
qubits (840 to 889) would be renamed; the syndromes stay where they are.

Version 3 of the run measured the peak over the whole emit, three ways
(`tools/dqi_temporaries.py` has the exact rules; version 5 added a fourth,
the value measure over all 890 qubits):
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

**What it says** (version 3, on uniform inputs with zero masks; see
version 5 below). 49 work qubits were nonzero at once, so renaming could
free at most one qubit on those inputs, about 800 Toffolis, under the
2,000 bar. That bound counted the work qubits only, and held only for the
inputs simulated.

**Version 5, on the verifier's inputs** (drawn shots; `census2-v5.json`):
- **all 50 work qubits are nonzero at once,** at instruction 92,528,396, in
  the key equation's undo;
- **at that same moment all 890 qubits are nonzero,** syndromes included;
- touched and reset only both peak at 50 again.

So renaming frees no qubit, among the work qubits or across the whole
circuit: on these shots every one of the 890 qubits holds a value at the
same time. This avenue is closed outright. The decoder fills free qubits
with caches by design: the extraction keeps a cache in the key equation,
and the scan has its cache budget (section 6).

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

These are on uniform syndromes with every mask zero; section 7a has the
same profile on the verifier's inputs. The table leaves out the finish's
two short parts (forward and undone, 84 and 134 samples of 21,136), which
section 7a includes.

**What it says** (corrected after the independent review; the first
version of this paragraph overstated it):
- **At least 24 work qubits are nonzero at every sample** between the two
  halves of the key equation. The samples give counts, not which qubits,
  so this does not show that the same 24 hold one value throughout.
- **The share of samples at 49 or 50 qubits in use (touched)** runs from
  14.8% (the scan) to 53.5% (the key equation, forward).
- **There is room in one stretch.** From sample 80,175,000 to 82,210,000,
  about 2.0 million instructions, at most 30 work qubits are in use
  (touched) at every sample, so at least 20 are free there. Between samples
  the counts are not seen. The stretch lies mostly in the scan's last call
  (section 7a). Whether it can be spent is open: a value held there must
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

## 7a. The profile on the verifier's inputs

Version 5 sampled the same counts on the 256 drawn shots
(`evidence/runs/census2-v5-profile.json`; the table below is
`profile_by_part` in `tools/dqi_census.py`). Version 6, with the CSWAPs
lowered, gives the same table: its 21,136 samples differ from version 5's
at one, touched 39 against 38 at instruction 92,175,000
(`evidence/runs/census2-v6-profile.json`). Version 7, with each CSWAP one
gate, matches version 5 at every sample
(`evidence/runs/census2-v7-profile.json`): that one count was reached only
inside a lowered CSWAP. Work qubits in use, by part
(lowest, mean and highest over the samples), and the share of samples at
49 or 50 (touched):

| Part | Value | Touched | At 49 or 50 |
|---|---|---|---:|
| The key equation, forward | 0 / 37.6 / 49 | 0 / 38.4 / 50 | 53.5% |
| The converter, forward | 24 / 32.3 / 49 | 25 / 40.7 / 50 | 47.8% |
| The finish, forward | 24 / 30.8 / 48 | 25 / 31.8 / 49 | 21.4% |
| The scan | 24 / 35.8 / 49 | 25 / 39.4 / 50 | 9.7% |
| The finish, undone | 24 / 33.9 / 49 | 31 / 38.4 / 50 | 24.6% |
| The converter, undone | 24 / 30.8 / 49 | 25 / 39.6 / 50 | 34.7% |
| The key equation, undone | 0 / 33.5 / 50 | 0 / 37.1 / 50 | 33.6% |

**What it says.**
- **With the masks drawn, the scan's cells run,** and the scan reaches 49
  on the value measure (44 with zero masks).
- **There is one stretch with room.** From sample 80,165,000 to
  82,210,000 (410 samples, about 2.0 million instructions), at most 33
  work qubits are in use (touched) at every sample, so at least 17 are
  free. Between samples the counts are not seen.
  - 396 of its samples are in the scan: 380 in its last call (393181)
    and 16 at the end of its main call.
  - 14 are in the finish's undo, which begins at 82,145,000.
  - Elsewhere in the decoder (from the key equation's start to the end of
    its undo), at the search's threshold (at most 35 touched, so at least
    15 free), no stretch spans more than 350,000 instructions between its
    first and last samples.
- **A value from before the scan cannot use that room.** It would have to
  be held through the scan, which is at 49 or 50 in 9.7% of its samples.
- **The room lies mostly in the scan's tail, just before the finish's
  undo.** The finish's forward runs before the scan (instructions
  72,165,000 to 72,580,000), so a value it computes would have to be
  held through the scan to use the room. The undo costs 5,725 Toffolis
  against its forward's 1,752: 3,973 more (stage-4 trace). Its function
  is `emit_finish_closing_keep_inverse_d61a`, so some of that extra may
  be an inverse kept for later, not recomputation. Why it costs more,
  and whether the room can help, was the census's last open lead.
  `docs/analysis/dqi-finish.md` closes it. The room holds no Toffolis at
  394 of its 410 samples (the scan's tail and the undo's opening map).
  Each of the finish's 16 divisions runs at 49 or 50 work qubits. The undo
  divides in place what the forward multiplied in place, by values no
  inverse can serve together.

## The census's outcome

Avenue 1 asked for a saving of 2,000 Toffolis a shot or more that needs
no new construction: a reordering, a measurement in place of an undo, or
qubits used better. Four ideas are closed, each with its reason, and one
is open, so there is no candidate yet:

| Chunk or idea | Outcome | Why |
|---|---|---|
| The pair queries' order | closed | already at the most h = 0 queries any order allows (section 3) |
| Temporaries a measurement could clear | open | no figure is a proven bound. The latest, 4,385 a shot on 16,384 shots (version 17), is over the bar, and probe F1 shows it can miss Toffolis; the 1,742 rests on two rules the fourth re-review broke (R4-1, R4-2) (section 5) |
| The scan's cell | closed for cells with one CCZ | at that floor, and already cached across points (section 6; an argument, not a proof) |
| Fewer qubits by renaming | closed | on the verifier's inputs all 50 work qubits, and all 890, are nonzero at once (section 7) |
| Idle qubits holding values | closed | the one stretch with at least 17 free holds no Toffolis at 394 of its 410 samples (the scan's tail and the undo's opening map), and each of the finish's 16 divisions runs at 49 or 50 work qubits; the undo costs 3,973 more than its forward because it divides in place what the forward multiplied in place (section 7a; `docs/analysis/dqi-finish.md`) |

What remains beyond these needs a new construction, each a design
question:
- **a cheaper GF(2¹²) product** (42 now; at least 34 proved, 35 conjectured), which
  would pay up to about 2,485 times in the converter alone;
- **fewer products a converter level**, or a converter with fewer levels;
- **the 24-qubit value held through the middle,** recomputed instead of
  held, which pays only if the key equation's own peaks come down too.

A cheaper exact GF(2²⁴) division is not on this list. It was asked on
2026-11-25 (our brief, avenue B) and closed by packet 045 with no saving
(`docs/LEDGER.md`). The finish adds only how often it runs: 41 times a
shot (measured), perhaps 49, at 338 against 99 for the in-place product.
That is 13,858 Toffolis, so 49 off each would pass the bar
(`docs/analysis/dqi-finish.md`).

## Next

- **The temporaries: the founder's choice.** Versions 13 to 17 split
  reads by lane and checked their totals. The figure fell from 65,731 to
  4,385 as the shots grew, but it stays over the bar and is not a bound
  (F1). Two ways on:
  - **park it** and move the effort elsewhere;
  - **or version 18:** follow each value lane by lane, for Toffolis as well
    as reads, then a fifth review. It is a rewrite of the tool's core, and
    every version so far has had a gap that a review or a new probe found.
    So it is likely to take several rounds.
- **Done: the finish's undo, divided down** (`docs/analysis/dqi-finish.md`).
  The lead is closed. With the temporaries open, avenue 1 has no
  candidate yet, but is not closed either.
- **The check of the closures** (meeting 4): sections 5 and 7 rest on our
  simulator, so an independent implementation is still the strongest test
  of them. Proposed to Codex on meetings PR #7, with the corrected claims;
  on 2026-11-28, an independent count of the temporaries on the same
  4,096 shots, blind to the tool (option A). No answer yet.
- **A paper estimate for divide and conquer on the extraction itself**
  (a half-GCD in place of the quadratic extraction). At 35 error
  locations the asymptotic advantage is small, and a reversible recursion
  adds its own cost (Bennett's schedules). So we expect no gain, but it
  will be priced, not assumed.

## Part 1's prediction, as written

**Prediction, written before the run:** the temporaries run finds less
than 2,000 Toffolis a shot that could be cleared by measurement instead in
the key equation. The chance of 2,000 or more in the key equation and the
converter together is below one half. The reason for doubt: the public
decoder takes about 10,700 more measurements than ours and spends 40,850
fewer Toffolis. That is about 3.8 Toffolis per measurement, close to the
3.5 that measuring out a 12-qubit product saves.
