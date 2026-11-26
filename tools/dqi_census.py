"""The `dqi` decoder's Toffolis, combined up into classes and divided down into pieces (written by Claude).

Works on the stage-4 trace's call records (evidence/runs/stage4-dqi-calls.jsonl,
from the Kaggle run "Involute stage 4 dqi calls"). Nothing of the generator is
run or read here; only our own measurements. The method is in
docs/analysis/dqi-census.md.

    python tools/dqi_census.py [CALLS.jsonl] > census.json

Three reductions:
- classes: every Toffoli assigned to exactly one class, (function, file,
  Toffolis per call): a call's own Toffolis, the ones none of its tagged
  children account for. "Combining up".
- key_equation: the key equation's forward and undo, divided into pieces.
  "Dividing down".
- connections: the pair queries' connection constant h, group by group and
  in the order they run.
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


def main(argv):
    rows = load(argv[1] if len(argv) > 1 else CALLS)
    root = [r for r in rows if r["d"] == 0]
    assert len(root) == 1
    cls = classes(rows)
    report = dict(decoder_toffoli=root[0]["toff"], classes=len(cls), classified=sum(c["toffoli"] for c in cls),
                  top_classes=cls[:12], key_equation=key_equation(rows), connections=connections(rows))
    json.dump(report, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main(sys.argv)
