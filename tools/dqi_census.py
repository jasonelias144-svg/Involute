"""The `dqi` decoder's Toffolis, combined up into classes and divided down into pieces (written by Claude).

Works on the stage-4 trace's call records (evidence/runs/stage4-dqi-calls.jsonl,
from the Kaggle run "Involute stage 4 dqi calls"). Nothing of the generator is
run or read here; only our own measurements. The method is in
docs/analysis/dqi-census.md.

    python tools/dqi_census.py [CALLS.jsonl [CONVERTER_CALLS.jsonl]] > census.json

Three reductions:
- classes: every Toffoli assigned to exactly one class, (function, file,
  Toffolis per call): a call's own Toffolis, the ones none of its tagged
  children account for. "Combining up".
- key_equation: the key equation's forward and undo, divided into pieces.
  "Dividing down".
- connections: the pair queries' connection constant h, group by group and
  in the order they run.
- converter: the converter's core divided down by level of its recursion,
  and its top level by what it calls (census part 2, on the deeper trace
  evidence/runs/census2-converter-calls.jsonl).
- stretches: the runs of samples with few work qubits in use.
- profile_by_part: the occupancy samples of tools/dqi_temporaries.py
  grouped by the top-level call they fall in (the `by_part` table of
  evidence/runs/census2-v5-profile.json and section 7a of the note).
"""
import collections
import json
import sys

CALLS = "evidence/runs/stage4-dqi-calls.jsonl"
KEY_FILE = "reopen_partial_repeated_key.py"

# The key equation's pieces: (last part of the function name, file) -> piece.
PIECES = {
    ("extraction_prefix", "d70_laneB_upgrades.py"): "extraction",
    ("extraction_closing", "d70_laneB_upgrades.py"): "extraction",
    ("endpoint_queries_70b5", "d70_laneB_upgrades.py"): "endpoint queries",
    ("prefix", "two_unit_axis_patch.py"): "axis, seeds, local step",
    ("closing", "two_unit_axis_patch_hmr.py"): "axis, seeds, local step",
    ("emit_prefix", "scalar_seed.py"): "axis, seeds, local step",
    ("emit_closing", "scalar_seed.py"): "axis, seeds, local step",
    ("prefix", "reopen_endpoint_cache_square_local.py"): "axis, seeds, local step",
    ("local_call", KEY_FILE): "axis, seeds, local step",
    ("synthesis_prefix", "reopen_full_repeated_key.py"): "synthesis",
    ("synthesis_closing", "reopen_full_repeated_key.py"): "synthesis",
}


def load(path=CALLS):
    rows = [json.loads(line) for line in open(path)]
    return [r for r in rows if "meta" not in r]


def tree(rows):
    by = {r["s"]: r for r in rows}
    kids = collections.defaultdict(list)
    for r in rows:
        kids[r["p"]].append(r["s"])
    return by, kids


def short(name):
    return name.split(".")[-1]


def classes(rows):
    """Each call's own Toffolis, grouped by (function, file, Toffolis per call)."""
    by, kids = tree(rows)
    out = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        if r["d"] == 0:
            continue
        own = r["toff"] - sum(by[c]["toff"] for c in kids[r["s"]])
        if own > 0:
            c = out[(short(r["n"]), r["f"], own)]
            c[0] += 1
            c[1] += own
    table = [dict(function=n, file=f, per_call=t, calls=c, toffoli=s) for (n, f, t), (c, s) in out.items()]
    return sorted(table, key=lambda x: -x["toffoli"])


def key_equation(rows):
    """The key equation's forward (emit_prefix) and undo (emit_closing), in pieces."""
    by, kids = tree(rows)
    out = {}
    for side, root_name in (("forward", "emit_prefix"), ("undone", "emit_closing")):
        root = [r for r in rows if r["n"] == root_name and r["f"] == KEY_FILE]
        assert len(root) == 1, (side, len(root))
        root = root[0]
        pieces = collections.Counter()
        for c in kids[root["s"]]:
            r = by[c]
            if r["toff"]:      # stage labels and other calls without Toffolis carry no piece
                pieces[PIECES[(short(r["n"]), r["f"])]] += r["toff"]
        untagged = root["toff"] - sum(pieces.values())
        if untagged:
            # In the forward the endpoint queries run untagged at this level; the
            # undo tags them as two calls of the same total (checked in the tests).
            pieces["endpoint queries"] += untagged
        pairs = sum(r["toff"] for r in rows if r["n"] == "pair_query" and r["a"]["reverse"] == (side == "undone"))
        pieces["extraction"] -= pairs
        pieces["pair queries"] = pairs
        out[side] = dict(total=root["toff"], untagged_at_root=untagged, pieces=dict(pieces))
    return out


def connections(rows):
    """For each group of pair queries, in the order they run: h zero or not, and the cost of each kind."""
    groups = collections.defaultdict(list)
    cost = collections.defaultdict(set)
    for r in rows:
        if r["n"] != "pair_query":
            continue
        side = "undone" if r["a"]["reverse"] else "forward"
        groups[(side, r["c"]["slot"])].append((r["s"], r["a"]["h"]))
        cost["h = 0" if r["a"]["h"] == 0 else "h != 0"].add(r["toff"])
    table = []
    for (side, slot), calls in sorted(groups.items()):
        pattern = "".join("0" if h == 0 else "h" for _, h in sorted(calls))
        n = len(pattern)
        table.append(dict(side=side, slot=slot, queries=n, zeros=pattern.count("0"),
                          most_possible=(n + 1) // 2, adjacent_zeros=("00" in pattern), pattern=pattern))
    return dict(groups=table, toffoli_by_kind={k: sorted(v) for k, v in cost.items()},
                nonzero_h_values=len({r["a"]["h"] for r in rows if r["n"] == "pair_query" and r["a"]["h"]}))


FRAME = "frame_d56e"


def converter(rows):
    """The converter's core, each way: the Toffolis of each level of its recursion
    (a level's own work is its frame's less the next frame's), and each level's
    own work by the function it calls."""
    by, kids = tree(rows)

    def frames_below(s):
        """The nearest frame calls below s (breadth first)."""
        found, todo = [], list(kids[s])
        while todo:
            c = todo.pop(0)
            if short(by[c]["n"]) == FRAME:
                found.append(c)
            else:
                todo.extend(kids[c])
        return found

    def has_frame_above(s):
        s = by[s]["p"]
        while s != -1:
            if short(by[s]["n"]) == FRAME:
                return True
            s = by[s]["p"]
        return False

    def parts(s):
        """A level's own work by the function each tagged call is (a call that
        holds the next frame is opened up; the next frame is left out)."""
        found = collections.Counter()
        stack = list(kids[s])
        while stack:
            c = stack.pop()
            if short(by[c]["n"]) == FRAME:
                continue
            if frames_below(c):
                stack.extend(kids[c])
                continue
            if by[c]["toff"]:
                found[short(by[c]["n"])] += by[c]["toff"]
        return dict(found.most_common())

    out = {}
    for r in rows:
        if short(r["n"]) != FRAME or has_frame_above(r["s"]):
            continue
        side = "undone" if r["a"].get("closing") else "forward"
        levels, s = [], r["s"]
        while True:
            below = frames_below(s)
            assert len(below) <= 1, "one recursive call a level"
            inner = by[below[0]] if below else None
            levels.append(dict(depth=by[s]["d"], total=by[s]["toff"],
                               own=by[s]["toff"] - (inner["toff"] if inner else 0),
                               hmr_own=by[s]["hmr"] - (inner["hmr"] if inner else 0),
                               parts=parts(s)))
            if inner is None:
                break
            s = inner["s"]
        out[side] = dict(s=r["s"], total=r["toff"], levels=levels, top_level_parts=levels[0]["parts"])
    return out


CONVERTER_CALLS = "evidence/runs/census2-converter-calls.jsonl"


def profile_by_part(samples):
    """Group occupancy samples (instruction, value, touched, stack, ...) by the
    call under the root that each falls in, in the order the calls start.
    Each part gets its sample count, the lowest, mean and highest of the value
    and touched counts, and the percentage of samples with 49 or 50 touched."""
    groups = {}
    for s in samples:
        stack = s[3]
        groups.setdefault(stack[1] if len(stack) > 1 else stack[0], []).append(s)
    out = []
    for call, g in groups.items():
        value = [x[1] for x in g]
        touched = [x[2] for x in g]
        out.append(dict(call=call, samples=len(g),
                        value=[min(value), round(sum(value) / len(g), 1), max(value)],
                        touched=[min(touched), round(sum(touched) / len(g), 1), max(touched)],
                        share_touched_49_or_50=round(100 * sum(t >= 49 for t in touched) / len(g), 1)))
    return out


def stretches(samples, at_most, lo=None, hi=None):
    """Runs of consecutive samples (instruction, value, touched, ...) with at most
    `at_most` work qubits touched, as [first instruction, last instruction, samples,
    highest touched], longest first; only samples with lo <= instruction <= hi.
    The counts hold at the samples; between two samples they are not seen."""
    runs, cur = [], None
    for s in samples:
        if (lo is not None and s[0] < lo) or (hi is not None and s[0] > hi):
            continue
        if s[2] <= at_most:
            if cur is None:
                cur = [s[0], s[0], 0, 0]
            cur[1], cur[2], cur[3] = s[0], cur[2] + 1, max(cur[3], s[2])
        elif cur is not None:
            runs.append(cur)
            cur = None
    if cur is not None:
        runs.append(cur)
    return sorted(runs, key=lambda r: -(r[1] - r[0]))


def share_between(samples, call, lo, hi, field=1):
    """Percentage (one decimal) of the samples under the top-level call `call` whose
    count (field 1, value; field 2, touched) is between lo and hi inclusive."""
    g = [s[field] for s in samples if (s[3][1] if len(s[3]) > 1 else s[3][0]) == call]
    return round(100 * sum(lo <= v <= hi for v in g) / len(g), 1)


def main(argv):
    rows = load(argv[1] if len(argv) > 1 else CALLS)
    root = [r for r in rows if r["d"] == 0]
    assert len(root) == 1
    cls = classes(rows)
    report = dict(decoder_toffoli=root[0]["toff"], classes=len(cls), classified=sum(c["toffoli"] for c in cls),
                  top_classes=cls[:12], key_equation=key_equation(rows), connections=connections(rows),
                  converter=converter(load(argv[2] if len(argv) > 2 else CONVERTER_CALLS)))
    json.dump(report, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main(sys.argv)
