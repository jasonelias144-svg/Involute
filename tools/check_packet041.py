"""Our own statevector check of ChatGPT's packet 041's measurement-erasure theorem (written by Claude).

Random XOR-AND programs t_j = l_j(z) r_j(z) over the input x and earlier t;
outputs y = L x + C t into fresh qubits. Schedule (packet 041, section 4-5):
compute all t, copy y, erase t in reverse by X-measurement with the Clifford
correction expanded as Z and CZ gates; use y coherently (CNOT y0 -> ref);
then erase y: measure it (outcome m), recompute only I (strict AND ancestors
of the ANDs that appear in outputs), apply Z on x (u = L^T m), Z on stored t
in I, and the Z/CZ expansion for marked ANDs outside I; erase I. Every
measurement outcome is drawn at random. The final state must equal the
ideal one exactly: inputs untouched, ref XORed with f0(x), all else 0.
Counts Toffolis: compute and later erase.

The packet (2026-11-24) is kept with the founder's records, not here; this
script needs nothing from it.

    python3 -I tools/check_packet041.py
"""
import numpy as np

rng = np.random.default_rng(41)

def run(n=4, A=6, k=3, trials=1):
    # wire order: x[0..n-1], ref, y[0..k-1], t[0..A-1]
    W = n + 1 + k + A
    X, REF, Y, T = list(range(n)), n, list(range(n + 1, n + 1 + k)), list(range(n + 1 + k, W))
    # program: forms are masks over wires available at that step (x and earlier t)
    prog = []
    for j in range(A):
        avail = X + T[:j]
        def form():
            m = 0
            for w in avail:
                if rng.random() < 0.4: m |= 1 << w
            return m
        prog.append((form(), form()))
    outs = []
    for i in range(k):
        m = 0
        for w in X + T:
            if rng.random() < 0.4: m |= 1 << w
        outs.append(m)
    idx = np.arange(1 << W)
    bit = lambda w: (idx >> w) & 1
    par = lambda mask: np.bitwise_count(idx & mask) & 1 if hasattr(np, "bitwise_count") else np.array([bin(v).count("1") & 1 for v in (idx & mask)])

    psi = np.zeros(1 << W, complex)
    sub = (idx >> (n + 1)) == 0                      # y and t start at 0
    psi[sub] = rng.normal(size=sub.sum()) + 1j * rng.normal(size=sub.sum())
    psi /= np.linalg.norm(psi)
    psi0 = psi.copy()
    toff = {"compute": 0, "erase": 0}

    def flip(target, cond):                        # basis permutation: target ^= cond(idx)
        nonlocal psi
        src = idx ^ (cond.astype(np.int64) << target)
        new = np.zeros_like(psi); new[src] = psi; psi = new

    def and_step(j, phase="compute"):
        l, r = prog[j]
        flip(T[j], par(l) & par(r))
        if l and r and l != r: toff[phase] += 1        # degenerate factors are free

    def xmeasure(w):
        nonlocal psi
        s = int(rng.integers(0, 2))
        b = bit(w)
        a0 = psi[b == 0]; a1 = psi[b == 1]
        new = np.zeros_like(psi); new[b == 0] = (a0 + (-1) ** s * a1) / np.sqrt(2); psi = new
        return s

    def zcz_phase(l, r):                           # (-1)^{l(z) r(z)} as Z and CZ gates
        nonlocal psi
        ph = np.zeros(len(psi), int)
        ws = range(W)
        for i in ws:
            ai, bi = l >> i & 1, r >> i & 1
            if ai & bi: ph ^= bit(i)
            for jj in ws:
                if jj <= i: continue
                c = (ai & (r >> jj & 1)) ^ ((l >> jj & 1) & bi)
                if c: ph ^= bit(i) & bit(jj)
        psi = psi * (-1.0) ** ph

    # 1. compute, copy, clean the history
    for j in range(A): and_step(j)
    for i in range(k): flip(Y[i], par(outs[i]))
    for j in reversed(range(A)):
        if xmeasure(T[j]): zcz_phase(*prog[j])
    # 2. use the output coherently
    flip(REF, bit(Y[0]))
    # 3. later erasure, pruned replay
    m = [xmeasure(Y[i]) for i in range(k)]
    tmask = sum(1 << w for w in T)
    marked = {j for j in range(A) if sum(m[i] * (outs[i] >> T[j] & 1) for i in range(k)) % 2}   # q = C^T m
    marked_any = {j for j in range(A) for i in range(k) if outs[i] >> T[j] & 1}
    parents = {j: {jj for jj in range(A) if (prog[j][0] | prog[j][1]) >> T[jj] & 1} for j in range(A)}
    I, stack = set(), [p for j in marked_any for p in parents[j]]
    while stack:
        p = stack.pop()
        if p not in I: I.add(p); stack += list(parents[p])
    for j in sorted(I): and_step(j, "erase")
    u = 0
    for i in range(k):
        if m[i]: u ^= outs[i] & ~tmask
    ph = par(u)
    for j in marked:
        if j in I: ph = ph ^ bit(T[j])
    psi = psi * (-1.0) ** ph
    for j in marked - I: zcz_phase(*prog[j])
    for j in sorted(I, reverse=True):
        if xmeasure(T[j]): zcz_phase(*prog[j])
    # ideal: ref ^= f0(x), everything else back to the start
    f0 = par(outs[0])  # evaluated on the original basis: y,t were 0 there, so only x terms... need full f0
    # compute f0(x) properly by evaluating the program classically
    x_of = idx & ((1 << n) - 1)
    tv = np.zeros((A, len(idx)), int)
    for j, (l, r) in enumerate(prog):
        z = x_of.copy()
        for jj in range(j): z |= tv[jj] << T[jj]
        tv[j] = (np.array([bin(v).count("1") & 1 for v in (z & l)]) & np.array([bin(v).count("1") & 1 for v in (z & r)]))
    z = x_of.copy()
    for jj in range(A): z |= tv[jj] << T[jj]
    f0v = np.array([bin(v).count("1") & 1 for v in (z & outs[0])])
    ideal = np.zeros_like(psi0)
    ideal[idx ^ (f0v << REF)] = psi0
    psi /= np.linalg.norm(psi)
    return abs(np.vdot(ideal, psi)), toff, len(I), A

worst = 1.0
for trial in range(60):
    A = int(rng.integers(1, 7)); k = int(rng.integers(1, 4))
    fid, toff, h, A = run(n=4, A=A, k=k)
    worst = min(worst, fid)
    assert toff["erase"] <= h <= max(A - 1, 0), (toff, h, A)
import json
print(json.dumps({"programs": 60, "seed": 41, "inputs": 4, "ands": "1 to 6", "outputs": "1 to 3",
                  "worst_overlap": round(worst, 12)}))
