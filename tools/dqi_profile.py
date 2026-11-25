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


def main():
    bins = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
    with open(sys.argv[1]) as f:
        print(json.dumps(profile(f, bins)))


if __name__ == "__main__":
    main()
