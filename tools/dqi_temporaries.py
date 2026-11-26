"""Temporaries that are cleared by Toffolis but could be measured out (written by Claude).

Census part 2 (docs/analysis/dqi-census.md). Reads a tagged kmx text circuit
(the stage-4 build) and simulates chosen slices of it on many inputs at
once, each qubit a Python integer with one bit per input (lane). Slices are
tagged calls, named by their sequence number s (the tags "@e:s" and "@x:s");
everything outside them is skipped, and a skipped stretch counts as a use
of every qubit live across it.

A qubit's lifetime runs from a write that makes it nonzero (on the lanes
kept) to the write that makes it zero again. For a lifetime ended by a gate,
not by a measurement or a reset, the tool asks whether the qubit could have
been measured out after its last use instead:
- every write to it in the lifetime is an X, a CX or a CCX (a CSWAP mixes
  in content from elsewhere, and disqualifies; a SWAP moves a lifetime,
  whole, to the other qubit);
- every control of every such write is unchanged from that write to the
  last use.
Then the qubit holds a polynomial of degree two or less in qubits that
still hold the values it was computed from, so an X-basis measurement with
a phase fix of CZ and Z gates conditioned on its outcome (no Toffolis)
could replace the writes after the last use. The Toffolis among those
writes are counted as savable. A lifetime that already ends in a
measurement is asked the same question about the Toffolis between its
last use and the measurement ("measured, savable before"). Qubits still
live at the end (the syndromes) are counted with their Toffolis. This is a sufficient condition, checked
per qubit; the official verifier, on a rewritten circuit, is the judge.

The same pass measures how many work qubits (SYNDROME_QUBITS and above) are
in use at once, three ways, from the most to the least optimistic:
- "value": nonzero on some lane kept;
- "touched": from the first gate that acts on the qubit to the next gate
  that clears it, a measurement or reset, or a write after which it is zero
  on every lane kept where it was nonzero on some lane just before (so a
  flag that is rarely set, and zero on every lane, stays in use);
- "touched, reset only": the same, but only a measurement or a reset ends
  the use (a qubit cleared by gates stays in use until its next reset).
Qubits can be renamed between uses at no cost in gates, so if the peak is
below the number of work qubits, the circuit could declare fewer qubits.
Each peak is reported with the stack of calls running when it was first
reached, and the work qubits in use then, each with how long since it was
last touched. With SAMPLE_EVERY, the counts are also sampled every that many
instructions (just before the instruction runs), with the stack of calls,
for a profile over time.

Semantics are vqcc/kmx.py's. Usage:

    python -I tools/dqi_temporaries.py CIRCUIT.kmx SLICES LANES SEED [CALLS.jsonl [SAMPLE_EVERY]] > out.json

SLICES is a comma-separated list of call numbers, in the order they run
(the call 0 is the whole emit).
Two passes: the first finds the lanes on which every slice restored the
syndrome qubits (0 to SYNDROME_QUBITS - 1) and cleared every other qubit;
the second keeps only those lanes.
"""
import json
import random
import sys

SYNDROME_QUBITS = 840
NQ = 1024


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


class Life:
    __slots__ = ("start", "last_use", "toff", "toff_after_use", "watch", "broken", "imported", "call")

    def __init__(self, now, call):
        self.start, self.last_use, self.call = now, None, call
        self.toff, self.toff_after_use = 0, 0
        self.watch, self.broken, self.imported = set(), None, False


def simulate(path, slices, lanes, seed, keep=None, report=None, sample_every=0):
    """One pass. With report, track lifetimes on the lanes in keep."""
    rng = random.Random(seed)
    full = (1 << lanes) - 1
    keep = full if keep is None else keep
    q = [0] * NQ
    for i in range(SYNDROME_QUBITS):
        q[i] = rng.getrandbits(lanes)
    start_syndromes = q[:SYNDROME_QUBITS]
    bits = {}
    cond_stack = [full]
    life = {}                  # qubit -> Life
    watchers = {}              # qubit -> set of qubits whose lifetime watches it
    now = 0
    ended = report
    nz = [False] * NQ          # nonzero on some lane kept
    busy = [False] * NQ        # in use, ended by a clear
    held = [False] * NQ        # in use, ended only by a measurement or reset
    count = dict(value=0, touched=0, reset_only=0)
    peak = {k: dict(qubits=0, at=0, stack=[]) for k in count}
    touched_ever = set()
    cur = [[]]
    last_touch = [0] * NQ
    flags = dict(value=nz, touched=busy, reset_only=held)
    samples = []

    def bump(kind, d):
        count[kind] += d
        if d > 0 and count[kind] > peak[kind]["qubits"]:
            live = [(i, now - last_touch[i]) for i in range(SYNDROME_QUBITS, NQ) if flags[kind][i]]
            peak[kind].update(qubits=count[kind], at=now, stack=list(cur[0]), idle=live)

    def touch(t):
        if t < SYNDROME_QUBITS:
            return
        last_touch[t] = now
        touched_ever.add(t)
        if not busy[t]:
            busy[t] = True
            bump("touched", 1)
        if not held[t]:
            held[t] = True
            bump("reset_only", 1)

    def value(t, reset=False):
        """After a write to t: update the three counts."""
        if t < SYNDROME_QUBITS:
            return
        was = nz[t]
        now_nz = (q[t] & keep) != 0
        if now_nz != was:
            nz[t] = now_nz
            bump("value", 1 if now_nz else -1)
        if busy[t] and not now_nz and (was or reset):
            busy[t] = False
            bump("touched", -1)
        if reset and held[t]:
            held[t] = False
            bump("reset_only", -1)

    def use(c):
        lf = life.get(c)
        if lf is not None:
            lf.last_use = now
            lf.toff_after_use = 0

    def written(t):
        for w in watchers.pop(t, ()):
            lf = life.get(w)
            if lf is not None and lf.broken is None:
                lf.broken = now

    def after_write(t, kind, controls, call):
        lf = life.get(t)
        nonzero = (q[t] & keep) != 0
        if lf is None and nonzero:
            lf = life[t] = Life(now, call)
        if lf is None:
            return
        if kind in ("SWAP", "CSWAP"):
            lf.imported = True
        if kind == "CCX":
            lf.toff += 1
            lf.toff_after_use += 1
        for c in controls:
            lf.watch.add(c)
            watchers.setdefault(c, set()).add(t)
        if not nonzero:
            finish(t, lf, "gate" if kind not in ("HMR", "R") else kind, call)

    def move(x, y):
        """An unconditioned SWAP: each lifetime goes with its content."""
        lx, ly = life.pop(x, None), life.pop(y, None)
        for lf, old, new in ((lx, x, y), (ly, y, x)):
            if lf is None:
                continue
            life[new] = lf
            for c in lf.watch:
                s = watchers.get(c)
                if s is not None and old in s:
                    s.discard(old)
                    s.add(new)

    def finish(t, lf, how, call):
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

    for item in instructions(path, slices):
        if item[0] == "gap":
            for t in life:
                use(t)
            continue
        _, st, name, a, cond = item
        call = st[-1]
        cur[0] = st
        now += 1
        if sample_every and now % sample_every == 0:
            samples.append((now, count["value"], count["touched"], list(st)))
        if name == "PUSH_CONDITION":
            cond_stack.append(cond_stack[-1] & bits.get(cond, 0))
            continue
        if name == "POP_CONDITION":
            cond_stack.pop()
            continue
        m = cond_stack[-1] if cond is None else cond_stack[-1] & bits.get(cond, 0)
        if name == "X":
            touch(a[0]); written(a[0]); q[a[0]] ^= m; after_write(a[0], name, (), call); value(a[0])
        elif name == "CX":
            touch(a[0]); touch(a[1])
            use(a[0]); written(a[1]); q[a[1]] ^= m & q[a[0]]; after_write(a[1], name, (a[0],), call); value(a[1])
        elif name == "CCX":
            touch(a[0]); touch(a[1]); touch(a[2])
            use(a[0]); use(a[1]); written(a[2])
            q[a[2]] ^= m & q[a[0]] & q[a[1]]
            after_write(a[2], name, (a[0], a[1]), call); value(a[2])
        elif name == "SWAP":
            touch(a[0]); touch(a[1])
            written(a[0]); written(a[1])
            d = m & (q[a[0]] ^ q[a[1]]); q[a[0]] ^= d; q[a[1]] ^= d
            if m == full:
                move(a[0], a[1])
            else:              # a conditioned swap mixes contents
                use(a[0]); use(a[1])
                after_write(a[0], "CSWAP", (), call); after_write(a[1], "CSWAP", (), call)
            value(a[0]); value(a[1])
        elif name == "CSWAP":
            touch(a[0]); touch(a[1]); touch(a[2])
            use(a[0]); use(a[1]); use(a[2]); written(a[1]); written(a[2])
            d = m & q[a[0]] & (q[a[1]] ^ q[a[2]]); q[a[1]] ^= d; q[a[2]] ^= d
            after_write(a[1], name, (), call); after_write(a[2], name, (), call); value(a[1]); value(a[2])
        elif name in ("Z", "CZ", "CCZ", "Z_POW"):
            for c in a:
                touch(c)
                use(c)
        elif name == "NEG":
            pass
        elif name == "HMR":
            touch(a[0])
            written(a[0])                   # a measurement is not a use: what precedes it may be savable
            b = rng.getrandbits(lanes)
            bits[a[1]] = (bits.get(a[1], 0) & ~m) | (b & m)
            q[a[0]] &= ~m
            after_write(a[0], "HMR", (), call); value(a[0], reset=m == full)
        elif name == "R":
            touch(a[0]); written(a[0]); q[a[0]] &= ~m; after_write(a[0], "R", (), call); value(a[0], reset=m == full)
        elif name == "BIT_STORE0":
            bits[a[0]] = bits.get(a[0], 0) & ~m
        elif name == "BIT_STORE1":
            bits[a[0]] = bits.get(a[0], 0) | m
        elif name == "BIT_INVERT":
            bits[a[0]] = bits.get(a[0], 0) ^ m
        else:
            raise ValueError(f"unknown instruction {name}")
    bad = 0
    for i in range(SYNDROME_QUBITS):
        bad |= q[i] ^ start_syndromes[i]
    for i in range(SYNDROME_QUBITS, NQ):
        bad |= q[i]
    return dict(instructions=now, good=full & ~bad, open=len(life),
                open_toffoli=sum(lf.toff for lf in life.values()),
                work_qubits_touched=len(touched_ever),
                highest_qubit=max(touched_ever, default=SYNDROME_QUBITS - 1), peak=peak, samples=samples)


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
    return dict(by_kind=by_why, savable=sum(p["savable"] for p in top), places=top[:40])


def main(argv):
    path, slices, lanes, seed = argv[1], [int(s) for s in argv[2].split(",")], int(argv[3]), int(argv[4])
    calls = None
    if len(argv) > 5:
        calls = {}
        for line in open(argv[5]):
            c = json.loads(line)
            if "s" in c:
                calls[c["s"]] = (c["n"], c["f"])
    every = int(argv[6]) if len(argv) > 6 else 0
    first = simulate(path, slices, lanes, seed)
    rows = []
    second = simulate(path, slices, lanes, seed, keep=first["good"], report=rows, sample_every=every)
    out = dict(lanes=lanes, good_lanes=bin(first["good"]).count("1"), instructions=first["instructions"],
               second_pass_good_lanes=bin(second["good"] & first["good"]).count("1"),
               open_at_end=second["open"], open_toffoli=second["open_toffoli"],
               work_qubits_touched=second["work_qubits_touched"], highest_qubit=second["highest_qubit"],
               peak=second["peak"], samples=second["samples"], **summarize(rows, calls))
    json.dump(out, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main(sys.argv)
