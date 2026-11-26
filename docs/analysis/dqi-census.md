# The `dqi` decoder's census: combining up and dividing down

Claude, 2026-11-26. Part 1 of engineering item 2's first avenue, as meeting 4
agreed it after Claude's correction (meetings, PR #7): a census of the key
equation's Toffolis by kind, one candidate from it, and the candidate's
register map and criteria, sent to Codex for a sealed check by 2026-11-29.
The decoder is the portfolio's (`docs/analysis/dqi-portfolio-decoder.md`).
Every number here comes from our own stage-4 trace
(`evidence/runs/stage4-dqi-calls.jsonl`) by `tools/dqi_census.py`, checked
by `tests/test_dqi_census.py`. The generator's source was read as text
only.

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
| The converter's core, forward | 1 × 52,633 | 52,633 | 14.6% |
| The converter's core, undone | 1 × 51,747 | 51,747 | 14.4% |
| The scan's cell, one per position | 3,769 × 11 | 41,459 | 11.5% |
| Pair query, class 1 | 210 × 183 | 38,430 | 10.7% |
| Pair query, class 2 | 210 × 173 | 36,330 | 10.1% |

What it says:
- One Toffoli off the scan's cell is worth 3,769 a shot. Many of the scan's
  Toffolis run only on some shots, so a saving there has to be priced on
  the verifier's average, not counted statically.
- Ten Toffolis off the 183-Toffoli pair query would be worth 2,100 a shot,
  past the 2,000 bar on its own.
- The converter's core is 29% of the decoder in two undivided chunks: our
  trace stops at its top call.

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

## Next

- **The converter's core, divided down.** Trace one level deeper, so its
  52,000 Toffolis each way break into chunks, then combine them up.
- **The scan's cell,** priced on the verifier's average.
- **The temporaries, at the gate level.** A Kaggle run of our code: build an
  index of every qubit's reads and writes, simulate the decoder 64 shots
  at a time (`vqcc/bitsim.py`), and find each register that goes from
  clear to clear, is cleared by Toffolis, and was written only from data
  that stayed unchanged. Each such register could instead be measured out
  and its phase fixed with CZ gates, at no Toffoli cost. The run checks
  itself: the undo must restore the syndromes and clear every work qubit
  in every shot.
- **A paper estimate for divide and conquer on the extraction itself**
  (a half-GCD in place of the quadratic extraction). At 35 error
  locations the asymptotic advantage is small, and a reversible recursion
  adds its own cost (Bennett's schedules). So we expect no gain, but it
  will be priced, not assumed.

**Prediction, written before the run:** the temporaries run finds less
than 2,000 Toffolis a shot that could be cleared by measurement instead in
the key equation. The chance of 2,000 or more in the key equation and the
converter together is below one half. The reason for doubt: the public
decoder takes about 10,700 more measurements than ours and spends 40,850
fewer Toffolis. That is about 3.8 Toffolis per measurement, close to the
3.5 that measuring out a 12-qubit product saves.
