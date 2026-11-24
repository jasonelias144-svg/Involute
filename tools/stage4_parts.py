"""The stage-4 trace's call records, reduced and summed into parts (written by Claude).

The Kaggle run "Involute stage 4 dqi calls" (tools/kaggle/stage4_trace.py)
writes one record per tagged call of the portfolio's dqi generator, with
the Toffoli-like gates between the call's two tags. This script works on
those records.

    python tools/stage4_parts.py reduce RUN_DIR OUT.jsonl
        Keep the calls at depth 0 or 1, the calls with any Toffoli, and the
        calls that carry a stage label; add the running Toffoli count at
        each call's entry (te) and exit (tx), from the run's profile.json.

    python tools/stage4_parts.py parts CALLS.jsonl [PROFILE_DIR] > parts.json
        Sum the reduced records into the decoder's parts, the key
        equation's pieces, its extraction groups and its synthesis nodes.
        With PROFILE_DIR (the run's profile.json and profile.npz), also
        place the first and last instruction on each qubit from 840 up.

Work the tags do not cover (a function deeper than the trace followed) is
still counted: in its caller's total, and in the counts between tags.
"""
import json
import sys

# The full emit's work, in the order the generator's top-level function does it.
TOP = ("gauge, opened", "key equation, forward", "converter, forward", "finish, forward", "scan",
       "finish, undone", "converter, undone", "converter's carrier, cleaned", "key equation, undone",
       "gauge, closed")
# A word each piece's function name ends with (its last dotted part), checked so
# that a reordering of the top level is caught.
HINTS = ("open_gauge", "prefix", "outer", "finish", "emit", "finish", "outer", "clean_boundary",
         "emit_closing", "close_gauge")
PARTS = {"key equation": ("key equation, forward", "key equation, undone"),
         "converter": ("converter, forward", "converter, undone", "converter's carrier, cleaned"),
         "scan": ("scan",),
         "finish": ("finish, forward", "finish, undone"),
         "mask gauge": ("gauge, opened", "gauge, closed")}


def is_stage(c):
    return c["n"].endswith(".stage") or c["n"] == "stage"


def label(c):
    v = c["a"].get("label")
    return v if isinstance(v, (str, dict)) else None


def reduce(run_dir, out_path):
    prof = json.load(open(f"{run_dir}/profile.json"))
    te, tx = {}, {}
    for _idx, text, nt, _ni, _nh in prof["tags"]:
        if text.startswith("@e:"):
            te.setdefault(int(text[3:]), nt)
        elif text.startswith("@x:"):
            tx.setdefault(int(text[3:]), nt)
    kept = 0
    with open(f"{run_dir}/calls_measured.jsonl") as f, open(out_path, "w") as out:
        for line in f:
            c = json.loads(line)
            if c["d"] <= 1 or c["toff"] > 0 or label(c) is not None:
                c["te"], c["tx"] = te[c["s"]], tx[c["s"]]
                assert c["tx"] - c["te"] == c["toff"]
                out.write(json.dumps(c, sort_keys=True) + "\n")
                kept += 1
    return kept


def load(path):
    calls = [json.loads(x) for x in open(path)]
    by = {c["s"]: c for c in calls}
    kids = {}
    for c in calls:
        kids.setdefault(c["p"], []).append(c["s"])
    return calls, by, kids


def descendants(by, kids, root):
    out, todo = [], [root]
    while todo:
        s = todo.pop()
        out.append(by[s])
        todo.extend(kids.get(s, []))
    return out


def find(by, kids, root, suffix, file=None):
    hits = [c for c in descendants(by, kids, root)
            if c["n"].endswith(suffix) and (file is None or c["f"] == file)]
    return min(hits, key=lambda c: (c["d"], c["s"]))


def parts(calls_path, profile_dir=None):
    calls, by, kids = load(calls_path)
    full = [c for c in calls if c["d"] == 0]
    assert len(full) == 1
    full = full[0]
    top = [by[s] for s in kids[full["s"]] if not is_stage(by[s])]
    assert len(top) == len(TOP), [c["n"] for c in top]
    for hint, c in zip(HINTS, top):
        assert hint in c["n"].split(".")[-1], (hint, c["n"])
    total = full["toff"]
    rows = [dict(work=w, function=c["n"], file=c["f"], toffoli=c["toff"], hmr=c["hmr"],
                 live_qubits=[c["q"], c["qx"]], s=c["s"]) for w, c in zip(TOP, top)]
    named = {r["work"]: r for r in rows}
    assert sum(r["toffoli"] for r in rows) == total
    shares = {p: dict(toffoli=sum(named[w]["toffoli"] for w in ws),
                      share=round(sum(named[w]["toffoli"] for w in ws) / total, 6)) for p, ws in PARTS.items()}
    ratios = {p: round(named[f"{p}, undone"]["toffoli"] / named[f"{p}, forward"]["toffoli"], 4)
              for p in ("key equation", "converter")}

    # The key equation, forward: the extraction's groups, then the rest.
    kf = named["key equation, forward"]["s"]
    ext = find(by, kids, kf, "extraction_prefix")
    first3 = find(by, kids, ext["s"], "first3_prefix")
    marks = [by[s] for s in kids[ext["s"]] if is_stage(by[s]) and isinstance(label(by[s]), dict)]
    groups, prev = [], first3["tx"]
    for m in marks:
        slot = label(m)["slot"] - 1
        pq = [by[s] for s in kids[ext["s"]]
              if by[s]["n"] == "pair_query" and by[s]["te"] >= prev and by[s]["tx"] <= m["te"]]
        t = m["te"] - prev
        groups.append(dict(slot=slot, late=label(m).get("late"), toffoli=t, pair_queries=len(pq),
                           pair_query_toffoli=sum(c["toff"] for c in pq),
                           rest=t - sum(c["toff"] for c in pq)))
        prev = m["te"]
    assert ext["tx"] == prev, "work after the last group"
    inner_f = find(by, kids, kf, "emit_prefix", "reopen_partial_repeated_key.py")
    assert ext["p"] == inner_f["s"]
    syn = [by[s] for s in kids[inner_f["s"]] if by[s]["n"] == "synthesis_prefix"]
    nodes = [by[s] for s in kids[inner_f["s"]] if is_stage(by[s]) and isinstance(label(by[s]), dict)
             and label(by[s]).get("stage") == "repeated_outer_synthesis_prefix"]
    assert len(syn) == len(nodes)
    synthesis = [dict(node=label(n)["node"], degree=label(n)["degree"], toffoli=c["toff"])
                 for c, n in zip(syn, nodes)]
    syn_total = sum(c["toff"] for c in syn)
    forward = dict(total=named["key equation, forward"]["toffoli"], first3=first3["toff"],
                   groups=sum(g["toffoli"] for g in groups), extraction=ext["toff"],
                   synthesis=syn_total, synthesis_nodes=len(syn))
    forward["between_extraction_and_synthesis"] = forward["total"] - ext["toff"] - syn_total
    # Where that remainder lies: nothing before the extraction or after the synthesis,
    # nothing between synthesis nodes; and what the tagged calls between them cost.
    forward["before_extraction"] = ext["te"] - inner_f["te"]
    forward["between_synthesis_nodes"] = syn[-1]["tx"] - syn[0]["te"] - syn_total
    forward["after_synthesis"] = inner_f["tx"] - syn[-1]["tx"]
    assert (forward["before_extraction"], forward["between_synthesis_nodes"], forward["after_synthesis"]) == (0, 0, 0)
    assert syn[0]["te"] - ext["tx"] == forward["between_extraction_and_synthesis"]
    middle = [by[s] for s in kids[inner_f["s"]] if ext["tx"] <= by[s]["te"] and by[s]["tx"] <= syn[0]["te"]
              and by[s]["toff"]]
    forward["between_tagged"] = [dict(function=c["n"].split(".")[-1], file=c["f"], toffoli=c["toff"]) for c in middle]
    forward["between_untagged"] = gaps(by, kids, inner_f, ext["tx"], syn[0]["te"])
    forward["extraction_untagged"] = gaps(by, kids, ext, ext["te"], ext["tx"])

    # The key equation, undone: its children, summed by function.
    ku = named["key equation, undone"]["s"]
    inner_u = find(by, kids, ku, "emit_closing", "reopen_partial_repeated_key.py")
    undone = {}
    for s in kids[inner_u["s"]]:
        c = by[s]
        if c["toff"]:
            k = c["n"].split(".")[-1]
            u = undone.setdefault(k, dict(calls=0, toffoli=0))
            u["calls"] += 1
            u["toffoli"] += c["toff"]
    assert sum(u["toffoli"] for u in undone.values()) == inner_u["toff"] == named["key equation, undone"]["toffoli"]

    out = dict(total_toffoli=total, top=rows, parts=shares, undone_over_forward=ratios,
               key_forward=forward, key_undone_by_function=undone, groups=groups, synthesis=synthesis,
               pieces=pieces(by, kids, named, total, ext, inner_u))
    if profile_dir:
        out["qubits"] = qubits(profile_dir, top)
    return out


def gaps(by, kids, parent, start, end):
    """Toffolis between `start` and `end` inside `parent` that fall in no tagged child."""
    out, prev = [], start
    for s in kids.get(parent["s"], []):
        c = by[s]
        if c["te"] < start or c["tx"] > end or not c["toff"]:
            continue
        if c["te"] > prev:
            out.append(dict(toffoli=c["te"] - prev, before=c["n"].split(".")[-1]))
        prev = c["tx"]
    if end > prev:
        out.append(dict(toffoli=end - prev, before="(the end)"))
    return out


def pieces(by, kids, named, total, ext, inner_u):
    """Single pieces the stage note cites: pair queries, packets, products, the converter's core."""
    calls = list(by.values())
    pq = [c for c in calls if c["n"] == "pair_query"]
    by_h = {}
    for c in pq:
        k = "%s, constant %s" % ("undone" if c["a"].get("reverse") else "forward",
                                  "zero" if c["a"].get("h") == 0 else "not zero")
        by_h.setdefault(k, {}).setdefault(str(c["toff"]), 0)
        by_h[k][str(c["toff"])] += 1
    packets = [c["toff"] for c in descendants(by, kids, ext["s"]) if c["f"].startswith("reciprocal_k24")
               and c["p"] == ext["s"]]
    products = {}
    for c in calls:
        if c["n"] == "xor_product":
            products[str(c["toff"])] = products.get(str(c["toff"]), 0) + 1
    product_parts = sorted({w for w, c0 in ((r["work"], by[r["s"]]) for r in named.values())
                            for c in descendants(by, kids, c0["s"]) if c["n"] == "xor_product"})
    core = {}
    for w in ("converter, forward", "converter, undone"):
        c = find(by, kids, named[w]["s"], "emit", "transpose14_core.py")
        core[w] = c["toff"]
    syn_u = sum(c["toff"] for c in calls if c["n"] == "synthesis_closing")
    endpoint = [c["toff"] for s in kids[inner_u["s"]] for c in [by[s]] if c["n"].endswith("endpoint_queries_70b5")]
    pq_total = sum(c["toff"] for c in pq)
    syn_f = sum(c["toff"] for c in calls if c["n"] == "synthesis_prefix")
    return dict(pair_queries=dict(calls=len(pq), toffoli=pq_total, share=round(pq_total / total, 4),
                                  cost_by_constant=by_h),
                packets=dict(calls=len(packets), toffoli=sorted(set(packets))),
                synthesis_both_ways=dict(toffoli=syn_f + syn_u, share=round((syn_f + syn_u) / total, 4)),
                field_products=dict(cost_counts=products, in_parts=product_parts),
                converter_core=dict(by_work=core, toffoli=sum(core.values()),
                                    share=round(sum(core.values()) / total, 4)),
                endpoint_queries_undone=endpoint)


def qubits(profile_dir, top):
    import numpy as np
    prof = json.load(open(f"{profile_dir}/profile.json"))
    arr = np.load(f"{profile_dir}/profile.npz")
    at = {}
    for idx, text, *_ in prof["tags"]:
        if text[:3] in ("@e:", "@x:"):
            at.setdefault((text[1], int(text[3:])), idx)
    spans = [(w, at[("e", c["s"])], at[("x", c["s"])]) for w, c in zip(TOP, top)]

    def where(i):
        return next((w for w, a, b in spans if a <= i <= b), "outside the full emit")
    out = {}
    for q in range(840, 890):
        f, l = int(arr["first"][q]), int(arr["last"][q])
        out[str(q)] = dict(first=f, first_in=where(f), first_op=prof["first_line"][str(q)].split()[0],
                           last=l, last_in=where(l), last_op=prof["last_line"][str(q)].split()[0])
    return out


if __name__ == "__main__":
    if sys.argv[1] == "reduce":
        print(reduce(sys.argv[2], sys.argv[3]), "calls kept")
    elif sys.argv[1] == "parts":
        print(json.dumps(parts(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None), indent=1))
    else:
        raise SystemExit(__doc__)
