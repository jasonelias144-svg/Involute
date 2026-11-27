"""Independent local comparator reproducer supplied for Claude's handoff.

Run from Involute 57f336f6764707a1410b2a9f87c5721a7925fefd with PYTHONPATH=.
The single generated KMX file is written in the working directory.
"""

import hashlib
import inspect
import json
from fractions import Fraction
from pathlib import Path

import numpy as np

from vqcc import bitsim as bs
from vqcc import invsqrt_v1 as v
from vqcc.kmx import parse_lines


def edit(b, r, d, s, one):
    w = len(d)
    assert w == 26
    n = r[w]
    a = b.alloc(5)
    h = b.alloc(5)
    sources = r[w - 4:w]
    divisors = d[w - 3:w]
    for src, dst in zip(sources, a):
        b.cx(src, dst)
        b.cx(n, dst)
    for src, dst in zip(divisors, h):
        b.cx(src, dst)
    b.sub(a, h)
    q = h[-1]  # Borrow. Set exactly when a > h.
    b.cx(n, q)
    b.x(q)
    b.z_pow(q, Fraction(-1, 1 << 34))
    b.x(q)
    b.cx(n, q)
    b.add(a, h)
    for src, dst in zip(divisors, h):
        b.cx(src, dst)
    for src, dst in zip(sources, a):
        b.cx(n, dst)
        b.cx(src, dst)
    b.release(h)
    b.release(a)


def emit():
    src = inspect.getsource(v.build)
    center = "b.z_pow(one, Fraction(-1, 2 ** steps))"
    assert src.count(center) == 1
    ns = dict(vars(v))
    exec(src.replace(center, "b.z_pow(one, Fraction(-1, 2 ** (steps+1)))"), ns)
    return ns["build"](14, 34, phase_edit=edit)


def main():
    b = emit()
    kmx = b.to_kmx()
    digest = hashlib.sha256(kmx.encode()).hexdigest()
    assert digest == "57891fd984a5bdc9147405374ea9e02b91eae82e37e9495dbc284b85c9cf8fcb"
    assert len(kmx.encode()) == 461041
    ops = parse_lines(kmx.splitlines())
    xs = np.array([1, 307, 1048577, 1075369, 2369753, 3133452], dtype=np.uint64)
    st = bs.State(ops, b.num_qubits, xs, outcomes="random", seed=405).run(count=True)
    assert (st.register(0, 22) == xs).all() and not st.q[22:].any() and not st.bad_reset.any()
    counts = dict(qubits=b.num_qubits, toffolis=int(st.toffolis[0]),
                  t_gates=int(st.t_gates[0]), rotations=int(st.rotations[0]))
    for name in ("toffolis", "t_gates", "rotations"):
        assert np.all(getattr(st, name)[:len(xs)] == counts[name])
    print(json.dumps(dict(sha256=digest, bytes=len(kmx.encode()), instructions=len(b.lines),
                          counts=counts)), flush=True)
    Path("invsqrt-14-34-terminal-comparator.kmx").write_text(kmx)
    for outcome in ("zero", "one", "random"):
        err, tol, clean = bs.invsqrt_errors(ops, b.num_qubits, outcomes=outcome, seed=1975)
        summary = bs.summarize(err, tol, counts["rotations"])
        margin = round(summary["min_margin_turns"] * 2**64)
        print(json.dumps(dict(outcome=outcome, clean=clean, min_margin=margin,
                              score=bs.invsqrt_cost(counts, summary)["score"], **summary)), flush=True)
        assert clean and summary["failing_inputs"] == 0 and margin == 126762483


if __name__ == "__main__":
    main()
