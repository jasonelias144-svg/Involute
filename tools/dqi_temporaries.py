"""Temporaries that are cleared by Toffolis but could be measured out, and how many
qubits are in use at once (written by Claude).

Census part 2 (docs/analysis/dqi-census.md). Reads a tagged kmx text circuit
(the stage-4 build) and simulates chosen slices of it on many inputs at
once, each qubit a Python integer with one bit per input (lane). Slices are
tagged calls, named by their sequence number s (the tags "@e:s" and "@x:s");
everything outside them is skipped, and a skipped stretch counts as a use
of every qubit live across it. The call 0 is the whole emit.

**Inputs.** Without SHOTS, the syndrome qubits are uniform random and every
classical bit starts at 0 (so blocks conditioned on a mask never run).
With SHOTS (a JSON file of {"syndromes": [[70 values] per lane], "masks":
[[4095 values] per lane]}, drawn as the verifier draws shots by
vqcc/dqi_model.py), the registers S0 to S69 and E0 to E4094 declared in the
circuit are loaded from them, bit i of a value on the register's i-th qubit
or bit.

**Terms.** Besides its value on each lane, every work qubit (SYNDROME_QUBITS
and above) carries the set of terms XORed into it since it was last known
to be clear. A term is a product of factors, each a qubit or classical bit
at a given version (a version counts the writes to it so far), including
the classical conditions the write ran under. The same term written twice
cancels, so an empty set means the qubit is exactly clear on every input,
whatever the lanes show. A measurement or reset empties the set. A
conditioned swap, a conditioned measurement or reset, a swap with a
syndrome qubit, a clear seen only on the lanes, or more than TERM_CAP terms
makes the set unknown until the next measurement or reset. Syndrome qubits
are not followed by terms. Terms match only factor for factor, so an
uncomputation after one of its factors was rewritten and restored (a swap
out and back, two CX) does not cancel.

**CSWAP.** Each CSWAP c x y is one gate: it reads c, x and y (a use of
each), then writes x and y, and its Toffoli is counted in the lifetimes of
both. Its terms are exact and the same for either operand: x gains c.x +
c.y, and so does y (factors at their versions before the gate). Nothing
depends on which qubit a three-gate lowering would target. A CSWAP whose
x and y both hold lifetimes after it is counted in two, so the bound may
count its Toffoli twice ("cswap_in_two" says how many); one in neither is
"unseen".

**Lifetimes.** A work qubit's lifetime starts with a write after which its
terms are not empty (or, with the terms unknown, after which it is nonzero
on a lane kept). A syndrome qubit's starts when a write leaves it nonzero.
A lifetime ends when the terms become empty (an exact clear), when the
qubit is zero on every lane kept after being nonzero on one (a clear seen
on the lanes), or with a measurement or reset. For each lifetime the tool
counts the Toffolis that act on the qubit after its last use (a read as a
control, a phase, or a skipped stretch). Their total over all lifetimes
("after_last_use_any"), plus the Toffolis placed in no lifetime
("unseen"), the hidden ones below, and those after the last use in work
lifetimes still open at the end ("open_work_after_last_use"), and those a
swap would discard without reading them ("swap_kept", below), is the
"bound" on what measuring out one
register instead of uncomputing it could save. The count is one register
at a time: measuring one out can make Toffolis on its controls removable
too, which this does not follow.

**Swaps as reads.** A swap reads an operand only where it moves the
operand's content. When no kept lane shows it moving any (the operand is
zero wherever the swap fires, as when a move into an empty register is
undone), the use would still discard the Toffolis since the operand's last
use, so they are kept in the bound as "swap_kept". Each is then followed
either by a real use of the qubit before its lifetime ends
("swap_kept_then_used": measuring the qubit out at that point would not
have saved them by itself) or by the end of the lifetime
("swap_kept_then_ended"); the rest are in lifetimes open at the end. Those
kept at a swap whose control is zero on every kept lane are also counted
as "swap_kept_unfired": a swap that never fired on the inputs simulated, as
a rare predicate's swap does, may still read its operand on an input not
simulated, so measuring the operand out there would not be exact. Where a lane shows
content moving, the read is real; what it discards is reported as
"swap_reads_discarded", and "bound_if_swaps_never_read" adds it too, the
bound if no swap ever counted as a read.

**Reads see lanes (version 13, the fourth re-review's rule).** A gate
counts as a use of a qubit's lifetime only where it is active (its other
controls, its other operands and its condition set) on a kept lane where
the qubit holds the lifetime's own content, nonzero. A qubit zero on every
kept lane keeps the older rule, any read a use, since its terms say it may
matter. A swap that fires on some lanes takes those lanes from both its
qubits' lifetimes: their own content is no longer there. So a read of only
the content a swap moved in, or a read active nowhere, is not a use (R4-1,
R4-3), and Toffolis before it stay counted. Counting fewer reads can only
raise the count.

**Lanes come back (version 16).** Version 13 only took lanes away, so a value
swapped out and back never had them again, and a read of it there did not
count (on 4,096 shots, 10.8 million reads skipped so). Now each lifetime
holds, for each qubit, the lanes where its content sits; every swap that
fires exchanges them, lane by lane, and its own lanes are those at its
home qubit. So they come back when the content does, and only then: after
three swaps that move it on (z to y, y to w, z to y) they do not. A
measurement or reset of a qubit ends the content others had there, so a
swap back does not return those lanes either. A lifetime's lanes are still
at most all of them, so it skips every read the rule-off run skips. An
unconditioned SWAP also moves a moved value held on both its qubits whole;
version 13 moved its two masks one after the other, losing one (probe M7:
10 against a true 13).

**Moved values.** A real swap read only carries a value on; it does not
compute with it. So each value a swap moves is followed, with the Toffolis
the read discarded and any kept Toffolis still pending on its qubit,
through later swaps to its next real use, a read active where it sits
("moved_then_used"), or to the end
of every lifetime that may hold it ("moved_then_ended"); the kept ones it
carries are settled with it, as then used or then ended. Each moved value
holds, for each qubit, the lanes where it sits (a swap that fires moves
them), and a read settles it only where it is active on those lanes and the
qubit is nonzero there (R4-2).

**The figures.** "bound_tight" leaves out the kept Toffolis that a later
use read where the swap left their qubit's content in place, nonzero, on
some kept lane where it did not fire ("swap_kept_visible_then_used"), and
"bound_tight_unfired_only" only those whose swap never fired on any kept
lane. "bound_tight_with_moved_values" adds back every moved value not shown
to be read (ended, or open at the end): it is the figure claimed. "bound"
alone is not an upper bound, since it takes a moving swap as a read of the
Toffolis it drops, and some of those stay behind on the lanes where it did
not fire (R4-3); nor is "bound_if_swaps_never_read". In version 12 a use was
not checked to see what it read, so its "bound_tight" could leave out
Toffolis that measuring the qubit out does save (R4-1, R4-2). A CSWAP's
Toffoli counts in both its lifetimes, so these can count one Toffoli twice:
over, never under.

**Hidden Toffolis.** When an uncomputation's terms do not cancel and the
qubit is zero on every lane, the lifetime does not end, and the qubit's
next use would discard the count since its last one. So every Toffoli
that acts on a lifetime that already exists (after a use, or before any),
leaves its target zero on every lane before and after, and does not leave
its terms empty, is held aside. In a lifetime with no use yet, every
Toffoli before it is held aside with it: they wrote a value nothing read.
If a later use comes before the lifetime ends, the Toffolis held aside are
counted as "hidden"; if the lifetime ends first, they are already among
those after its last use ("held_then_finished" counts them). This
over-counts (it also takes in Toffolis that start a new value), so the
bound stays an upper bound. A lifetime qualifies (its Toffolis after the
last use are "savable") when:
- every write to it in the lifetime is an X, a CX or a CCX (a CSWAP, a
  conditioned SWAP or a conditioned measurement mixes in content from
  elsewhere, and disqualifies; an unconditioned SWAP moves a lifetime,
  whole, to the other qubit);
- every control of every such write is unchanged from that write to the
  last use (conditions on classical bits are not checked).
Then an X-basis measurement with a phase fix of CZ and Z gates could
replace the writes after the last use. A lifetime that already ends in a
measurement is asked the same question about the Toffolis between its last
use and the measurement ("measured, savable before"). A Toffoli after
which its target has no lifetime is counted as "unseen". This is a
sufficient condition, checked per qubit; the official verifier, on a
rewritten circuit, is the judge.

**Occupancy**, three ways for the work qubits, from the most to the least
optimistic, and one way for all qubits:
- "value": nonzero on some lane kept;
- "touched": from the first gate that acts on the qubit to the next gate
  that clears it: a measurement or reset, a write that empties its terms,
  or a write after which it is zero on every lane kept where it was nonzero
  on one just before;
- "reset_only": the same, but only a measurement or a reset ends the use;
- "value_all": the value measure over every qubit, syndromes included.
Qubits can be renamed between uses at no cost in gates, so a peak below the
number of qubits would let the circuit declare fewer. Each peak is reported
with the stack of calls running when it was first reached, and the qubits
in use then, each with how long since it was last touched. With
SAMPLE_EVERY, the counts are also sampled every that many instructions
(just before the instruction runs), with the stack of calls, for a profile
over time: (instruction, value, touched, stack, value_all).

Semantics are vqcc/kmx.py's. Usage:

    python -I tools/dqi_temporaries.py CIRCUIT.kmx SLICES LANES SEED [CALLS.jsonl|- [SAMPLE_EVERY [SHOTS.json]]] > out.json

SLICES is a comma-separated list of call numbers, in the order they run.
Two passes: the first finds the lanes on which, at the end, the syndrome
qubits (0 to SYNDROME_QUBITS - 1) were restored and every other qubit was
cleared; the second keeps only those lanes. With SHOTS, LANES is the number
of shots used.
"""
import json
import os
import random
import sys

SYNDROME_QUBITS = 840
NQ = 1024
TERM_CAP = 200000
MIXING = ("SWAP", "CSWAP", "CHMR")


def registers(path):
    """Named registers declared in the circuit: {name: ("q" or "b", [indices in order])}."""
    pending, named = {}, {}
    with open(path) as f:
        for line in f:
            t = line.split()
            if len(t) == 3 and t[0] == "APPEND_TO_REGISTER":
                pending.setdefault(t[2], []).append((t[1][0], int(t[1][1:])))
            elif len(t) >= 3 and t[0] == "REGISTER":
                items = pending.get(t[1], [])
                kind = items[0][0] if items else "q"
                named[" ".join(t[2:]).strip('"')] = (kind, [i for _, i in items])
    return named


def instructions(path, slices):
    """Yield (slice index, call stack, name, args, cond) for instructions inside the slices,
    and ("gap", i) between slices. The stack is the live list of tagged calls, innermost last."""
    want = {f"@e:{s}": i for i, s in enumerate(slices)}
    inside, stack, seen = None, [], 0
    with open(path) as f:
        for line in f:
            t = line.split()
            if not t:
                continue
            if t[0] == "INFO_TAG":
                text = line.split('"')[1] if '"' in line else t[1]
                if inside is None and text in want:
                    i = want[text]
                    if i != seen:
                        raise ValueError(f"slice {slices[i]} out of order")
                    if i:
                        yield ("gap", i)
                    inside, stack = i, [slices[i]]
                elif inside is not None:
                    if text == f"@x:{slices[inside]}":
                        inside, seen = None, seen + 1
                    elif text.startswith("@e:"):
                        stack.append(int(text[3:]))
                    elif text.startswith("@x:") and len(stack) > 1:
                        stack.pop()
                continue
            if inside is None or t[0] in ("APPEND_TO_REGISTER", "REGISTER"):
                continue
            cond = None
            if len(t) >= 3 and t[-2] == "if":
                cond, t = int(t[-1][1:]), t[:-2]
            if t[0] == "Z_POW":
                yield (inside, stack, t[0], (int(t[1][1:]),), cond)
            else:
                yield (inside, stack, t[0], tuple(int(a[1:]) for a in t[1:]), cond)
    if seen != len(slices):
        raise ValueError(f"found {seen} of {len(slices)} slices")


def load_shots(shots, regs, lanes):
    """Lane values for the syndrome qubits and the mask bits, from drawn shots (with numpy
    when it is there, version 17, for many shots; the same values either way, a test)."""
    try:
        import numpy as np
    except ImportError:
        np = None
    q, bits = {}, {}
    for kind, key, prefix, out in (("q", "syndromes", "S", q), ("b", "masks", "E", bits)):
        rows = shots[key][:lanes]
        assert len(rows) == lanes, f"{len(rows)} shots for {lanes} lanes"
        arr = np.asarray(rows, dtype=np.int64) if np is not None else None
        for j in range(len(rows[0])):
            k, idx = regs[f"{prefix}{j}"]
            assert k == kind, f"{prefix}{j} is not a {kind} register"
            for i, target in enumerate(idx):
                if arr is not None:
                    col = ((arr[:, j] >> i) & 1).astype(np.uint8)
                    v = int.from_bytes(np.packbits(col, bitorder="little").tobytes(), "little")
                else:
                    v = 0
                    for lane, row in enumerate(rows):
                        if (row[j] >> i) & 1:
                            v |= 1 << lane
                out[target] = v
    return q, bits



# Kinds of Toffolis kept at a swap that did not read their qubit: whether the swap fired on
# some kept lane, and whether the qubit's content stayed in place, nonzero, on a kept lane
# where it did not fire.
KINDS = ("unfired, seen", "unfired, unseen", "fired, seen", "fired, unseen")
UNFIRED_SEEN, UNFIRED_UNSEEN, FIRED_SEEN, FIRED_UNSEEN = range(4)
NO_PENDING = (0, 0, 0, 0)

# A diagnostic switch (version 14): DQI_OWN_LANES=0 leaves a lifetime's own lanes whole at a
# swap that fires, to measure how much of the count that rule adds. Not a bound when off.
OWN_LANES = os.environ.get("DQI_OWN_LANES", "1") != "0"
# A diagnostic (version 17): for lifetimes that end in these calls, which swaps took their lanes
# and which reads were skipped for lost lanes, by call.
TRACE_ENDS = {int(c) for c in os.environ.get("DQI_TRACE_ENDS", "").split(",") if c}

class Life:
    __slots__ = ("start", "last_use", "toff", "toff_after_use", "watch", "broken", "imported", "call",
                 "zero_after_use", "before_use", "swap_pending", "own", "away", "trace")

    def __init__(self, now, call):
        self.start, self.last_use, self.call = now, None, call
        self.toff, self.toff_after_use, self.zero_after_use, self.before_use = 0, 0, {}, {}
        self.swap_pending = NO_PENDING  # kept at swaps that did not read this qubit, by kind (KINDS), not yet followed by a real use
        self.watch, self.broken, self.imported = set(), None, False
        self.own = -1          # lanes where the qubit holds this lifetime's own content (version 13)
        self.away = {}         # qubit -> lanes where a swap has put this lifetime's content (version 16)
        self.trace = ({}, {}) if TRACE_ENDS else None   # (lanes taken, by swap call; reads skipped, by call)


def simulate(path, slices, lanes, seed, keep=None, report=None, sample_every=0, shots=None, regs=None):
    """One pass. With report, track lifetimes on the lanes in keep."""
    rng = random.Random(seed)
    full = (1 << lanes) - 1
    keep = full if keep is None else keep
    q = [0] * NQ
    bits = {}
    if shots is None:
        for i in range(SYNDROME_QUBITS):
            q[i] = rng.getrandbits(lanes)
    else:
        q_in, bits = load_shots(shots, regs, lanes)
        for i, v in q_in.items():
            q[i] = v
    start_syndromes = q[:SYNDROME_QUBITS]
    ver = [0] * NQ             # writes to each qubit so far
    bver = {}                  # writes to each classical bit so far
    terms = [None if i < SYNDROME_QUBITS else set() for i in range(NQ)]
    cond_stack = [full]
    cond_syms = [()]           # the conditions in force, as factors
    life = {}                  # qubit -> Life
    away_at = {}               # qubit -> lifetimes whose content sits there on some lanes, away from home
    moved = []                 # [n, qubits still holding it, settled, kept Toffolis it carries, by kind]
    moved_watch = {}           # qubit -> ids of moved values it may hold
    watchers = {}              # qubit -> set of qubits whose lifetime watches it
    now = 0
    ended = report
    unseen = dict(toffoli=0, calls={}, hidden=0, hidden_calls={}, hidden_kinds={}, held_then_finished=0,
                  cswap_in_two=0, swap_kept=0, swap_kept_calls={}, swap_reads_discarded=0,
                  swap_kept_then_used=0, swap_kept_then_ended=0, swap_kept_unfired=0,
                  swap_kept_unfired_calls={}, swap_kept_unfired_then_used=0,
                  swap_kept_visible=0, swap_kept_visible_then_used=0,
                  swap_kept_by_kind=[0] * len(KINDS), swap_kept_used_by_kind=[0] * len(KINDS),
                  swap_kept_ended_by_kind=[0] * len(KINDS),
                  reads_skipped_lost_lanes=0, reads_skipped_sees_zero=0,
                  reads_skipped_lost_lanes_calls={}, reads_skipped_sees_zero_calls={},
                  moved_then_used=0, moved_then_ended=0, trace={})
    nz = [(q[i] & keep) != 0 for i in range(NQ)]
    busy = [False] * NQ        # in use, ended by a clear
    held = [False] * NQ        # in use, ended only by a measurement or reset
    count = dict(value=sum(nz[SYNDROME_QUBITS:]), touched=0, reset_only=0, value_all=sum(nz))
    peak = {k: dict(qubits=count[k], at=0, stack=[], idle=[]) for k in count}
    touched_ever = set()
    cur = [[]]
    last_touch = [0] * NQ
    samples = []

    def in_use(kind, i):
        if kind == "value":
            return i >= SYNDROME_QUBITS and nz[i]
        if kind == "value_all":
            return nz[i]
        return (busy if kind == "touched" else held)[i]

    def bump(kind, d):
        count[kind] += d
        if d > 0 and count[kind] > peak[kind]["qubits"]:
            lo = 0 if kind == "value_all" else SYNDROME_QUBITS
            live = [(i, now - last_touch[i]) for i in range(lo, NQ) if in_use(kind, i)]
            peak[kind].update(qubits=count[kind], at=now, stack=list(cur[0]), idle=live)

    def touch(t):
        last_touch[t] = now
        if t < SYNDROME_QUBITS:
            return
        touched_ever.add(t)
        if not busy[t]:
            busy[t] = True
            bump("touched", 1)
        if not held[t]:
            held[t] = True
            bump("reset_only", 1)

    def value(ts, was, reset=False):
        """After a write to the qubits ts (was: their nonzero flags before): update
        the counts, net, so a swap never shows a value count it did not reach (the
        touched count can be one too high for an instant, at a swap into a free qubit)."""
        d_value = d_all = 0
        for t in ts:
            now_nz = (q[t] & keep) != 0
            if now_nz != nz[t]:
                nz[t] = now_nz
                d_all += 1 if now_nz else -1
                if t >= SYNDROME_QUBITS:
                    d_value += 1 if now_nz else -1
        if d_all:
            bump("value_all", d_all)
        if d_value:
            bump("value", d_value)
        for t, w in zip(ts, was):
            if t < SYNDROME_QUBITS:
                continue
            exact = terms[t] is not None and not terms[t]
            if busy[t] and (reset or exact or (not nz[t] and w)):
                busy[t] = False
                bump("touched", -1)
            if reset and held[t]:
                held[t] = False
                bump("reset_only", -1)

    def toggle(t, term):
        s = terms[t]
        if s is None:
            return
        if term in s:
            s.remove(term)
        else:
            s.add(term)
            if len(s) > TERM_CAP:
                terms[t] = None

    def kept_then_ended(p):
        unseen["swap_kept_then_ended"] += sum(p)
        for i, n in enumerate(p):
            unseen["swap_kept_ended_by_kind"][i] += n

    def kept_then_used(p):
        for i, n in enumerate(p):
            unseen["swap_kept_used_by_kind"][i] += n
        unseen["swap_kept_then_used"] += sum(p)
        unseen["swap_kept_unfired_then_used"] += p[UNFIRED_SEEN] + p[UNFIRED_UNSEEN]
        unseen["swap_kept_visible_then_used"] += p[UNFIRED_SEEN] + p[FIRED_SEEN]

    def use(c, active=None, force=False):
        """Version 13 (from the fourth re-review's sketch): a gate read of c counts as a use of c's own value only where it is
        active on a kept lane on which c holds its own, nonzero content; a moved value only
        where it is active on a lane on which c holds that value, nonzero."""
        lf = life.get(c)
        act = keep if active is None else (active & keep)
        if lf is not None and not force and (q[c] & keep) and not (act & q[c] & lf.own):
            # reads only content moved in, or nothing: say which, for the diagnostics
            why = "reads_skipped_lost_lanes" if act & q[c] else "reads_skipped_sees_zero"
            unseen[why] += 1
            unseen[why + "_calls"][call] = unseen[why + "_calls"].get(call, 0) + 1
            if lf.trace is not None and act & q[c]:
                lf.trace[1][call] = lf.trace[1].get(call, 0) + 1
            lf = None
        # (a qubit zero on every kept lane keeps version 12's rule: its terms say it may matter)
        if lf is not None:
            if lf.zero_after_use:
                for (k, kind), n in lf.zero_after_use.items():
                    unseen["hidden"] += n
                    unseen["hidden_calls"][k] = unseen["hidden_calls"].get(k, 0) + n
                    unseen["hidden_kinds"][kind] = unseen["hidden_kinds"].get(kind, 0) + n
                lf.zero_after_use = {}
            lf.last_use = now
            lf.toff_after_use = 0
            lf.before_use = {}
            if any(lf.swap_pending):
                kept_then_used(lf.swap_pending)
                lf.swap_pending = NO_PENDING
        left = set()
        for tid in moved_watch.pop(c, ()):     # a value a swap moved is read again
            tok = moved[tid]
            if not tok[2]:
                if not force and not (act & q[c] & tok[4].get(c, 0)):
                    left.add(tid)
                    continue
                tok[2] = True
                unseen["moved_then_used"] += tok[0]
                kept_then_used(tok[3])
        if left:
            moved_watch[c] = left

    def swap_read(z, moved, call, fired=None):
        """A swap reads z only where it moves z's content. If no kept lane shows it
        moving any (z is zero wherever it fires), the Toffolis since z's last use,
        less those held aside, are kept in the bound as "swap_kept" before the use
        resets them; otherwise the use is real, and what it discards is counted in
        "swap_reads_discarded" (not in the bound). A real swap read moves the value on,
        so it settles nothing kept earlier: it returns (discarded, kept still pending)
        for the moved value to carry."""
        lf = life.get(z)
        kept = 0
        discarded = 0
        unfired = fired is not None and not (fired & keep)
        # the operand's content stays in place, nonzero, on some kept lane where the swap does not fire
        visible = (q[z] & keep & ~(fired if fired is not None else 0)) != 0
        kind = (UNFIRED_SEEN if visible else UNFIRED_UNSEEN) if unfired else (FIRED_SEEN if visible else FIRED_UNSEEN)
        if lf is not None:
            n = lf.toff_after_use - sum(lf.zero_after_use.values())
            if n and not (moved & keep):
                kept = n
                unseen["swap_kept"] += n
                unseen["swap_kept_by_kind"][kind] += n
                unseen["swap_kept_calls"][call] = unseen["swap_kept_calls"].get(call, 0) + n
                if fired is not None and not (fired & keep):
                    # the swap's control is zero on every kept lane: a rare-event swap, never seen firing
                    unseen["swap_kept_unfired"] += n
                    unseen["swap_kept_unfired_calls"][call] = unseen["swap_kept_unfired_calls"].get(call, 0) + n
                if visible:
                    unseen["swap_kept_visible"] += n
            elif n:
                unseen["swap_reads_discarded"] += n
                discarded = n
        carried = NO_PENDING                # kept Toffolis handed on to the value this swap moves
        watching = moved_watch.pop(z, None)     # a swap only carries a moved value on; it is not a read of it
        if lf is not None and not (moved & keep):
            pending = lf.swap_pending       # a swap that does not read z leaves earlier ones pending
            lf.swap_pending = NO_PENDING
            use(z, force=True)
            lf.swap_pending = tuple(n + (kept if i == kind else 0) for i, n in enumerate(pending))
        else:
            if lf is not None:              # the kept Toffolis go on with the moved value
                carried = lf.swap_pending
                lf.swap_pending = NO_PENDING
            use(z, force=True)
        if watching:
            moved_watch[z] = watching
        return discarded, carried

    def watch_moved(reads, qubits, fired, owns):
        """Version 13 (from the fourth re-review's sketch): one token per operand read, each with the lanes on
        which each qubit holds the value (its own lanes before the swap, split by where the
        swap fired), and the masks of earlier tokens on either qubit moved by the swap."""
        x, y = qubits
        fk = fired & keep
        for tid in set().union(*(moved_watch.get(z, set()) for z in qubits)):
            tok = moved[tid]
            if tok[2]:
                continue
            mx, my = tok[4].get(x, 0), tok[4].get(y, 0)
            tok[4][x], tok[4][y] = (mx & ~fk) | (my & fk), (my & ~fk) | (mx & fk)
            for z in qubits:
                if z in life and tok[4][z]:
                    tok[1].add(z)
                    moved_watch.setdefault(z, set()).add(tid)
        for (n, pend), z, other, own in zip(reads, qubits, (y, x), owns):
            if not n and not any(pend):
                continue
            masks = {z: own & ~fk & keep, other: own & fk & keep}
            held = {w for w in qubits if w in life and masks[w]}
            if not held:
                unseen["moved_then_ended"] += n
                kept_then_ended(pend)
                continue
            tid = len(moved)
            moved.append([n, held, False, pend, masks])
            for w in held:
                moved_watch.setdefault(w, set()).add(tid)

    def written(t):
        for w in watchers.pop(t, ()):
            lf = life.get(w)
            if lf is not None and lf.broken is None:
                lf.broken = now

    def live_now(t):
        if t >= SYNDROME_QUBITS and terms[t] is not None:
            return bool(terms[t])
        return (q[t] & keep) != 0

    def after_write(t, kind, controls, call, was_nz, toffoli=None):
        """Book a write to t. Returns whether t has a lifetime to hold it."""
        tof = kind == "CCX" if toffoli is None else toffoli
        lf = life.get(t)
        existed = lf is not None
        if lf is None and live_now(t):
            lf = life[t] = Life(now, call)
        if lf is None:
            if kind == "CCX":
                unseen["toffoli"] += 1
                unseen["calls"][call] = unseen["calls"].get(call, 0) + 1
            return False
        if kind in MIXING:
            lf.imported = True
        if tof:
            lf.toff += 1
            lf.toff_after_use += 1
            if lf.last_use is None:
                lf.before_use[(call, kind)] = lf.before_use.get((call, kind), 0) + 1
        for c in controls:
            lf.watch.add(c)
            watchers.setdefault(c, set()).add(t)
        nonzero = (q[t] & keep) != 0
        exact_clear = t >= SYNDROME_QUBITS and terms[t] is not None and not terms[t]
        if tof and (lf.last_use is not None or existed) and not nonzero and not was_nz and not exact_clear:
            if lf.last_use is None:
                # never used: every Toffoli so far wrote a value no gate has read
                for k, n in lf.before_use.items():
                    lf.zero_after_use[k] = lf.zero_after_use.get(k, 0) + n
                lf.before_use = {}
            else:
                lf.zero_after_use[(call, kind)] = lf.zero_after_use.get((call, kind), 0) + 1   # may be an undo the terms missed
        if kind in ("HMR", "R"):
            finish(t, lf, kind, call)
        elif exact_clear:
            finish(t, lf, "gate", call)
        elif not nonzero and was_nz:
            if t >= SYNDROME_QUBITS:
                terms[t] = None            # cleared on the lanes, not proved
            finish(t, lf, "gate", call)
        return True

    def exchange(x, y, fired, homes):
        """Version 16: a swap that fires on the lanes fired exchanges, lane by lane, where each
        lifetime's content sits. homes maps each lifetime whose home is x or y to its home
        before and after the swap. A lifetime's own lanes are where its home qubit holds its
        content: version 13 only took lanes away, so a value swapped out and back never had
        them again. Here they come back when the content does, and only then."""
        for lf in set(away_at.get(x, ())) | set(away_at.get(y, ())) | set(homes):
            old, new = homes.get(lf, (None, None))
            at = dict(lf.away)
            was = lf.own if old is not None else 0
            if old is not None:
                at[old] = lf.own
            a, b = at.get(x, 0), at.get(y, 0)
            at[x], at[y] = (a & ~fired) | (b & fired), (b & ~fired) | (a & fired)
            for z in lf.away:
                away_at[z].discard(lf)
            if new is not None:
                lf.own = at.pop(new, 0)
                if lf.trace is not None and was & ~lf.own & keep:
                    lf.trace[0][call] = lf.trace[0].get(call, 0) + 1
            lf.away = {z: v for z, v in at.items() if v}
            for z in lf.away:
                away_at.setdefault(z, set()).add(lf)

    def destroyed(t, m):
        """A measurement or reset of t on the lanes m ends the content other lifetimes had there."""
        for lf in list(away_at.get(t, ())):
            v = lf.away.get(t, 0) & ~m
            if v:
                lf.away[t] = v
            else:
                del lf.away[t]
                away_at[t].discard(lf)

    def move(x, y):
        """An unconditioned SWAP: each lifetime goes with its content."""
        lx, ly = life.pop(x, None), life.pop(y, None)
        moving = [(lf, old, new) for lf, old, new in ((lx, x, y), (ly, y, x)) if lf is not None]
        if OWN_LANES:
            exchange(x, y, -1, {lf: (old, new) for lf, old, new in moving})
        for lf, old, _ in moving:          # first take both out of the watcher sets,
            for c in lf.watch:
                s = watchers.get(c)
                if s is not None:
                    s.discard(old)
        for lf, _, new in moving:          # then put both back under their new qubits
            life[new] = lf
            for c in lf.watch:
                watchers.setdefault(c, set()).add(new)
        mx, my = moved_watch.pop(x, set()), moved_watch.pop(y, set())
        for ids, new in ((mx, y), (my, x)):
            if ids:
                moved_watch[new] = ids
        for tid in mx | my:                # both at once: a token may sit on both qubits (version 16)
            tok = moved[tid]
            hx, hy = x in tok[1], y in tok[1]
            tok[1].discard(x)
            tok[1].discard(y)
            if hx:
                tok[1].add(y)
            if hy:
                tok[1].add(x)
            mx_, my_ = tok[4].pop(x, 0), tok[4].pop(y, 0)
            tok[4][y], tok[4][x] = mx_, my_

    def finish(t, lf, how, call):
        if lf.trace is not None and call in TRACE_ENDS:
            tr = unseen["trace"].setdefault(call, [{}, {}, 0])
            for i in (0, 1):
                for k, n in lf.trace[i].items():
                    tr[i][k] = tr[i].get(k, 0) + n
            tr[2] += 1
        for z in lf.away:
            away_at[z].discard(lf)
        lf.away = {}
        unseen["held_then_finished"] += sum(lf.zero_after_use.values())
        kept_then_ended(lf.swap_pending)
        for tid in moved_watch.pop(t, ()):     # a moved value's qubit ends without reading it
            tok = moved[tid]
            tok[1].discard(t)
            if not tok[1] and not tok[2]:
                tok[2] = True
                unseen["moved_then_ended"] += tok[0]
                kept_then_ended(tok[3])
        del life[t]
        for c in lf.watch:
            s = watchers.get(c)
            if s is not None:
                s.discard(t)
        if ended is None:
            return
        last = lf.last_use if lf.last_use is not None else lf.start
        ok = how in ("gate", "HMR") and not lf.imported and (lf.broken is None or lf.broken > last)
        if how == "HMR":
            # Measured already; the Toffolis between the last use and the
            # measurement could go if the same condition holds.
            why = "measured, savable before" if ok and lf.toff_after_use else "measured"
        elif how == "R":
            why = "reset"
        else:
            why = "savable" if ok else ("imported" if lf.imported else "control changed")
        ended.append((t, lf.start, now, last, lf.toff, lf.toff_after_use, why, lf.call, call))

    def do_cx(c, t, m, csym, call, name="CX"):
        touch(c); touch(t)
        use(c, m); written(t); w = nz[t]
        q[t] ^= m & q[c]
        if t >= SYNDROME_QUBITS:
            toggle(t, tuple(sorted(csym + ((c, ver[c]),))))
        ver[t] += 1
        value((t,), (w,))
        after_write(t, name, (c,), call, w)

    def do_ccx(c0, c1, t, m, csym, call):
        touch(c0); touch(c1); touch(t)
        use(c0, m & q[c1]); use(c1, m & q[c0]); written(t); w = nz[t]
        q[t] ^= m & q[c0] & q[c1]
        if t >= SYNDROME_QUBITS:
            toggle(t, tuple(sorted(csym + ((c0, ver[c0]), (c1, ver[c1])))))
        ver[t] += 1
        value((t,), (w,))
        after_write(t, "CCX", (c0, c1), call, w)

    for item in instructions(path, slices):
        if item[0] == "gap":
            for t in list(life):
                use(t, force=True)
            continue
        _, st, name, a, cond = item
        call = st[-1]
        cur[0] = st
        now += 1
        if sample_every and now % sample_every == 0:
            samples.append((now, count["value"], count["touched"], list(st), count["value_all"]))
        if name == "PUSH_CONDITION":
            if cond is None:
                raise ValueError("PUSH_CONDITION without its bit")
            cond_stack.append(cond_stack[-1] & bits.get(cond, 0))
            cond_syms.append(cond_syms[-1] + ((-1 - cond, bver.get(cond, 0)),))
            continue
        if name == "POP_CONDITION":
            cond_stack.pop()
            cond_syms.pop()
            continue
        m = cond_stack[-1] if cond is None else cond_stack[-1] & bits.get(cond, 0)
        csym = cond_syms[-1] if cond is None else cond_syms[-1] + ((-1 - cond, bver.get(cond, 0)),)
        if name == "X":
            t = a[0]
            touch(t); written(t); w = nz[t]
            q[t] ^= m
            if t >= SYNDROME_QUBITS:
                toggle(t, tuple(sorted(csym)))
            ver[t] += 1
            value((t,), (w,)); after_write(t, name, (), call, w)
        elif name == "CX":
            do_cx(a[0], a[1], m, csym, call)
        elif name == "CCX":
            do_ccx(a[0], a[1], a[2], m, csym, call)
        elif name == "SWAP":
            x, y = a
            touch(x); touch(y)
            written(x); written(y)
            wx, wy = nz[x], nz[y]
            d = m & (q[x] ^ q[y]); q[x] ^= d; q[y] ^= d
            ver[x] += 1; ver[y] += 1
            if m == full and not csym:
                terms[x], terms[y] = terms[y], terms[x]
                for z in (x, y):
                    if z < SYNDROME_QUBITS:
                        terms[z] = None
                move(x, y)
                value((x, y), (wx, wy))
                for z in (x, y):
                    if z not in life and live_now(z):
                        life[z] = Life(now, call)
            else:                               # a conditioned swap mixes contents
                for z in (x, y):
                    if z >= SYNDROME_QUBITS:
                        terms[z] = None
                owns = tuple(life[z].own if z in life else 0 for z in (x, y))
                had = tuple(life.get(z) for z in (x, y))
                rx = swap_read(x, m & q[y], call, m); ry = swap_read(y, m & q[x], call, m)   # already swapped: x's old content is in y
                value((x, y), (wx, wy))
                after_write(x, "CSWAP", (), call, wx); after_write(y, "CSWAP", (), call, wy)
                if OWN_LANES:
                    exchange(x, y, m, {lf0: (z, z) for z, lf0 in zip((x, y), had)
                                       if lf0 is not None and life.get(z) is lf0})
                watch_moved((rx, ry), (x, y), m, owns)
        elif name == "CSWAP":                # one gate: reads c, x and y, then writes x and y
            c, x, y = a
            touch(c); touch(x); touch(y)
            use(c, m & (q[x] ^ q[y]))
            owns = tuple(life[z].own if z in life else 0 for z in (x, y))
            had = tuple(life.get(z) for z in (x, y))
            fired = m & q[c]
            rx = swap_read(x, m & q[c] & q[x], call, m & q[c]); ry = swap_read(y, m & q[c] & q[y], call, m & q[c])
            written(x); written(y)
            was = (nz[x], nz[y])
            d = m & q[c] & (q[x] ^ q[y]); q[x] ^= d; q[y] ^= d
            # x' = x + c.x + c.y and y' = y + c.x + c.y, the same two terms for both
            cxy = (tuple(sorted(csym + ((c, ver[c]), (x, ver[x])))), tuple(sorted(csym + ((c, ver[c]), (y, ver[y])))))
            for z in (x, y):
                if z >= SYNDROME_QUBITS:
                    for term in cxy:
                        toggle(z, term)
            ver[x] += 1; ver[y] += 1
            value((x, y), was)
            placed = [after_write(z, "CSWAP", (c, o), call, w, toffoli=True)
                      for z, o, w in ((x, y, was[0]), (y, x, was[1]))]
            if all(placed):
                unseen["cswap_in_two"] += 1
            elif not any(placed):
                unseen["toffoli"] += 1
                unseen["calls"][call] = unseen["calls"].get(call, 0) + 1
            if OWN_LANES:
                exchange(x, y, fired, {lf0: (z, z) for z, lf0 in zip((x, y), had)
                                       if lf0 is not None and life.get(z) is lf0})
            watch_moved((rx, ry), (x, y), fired, owns)
        elif name in ("Z", "CZ", "CCZ", "Z_POW"):
            for c in a:
                touch(c)
            for c in a:
                act = m
                for o in a:
                    if o != c:
                        act &= q[o]
                use(c, act)
        elif name == "NEG":
            pass
        elif name in ("HMR", "R"):
            t = a[0]
            touch(t)
            written(t)                     # a measurement is not a use: what precedes it may be savable
            w = nz[t]
            if name == "HMR":
                b = rng.getrandbits(lanes)
                bits[a[1]] = (bits.get(a[1], 0) & ~m) | (b & m)
                bver[a[1]] = bver.get(a[1], 0) + 1
            q[t] &= ~m
            destroyed(t, m)
            ver[t] += 1
            sure = m == full and not csym
            if t >= SYNDROME_QUBITS:
                terms[t] = set() if sure else None
            value((t,), (w,), reset=sure)
            after_write(t, name if sure else "CHMR", (), call, w)
        elif name == "BIT_STORE0":
            bits[a[0]] = bits.get(a[0], 0) & ~m
            bver[a[0]] = bver.get(a[0], 0) + 1
        elif name == "BIT_STORE1":
            bits[a[0]] = bits.get(a[0], 0) | m
            bver[a[0]] = bver.get(a[0], 0) + 1
        elif name == "BIT_INVERT":
            bits[a[0]] = bits.get(a[0], 0) ^ m
            bver[a[0]] = bver.get(a[0], 0) + 1
        else:
            raise ValueError(f"unknown instruction {name}")
    bad = 0
    for i in range(SYNDROME_QUBITS):
        bad |= q[i] ^ start_syndromes[i]
    for i in range(SYNDROME_QUBITS, NQ):
        bad |= q[i]
    unknown = sorted(i for i in touched_ever if terms[i] is None)
    # kept Toffolis and moved values still open at the end, counted directly (not by difference)
    kept_open = [0] * len(KINDS)
    for lf in life.values():
        for i, n in enumerate(lf.swap_pending):
            kept_open[i] += n
    moved_open = 0
    for tok in moved:
        if not tok[2]:
            moved_open += tok[0]
            for i, n in enumerate(tok[3]):
                kept_open[i] += n
    return dict(instructions=now, good=full & ~bad, open=len(life), final_qubits=q,
                kept_open_at_end_by_kind=kept_open, moved_open_at_end=moved_open,
                open_toffoli=sum(lf.toff for lf in life.values()),
                open_work_after_last_use=sum(lf.toff_after_use for t, lf in life.items() if t >= SYNDROME_QUBITS),
                open_by_region={r: dict(lifetimes=sum(1 for t in life if (t < SYNDROME_QUBITS) == (r == "syndromes")),
                                        toffoli=sum(lf.toff for t, lf in life.items()
                                                    if (t < SYNDROME_QUBITS) == (r == "syndromes")))
                                 for r in ("syndromes", "work")},
                work_qubits_touched=len(touched_ever),
                highest_qubit=max(touched_ever, default=SYNDROME_QUBITS - 1), peak=peak, samples=samples,
                unseen=unseen, work_qubits_unknown_at_end=unknown)


def summarize(rows, calls=None):
    by_why = {}
    for t, start, end, last, toff, after, why, c0, c1 in rows:
        s = by_why.setdefault(why, dict(lifetimes=0, toffoli=0, toffoli_after_last_use=0))
        s["lifetimes"] += 1
        s["toffoli"] += toff
        s["toffoli_after_last_use"] += after
    places = {}
    for t, start, end, last, toff, after, why, c0, c1 in rows:
        if why in ("savable", "measured, savable before") and after:
            p = places.setdefault(c1, dict(call=c1, lifetimes=0, savable=0, qubits=set()))
            p["lifetimes"] += 1
            p["savable"] += after
            p["qubits"].add(t)
    top = sorted(places.values(), key=lambda p: -p["savable"])
    for p in top:
        p["qubits"] = sorted(p["qubits"])
        if calls is not None and p["call"] in calls:
            p["name"], p["file"] = calls[p["call"]]
    after_any = sum(s["toffoli_after_last_use"] for s in by_why.values())
    # every kind's Toffolis after a last use, by the call where the lifetime ended (diagnostic)
    after_places = {}
    for t, start, end, last, toff, after, why, c0, c1 in rows:
        if after:
            p = after_places.setdefault((why, c1), dict(kind=why, call=c1, lifetimes=0, after=0))
            p["lifetimes"] += 1
            p["after"] += after
    after_top = sorted(after_places.values(), key=lambda p: -p["after"])[:60]
    for p in after_top:
        if calls is not None and p["call"] in calls:
            p["name"], p["file"] = calls[p["call"]]
    return dict(by_kind=by_why, savable=sum(p["savable"] for p in top), after_last_use_any=after_any,
                places=top[:40], after_places=after_top)


def self_check(unseen, sim):
    """Every kept Toffoli, of each kind, is settled once (then used or then ended) or still open at
    the end, and every Toffoli a moving swap dropped is in a moved value read, ended or open: each
    total is checked for equality, with the open ones counted directly."""
    kinds = [unseen["swap_kept_by_kind"][i] == unseen["swap_kept_used_by_kind"][i]
             + unseen["swap_kept_ended_by_kind"][i] + sim["kept_open_at_end_by_kind"][i] for i in range(len(KINDS))]
    return dict(
        kept_each_kind_settled_once_or_open=all(kinds),
        kept_total=unseen["swap_kept"] == sum(unseen["swap_kept_by_kind"]),
        unfired=unseen["swap_kept_unfired"] == unseen["swap_kept_by_kind"][UNFIRED_SEEN] + unseen["swap_kept_by_kind"][UNFIRED_UNSEEN],
        visible=unseen["swap_kept_visible"] == unseen["swap_kept_by_kind"][UNFIRED_SEEN] + unseen["swap_kept_by_kind"][FIRED_SEEN],
        moved_settled_once_or_open=unseen["swap_reads_discarded"] == unseen["moved_then_used"]
        + unseen["moved_then_ended"] + sim["moved_open_at_end"])


def main(argv):
    path, slices, lanes, seed = argv[1], [int(s) for s in argv[2].split(",")], int(argv[3]), int(argv[4])
    calls = None
    if len(argv) > 5 and argv[5] != "-":
        calls = {}
        for line in open(argv[5]):
            c = json.loads(line)
            if "s" in c:
                calls[c["s"]] = (c["n"], c["f"])
    every = int(argv[6]) if len(argv) > 6 else 0
    shots = regs = None
    if len(argv) > 7:
        shots = json.load(open(argv[7]))
        regs = registers(path)
    first = simulate(path, slices, lanes, seed, shots=shots, regs=regs)
    rows = []
    second = simulate(path, slices, lanes, seed, keep=first["good"], report=rows, sample_every=every,
                      shots=shots, regs=regs)
    unseen = dict(second["unseen"])
    for key in ("calls", "hidden_calls", "swap_kept_calls", "swap_kept_unfired_calls",
                "reads_skipped_lost_lanes_calls", "reads_skipped_sees_zero_calls"):
        top = sorted(unseen[key].items(), key=lambda kv: -kv[1])
        unseen[key + "_listed"] = sum(n for _, n in top[:200])
        unseen[key] = [(c, n, calls.get(c, ("?", "?"))[0] if calls else "?") for c, n in top[:200]]
    def named(c):
        return [c, calls.get(c, ("?", "?"))[0] if calls else "?"]
    unseen["trace"] = [dict(ended_in=named(c), lifetimes=tr[2],
                            lanes_taken_by=[named(k) + [n] for k, n in sorted(tr[0].items(), key=lambda kv: -kv[1])[:25]],
                            reads_skipped_in=[named(k) + [n] for k, n in sorted(tr[1].items(), key=lambda kv: -kv[1])[:25]])
                       for c, tr in sorted(unseen["trace"].items())]
    out = dict(lanes=lanes, inputs="shots" if shots is not None else "uniform syndromes, masks zero",
               good_lanes=bin(first["good"]).count("1"), instructions=first["instructions"],
               second_pass_good_lanes=bin(second["good"] & first["good"]).count("1"),
               open_at_end=second["open"], open_toffoli=second["open_toffoli"],
               work_qubits_touched=second["work_qubits_touched"], highest_qubit=second["highest_qubit"],
               work_qubits_unknown_at_end=second["work_qubits_unknown_at_end"], unseen=unseen,
               open_by_region=second["open_by_region"],
               peak=second["peak"], samples=second["samples"], **summarize(rows, calls))
    out["open_work_after_last_use"] = second["open_work_after_last_use"]
    out["bound"] = (out["after_last_use_any"] + unseen["toffoli"] + unseen["hidden"]
                    + second["open_work_after_last_use"] + unseen["swap_kept"])
    out["bound_if_swaps_never_read"] = out["bound"] + unseen["swap_reads_discarded"]
    # The kept Toffolis that a later use read where they sit (lane-aware since version 13), at swaps
    # that never fired, and at any swap: neither figure alone is an upper bound (see the docstring).
    out["bound_tight_unfired_only"] = out["bound"] - unseen["swap_kept_unfired_then_used"]
    out["bound_tight"] = out["bound"] - unseen["swap_kept_visible_then_used"]
    moved_open = second["moved_open_at_end"]
    out["moved_open_at_end"] = moved_open
    out["kept_open_at_end_by_kind"] = second["kept_open_at_end_by_kind"]
    out["bound_tight_with_moved_values"] = out["bound_tight"] + unseen["moved_then_ended"] + moved_open
    out["self_check"] = self_check(unseen, second)
    json.dump(out, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main(sys.argv)
