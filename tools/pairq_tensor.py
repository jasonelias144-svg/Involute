"""The dqi pair query's bilinear map, from its gates (written by Claude).

Input: gate text cut out of a circuit by tools/kaggle/pairq_read.py (kmx
lines; data, never run) and the tag number of one accumulate_product call.
Three commands:

    python3 tools/pairq_tensor.py tensor CUT.kmx SEQ OUT.json
        Tracks every qubit as a linear form over GF(2) in the inputs while
        CX and SWAP act, and adds each CCX's product of its two controls'
        forms to its target. Writes the 48 x 24 x 24 tensor, after checking
        that the left and right registers return to their inputs and the
        output holds only the bilinear part.
    python3 tools/pairq_tensor.py terms CUT.kmx SEQ TENSOR.json OUT.json
        Recovers the term list (a, b, c) the call applies, and checks that
        its outer products sum to the tensor.
    python3 tools/pairq_tensor.py model TENSOR.json H
        Checks the closed form: with K = GF(2^12) (modulus 0x1053, kickmix's)
        and F = K[t]/(t^2 + t + alpha^11), x = head and N = the right input,
        D ^= x*N and Z ^= (x_1 + h*x) * N^2, where x_1 = tr(x) is the t
        coefficient of x.

The output wires are listed in increasing qubit order. In the traced calls
that puts the syndrome word Z (qubits 144-167) first and the carry D
(840-863) second; the generator's own term lists use the order D, Z. A
24-bit element is its low word (the constant coefficient) and its high word
(the t coefficient).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfield import Field  # noqa: E402


def read_ops(path, seq):
    ops, on = [], False
    for ln in open(path):
        p = ln.split()
        if not p:
            continue
        if p[0] == "INFO_TAG":
            t = ln.split('"')[1]
            if t == f"@e:{seq}":
                on = True
            elif t == f"@x:{seq}":
                break
            continue
        if on:
            ops.append((p[0], [int(x[1:]) for x in p[1:] if x[0] == "q"]))
    if not ops:
        raise SystemExit("no gates found between the tags of call %d" % seq)
    return ops


def registers(ops):
    def group(seed):
        g, changed = set(seed), True
        while changed:
            changed = False
            for o, q in ops:
                if o == "CX" and (q[0] in g) != (q[1] in g):
                    g |= set(q)
                    changed = True
        return g
    L = group({q[0] for o, q in ops if o == "CCX"})
    R = group({q[1] for o, q in ops if o == "CCX"})
    T = group({q[2] for o, q in ops if o == "CCX"})
    if (L & R) or (L & T) or (R & T):
        raise SystemExit("registers overlap")
    return sorted(L), sorted(R), sorted(T)


def run(ops, Lq, Rq, Tq):
    """Simulate symbolically; returns (term list, inputs restored, outputs clean)."""
    form = {q: 1 << i for i, q in enumerate(Lq)}
    form.update({q: 1 << i for i, q in enumerate(Rq)})
    Tset = set(Tq)
    holds = {q: 0 for q in Tq}           # term ids each output wire holds
    lin = {q: 1 << i for i, q in enumerate(Tq)}   # the output wires' own linear part
    terms = []
    for o, q in ops:
        if o == "CX":
            c, t = q
            if t in Tset:
                holds[t] ^= holds[c]
                lin[t] ^= lin[c]
            else:
                form[t] ^= form[c]
        elif o == "SWAP":
            a, b = q
            if a in Tset:
                holds[a], holds[b] = holds[b], holds[a]
                lin[a], lin[b] = lin[b], lin[a]
            else:
                form[a], form[b] = form[b], form[a]
        elif o == "CCX":
            a, b, t = q
            holds[t] ^= 1 << len(terms)
            terms.append([form[a], form[b], 0])
        else:
            raise SystemExit("unexpected gate " + o)
    for r, q in enumerate(Tq):
        m, k = holds[q], 0
        while m:
            if m & 1:
                terms[k][2] |= 1 << r
            m >>= 1
            k += 1
    restored = all(form[q] == 1 << i for i, q in enumerate(Lq)) and all(
        form[q] == 1 << i for i, q in enumerate(Rq))
    clean = all(lin[q] == 1 << i for i, q in enumerate(Tq))
    return terms, restored, clean


def tensor_of(terms, nl, nr, no):
    M = [[[0] * nr for _ in range(nl)] for _ in range(no)]
    for a, b, c in terms:
        for r in range(no):
            if c >> r & 1:
                for i in range(nl):
                    if a >> i & 1:
                        for j in range(nr):
                            if b >> j & 1:
                                M[r][i][j] ^= 1
    return M


def model(h, nbits=12):
    K = Field(nbits, 0x1053)
    beta = K.exp[11]
    lo = lambda v: v & 0xFFF
    hi = lambda v: v >> 12

    def fmul(x, y):
        p0, p2 = K.mul(lo(x), lo(y)), K.mul(hi(x), hi(y))
        p1 = K.mul(lo(x), hi(y)) ^ K.mul(hi(x), lo(y))
        return (p0 ^ K.mul(beta, p2)) | ((p1 ^ p2) << 12)

    M = [[[0] * 24 for _ in range(24)] for _ in range(48)]
    for i in range(24):
        for j in range(24):
            x, y = 1 << i, 1 << j
            d = fmul(x, y)                                         # D (the carry), second in qubit order
            z = fmul(hi(x) ^ (fmul(h, x) if h else 0), fmul(y, y))   # Z (the syndrome word), first
            for r in range(24):
                M[r][i][j] = z >> r & 1
                M[24 + r][i][j] = d >> r & 1
    return M, all(K.mul(t, t) ^ t ^ beta for t in range(4096))


def main():
    cmd = sys.argv[1]
    if cmd == "tensor":
        ops = read_ops(sys.argv[2], int(sys.argv[3]))
        Lq, Rq, Tq = registers(ops)
        terms, restored, clean = run(ops, Lq, Rq, Tq)
        M = tensor_of(terms, len(Lq), len(Rq), len(Tq))
        json.dump({"left": Lq, "right": Rq, "target": Tq, "toffolis": len(terms), "inputs_restored": restored,
                   "outputs_clean": clean, "M": M}, open(sys.argv[4], "w"))
        print(len(terms), "Toffolis;", len(Lq), len(Rq), len(Tq), "qubits; inputs restored:", restored,
              "outputs clean:", clean)
    elif cmd == "terms":
        ops = read_ops(sys.argv[2], int(sys.argv[3]))
        T = json.load(open(sys.argv[4]))
        terms, restored, clean = run(ops, T["left"], T["right"], T["target"])
        ok = tensor_of(terms, 24, 24, 48) == T["M"]
        json.dump({"terms": terms, "valid": ok}, open(sys.argv[5], "w"))
        print(len(terms), "terms; their outer products equal the tensor:", ok)
    elif cmd == "model":
        T = json.load(open(sys.argv[2]))
        M, irreducible = model(int(sys.argv[3]))
        print("t^2 + t + alpha^11 irreducible over GF(2^12):", irreducible)
        print("closed form equals the tensor:", M == T["M"])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
