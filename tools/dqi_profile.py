"""A circuit's profile along its instruction stream, from kickmix text (written by Claude).

For comparing two `dqi` decoders as data (docs/analysis/engineering-1-public-best.md,
item 2). Pure text processing; it runs anywhere, and on Kaggle inside
tools/kaggle/dqi_compare.py.

What it counts, over the instructions in order (register lines, INFO_TAG lines
and comments are skipped):
- Toffoli-like gates (CCX, CCZ, CSWAP), unconditioned, and conditioned: by
  `... if b` or inside a PUSH_CONDITION ... POP_CONDITION block. Whether a
  conditioned gate runs depends on measurement outcomes, so the static count
  is an upper bound on what a shot pays; the mean comes from the verifier;
- measurements (HMR) and all instructions;
- each qubit's first and last instruction (tokens qN; bN tokens are
  classical bits), the number of live qubits (first <= i <= last) and its peak.

Everything is reported per bin of equal instruction counts, so that two
circuits of different lengths can be laid side by side.

    python3 tools/dqi_profile.py CIRCUIT.kmx [BINS] > profile.json
    python3 tools/dqi_profile.py reduce COMPARE.json > summary.json   (the run's report, reduced)
    python3 tools/dqi_profile.py reduce-heat HEAT.json summary.json   (the heat run's report, by phase)
"""
import json
import sys

SKIPPED = ("APPEND_TO_REGISTER", "REGISTER", "INFO_TAG")
TOFFOLI_LIKE = ("CCX", "CCZ", "CSWAP")


def instructions(lines):
    """(name, qubits, conditioned) for each kept instruction; block nesting resolved."""
    depth = 0
    out = []
    for line in lines:
        t = line.split()
        if not t or t[0].startswith("#") or t[0] in SKIPPED:
            continue
        single = len(t) >= 3 and t[-2] == "if"
        name = t[0]
        if name == "PUSH_CONDITION":
            depth += 1
            continue
        if name == "POP_CONDITION":
            if depth == 0:
                raise ValueError("POP_CONDITION without PUSH_CONDITION")
            depth -= 1
            continue
        body = t[1:-2] if single else t[1:]
        qubits = tuple(int(a[1:]) for a in body if a.startswith("q"))
        out.append((name, qubits, single or depth > 0))
    if depth:
        raise ValueError("unclosed PUSH_CONDITION")
    return out


def profile(lines, bins=1000):
    ins = instructions(lines)
    n = len(ins)
    bins = max(1, min(bins, n)) if n else 1
    edge = [n * k // bins for k in range(bins + 1)]
    first, last = {}, {}
    kinds = {}
    rows = [{"toffoli": 0, "toffoli_conditioned": 0, "hmr": 0, "instructions": 0} for _ in range(bins)]
    b = 0
    for i, (name, qubits, cond) in enumerate(ins):
        while i >= edge[b + 1]:
            b += 1
        r = rows[b]
        r["instructions"] += 1
        kinds[name] = kinds.get(name, 0) + 1
        if name in TOFFOLI_LIKE:
            r["toffoli_conditioned" if cond else "toffoli"] += 1
        elif name == "HMR":
            r["hmr"] += 1
        for q in qubits:
            first.setdefault(q, i)
            last[q] = i
    # live qubits per bin: the most live at any instruction in the bin (difference array)
    delta = [0] * (n + 1)
    for q in first:
        delta[first[q]] += 1
        delta[last[q] + 1] -= 1
    live, peak, peak_at = 0, 0, 0
    b = 0
    for i in range(n):
        while i >= edge[b + 1]:
            b += 1
        live += delta[i]
        rows[b]["live_max"] = max(rows[b].get("live_max", 0), live)
        if live > peak:
            peak, peak_at = live, i
    for k in range(bins):
        rows[k]["start"] = edge[k]
        rows[k].setdefault("live_max", 0)
    return {"instructions": n, "kinds": dict(sorted(kinds.items())),
            "toffoli_static": sum(r["toffoli"] for r in rows),
            "toffoli_conditioned_static": sum(r["toffoli_conditioned"] for r in rows),
            "qubits_used": len(first), "peak_live": peak, "peak_live_at": peak_at,
            "first_last": {str(q): [first[q], last[q]] for q in sorted(first)},
            "bins": rows}


def heat(lines, n, bins=200, work_group=10):
    """Toffoli-like gates and measurements per qubit group, bin by bin, in one
    streaming pass; n is the number of kept instructions (profile()'s count).

    A qubit's group is the named register it belongs to (APPEND_TO_REGISTER
    qN r, then REGISTER r "name"); qubits in no register are grouped by tens
    of their index ("work:840" holds 840 to 849). A gate is counted once in
    each group it touches. Bins are of equal instruction counts, as in
    profile(). If a register is named after a gate has used its qubits, that
    gate was counted under "work" and registers_after_gates says so."""
    bins = max(1, min(bins, n)) if n else 1
    edge = [n * k // bins for k in range(bins + 1)]
    pending, name_of, index = {}, {}, {}
    rows_t = [dict() for _ in range(bins)]
    rows_h = [dict() for _ in range(bins)]
    late = False
    i = b = 0

    def group(q):
        g = name_of.get(q) or f"work:{q - q % work_group}"
        if g not in index:
            index[g] = len(index)
        return index[g]
    for line in lines:
        t = line.split()
        if not t or t[0].startswith("#") or t[0] == "INFO_TAG":
            continue
        if t[0] == "APPEND_TO_REGISTER":
            if len(t) == 3 and t[1].startswith("q"):
                pending.setdefault(t[2], []).append(int(t[1][1:]))
            continue
        if t[0] == "REGISTER":
            if len(t) >= 3:
                late = late or (i > 0 and bool(pending.get(t[1])))
                for q in pending.get(t[1], []):
                    name_of[q] = " ".join(t[2:]).strip('"')
            continue
        if t[0] in ("PUSH_CONDITION", "POP_CONDITION"):
            continue
        if i >= n:
            raise ValueError("more instructions than n")
        while i >= edge[b + 1]:
            b += 1
        name = t[0]
        if name in TOFFOLI_LIKE or name == "HMR":
            body = t[1:-2] if (len(t) >= 3 and t[-2] == "if") else t[1:]
            row = rows_t[b] if name != "HMR" else rows_h[b]
            for g in {group(int(a[1:])) for a in body if a.startswith("q")}:
                row[g] = row.get(g, 0) + 1
        i += 1
    if i != n:
        raise ValueError(f"{i} instructions, not {n}")
    groups = sorted(index, key=index.get)
    return {"groups": groups, "bin_starts": edge[:-1], "registers_after_gates": late,
            "toffoli": [{groups[g]: c for g, c in sorted(r.items())} for r in rows_t],
            "hmr": [{groups[g]: c for g, c in sorted(r.items())} for r in rows_h]}


def phases(prof):
    """Split a decoder's profile at its scan: the longest run of bins where
    conditioned Toffoli-like gates outnumber the others (gaps of up to two
    bins allowed). Returns totals for the setup (before the first Toffoli),
    the forward part, the scan and the backward part."""
    B = prof["bins"]
    cond = [i for i, r in enumerate(B) if r["toffoli_conditioned"] > 200 and r["toffoli_conditioned"] > r["toffoli"]]
    if not cond:
        raise ValueError("no scan found")
    runs, cur = [], [cond[0]]
    for i in cond[1:]:
        if i - cur[-1] <= 3:
            cur.append(i)
        else:
            runs.append(cur)
            cur = [i]
    runs.append(cur)
    scan = max(runs, key=len)
    first = next(i for i, r in enumerate(B) if r["toffoli"] + r["toffoli_conditioned"] > 0)

    def total(lo, hi):
        rows = B[lo:hi]
        return {"bins": [lo, hi - 1], "toffoli": sum(r["toffoli"] for r in rows),
                "toffoli_conditioned": sum(r["toffoli_conditioned"] for r in rows),
                "hmr": sum(r["hmr"] for r in rows), "instructions": sum(r["instructions"] for r in rows)}
    return {"setup": total(0, first), "forward": total(first, scan[0]), "scan": total(scan[0], scan[-1] + 1),
            "backward": total(scan[-1] + 1, len(B))}


def reduce_report(report):
    """The compare run's report without per-qubit tables: hashes, verifier
    results, instruction kinds, phases, and per-bin Toffoli and HMR counts."""
    out = {"started": report.get("started"), "finished": report.get("finished"), "found": report.get("found"),
           "missing": report.get("missing"), "decoders": {}}
    for label, e in report["decoders"].items():
        p = e["profile"]
        out["decoders"][label] = {
            "verifier": e.get("verifier"), "num_qubits": e.get("num_qubits"),
            "instructions": p["instructions"], "kinds": p["kinds"], "toffoli_static": p["toffoli_static"],
            "toffoli_conditioned_static": p["toffoli_conditioned_static"], "qubits_used": p["qubits_used"],
            "peak_live": p["peak_live"], "peak_live_at": p["peak_live_at"], "phases": phases(p),
            "bins_toffoli": [r["toffoli"] for r in p["bins"]],
            "bins_toffoli_conditioned": [r["toffoli_conditioned"] for r in p["bins"]],
            "bins_hmr": [r["hmr"] for r in p["bins"]]}
    return out


def reduce_heat(report, phase_bins):
    """The heat run's report reduced to what our notes use: per heat bin,
    Toffoli-like touches and measurements on named registers ("syndrome",
    in a dqi decoder) and on unnamed ("work") qubits, the number of named
    registers touched; and totals per phase. phase_bins maps each decoder to
    its phases as profile bins (phases()); a heat bin b covers profile bins
    [b * k, (b + 1) * k), k = profile bins / heat bins, and goes to the phase
    holding its first profile bin."""
    out = {"started": report.get("started"), "finished": report.get("finished"), "found": report.get("found"), "decoders": {}}
    for label, e in report["decoders"].items():
        h = e["heat"]
        k = 1000 // len(h["toffoli"])
        rows = []
        for t, m in zip(h["toffoli"], h["hmr"]):
            rows.append({"toffoli_syndrome": sum(v for g, v in t.items() if not g.startswith("work:")),
                         "toffoli_work": sum(v for g, v in t.items() if g.startswith("work:")),
                         "hmr_syndrome": sum(v for g, v in m.items() if not g.startswith("work:")),
                         "hmr_work": sum(v for g, v in m.items() if g.startswith("work:")),
                         "registers_touched": sum(1 for g in t if not g.startswith("work:"))})
        totals = {}
        for name, (lo, hi) in phase_bins[label].items():
            sel = [r for b, r in enumerate(rows) if lo <= b * k <= hi]
            totals[name] = {f: sum(r[f] for r in sel) for f in ("toffoli_syndrome", "toffoli_work", "hmr_syndrome", "hmr_work")}
            totals[name]["heat_bins"] = [min(b for b in range(len(rows)) if lo <= b * k <= hi), max(b for b in range(len(rows)) if lo <= b * k <= hi)]
        out["decoders"][label] = {"groups": len(h["groups"]), "named_groups": sum(1 for g in h["groups"] if not g.startswith("work:")),
                                  "registers_after_gates": h["registers_after_gates"], "phases": totals, "bins": rows}
    return out


def main():
    if sys.argv[1] == "reduce-heat":
        with open(sys.argv[2]) as f:
            report = json.load(f)
        with open(sys.argv[3]) as f:
            summary = json.load(f)
        bins = {label: {k: v["bins"] for k, v in d["phases"].items()} for label, d in summary["decoders"].items()}
        print(json.dumps(reduce_heat(report, bins), indent=1))
        return
    if sys.argv[1] == "reduce":
        with open(sys.argv[2]) as f:
            print(json.dumps(reduce_report(json.load(f)), indent=1))
        return
    bins = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
    with open(sys.argv[1]) as f:
        print(json.dumps(profile(f, bins)))


if __name__ == "__main__":
    main()
