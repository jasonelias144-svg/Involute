"""Random flip-graph walks for short bilinear algorithms of one factor times
several (Claude).

The map is (a, y) -> a * y with a in GF(2^d) and y = (y_1, ..., y_m) in
GF(2^d)^m: m products in GF(2^d) that share the factor a. An algorithm of
length r is a list of r triples (phi, psi, w) of bit masks: a linear form
on a, a linear form on y, and an output vector. It is valid when the XOR of
the r outer products equals the map's tensor, which is checked whenever a
shorter list is found and at the end.

The walk (after Kauers and Moosbauer's flip graphs): two terms that share a
factor are rewritten by a flip, which keeps the length; two terms that share
two factors merge, which shortens it; after many steps without progress a
term is split in two, so the walk can leave a plateau. Finding nothing is
evidence, not proof, that no shorter algorithm exists.

    python3 tools/flip_shared_factor.py D M SEED STEPS [karatsuba|schoolbook]
"""
import random
import sys

d, m, seed, steps = (int(v) for v in sys.argv[1:5])
start = sys.argv[5] if len(sys.argv) > 5 else "karatsuba"
MOD = {2: 0b111, 3: 0b1011, 4: 0b10011}[d]
N = d * m


def fmul(x, y):
    """Product in GF(2^d), modulus MOD, elements as bit masks."""
    r = 0
    for i in range(d):
        if y >> i & 1:
            r ^= x << i
    for i in range(2 * d - 2, d - 1, -1):
        if r >> i & 1:
            r ^= MOD << (i - d)
    return r


# The tensor: T[k][j] is the output mask of (unit k of a) times (unit j of y).
T = [[fmul(1 << k, 1 << (j % d)) << (d * (j // d)) for j in range(N)] for k in range(d)]


def tensor(terms):
    S = [[0] * N for _ in range(d)]
    for a, b, c in terms:
        for k in range(d):
            if a >> k & 1:
                for j in range(N):
                    if b >> j & 1:
                        S[k][j] ^= c
    return S


def karatsuba_terms():
    """One product in GF(2^d) with d + C(d, 2) terms: the products a_i b_i
    and (a_i + a_j)(b_i + b_j), then reduction modulo MOD."""
    lists = {}
    for i in range(d):
        lists.setdefault(2 * i, []).append((i,))
        for j in range(i + 1, d):
            lists.setdefault(i + j, []).extend([(i, j), (i,), (j,)])
    w = {}
    for k, lst in lists.items():
        xk = 1
        for _ in range(k):
            xk = fmul(xk, 2)
        for S in lst:
            w[S] = w.get(S, 0) ^ xk
    return [(sum(1 << i for i in S), sum(1 << i for i in S), w[S]) for S in w if w[S]]


terms = []
for copy in range(m):
    if start == "karatsuba":
        for a, b, c in karatsuba_terms():
            terms.append((a, b << (d * copy), c << (d * copy)))
    else:
        for k in range(d):
            for j in range(d):
                terms.append((1 << k, 1 << (j + d * copy), fmul(1 << k, 1 << j) << (d * copy)))
assert tensor(terms) == T


def reduce(terms):
    """Drop zero terms; merge two terms that share two factors."""
    while True:
        terms = [t for t in terms if t[0] and t[1] and t[2]]
        seen, hit = {}, None
        for idx, (a, b, c) in enumerate(terms):
            for key in ((0, a, b), (1, a, c), (2, b, c)):
                if key in seen:
                    hit = (seen[key], idx, key[0])
                    break
                seen[key] = idx
            if hit:
                break
        if not hit:
            return terms
        i, j, kind = hit
        x, y, z = terms[i]
        a, b, c = terms[j]
        terms[i] = (x, y, z ^ c) if kind == 0 else (x, y ^ b, z) if kind == 1 else (x ^ a, y, z)
        terms.pop(j)


rng = random.Random(seed)
terms = reduce(terms)
first = best = len(terms)
stale = 0
for step in range(steps):
    pos = rng.randrange(3)
    groups = {}
    for i, t in enumerate(terms):
        groups.setdefault(t[pos], []).append(i)
    pairs = [g for g in groups.values() if len(g) > 1]
    if not pairs or stale > 20000:
        i = rng.randrange(len(terms))
        which = rng.randrange(3)
        r = rng.randrange(1, 1 << [d, N, N][which])
        t1, t2 = list(terms[i]), list(terms[i])
        t1[which] ^= r
        t2[which] = r
        terms[i] = tuple(t1)
        terms.append(tuple(t2))
        terms = reduce(terms)
        stale = 0
        continue
    i, j = rng.sample(rng.choice(pairs), 2)
    p, q = rng.sample([v for v in range(3) if v != pos], 2)
    ti, tj = list(terms[i]), list(terms[j])
    ti[q] ^= tj[q]  # a.b_i.c_i + a.b_j.c_j = a.b_i.(c_i + c_j) + a.(b_i + b_j).c_j
    tj[p] ^= ti[p]
    terms[i], terms[j] = tuple(ti), tuple(tj)
    terms = reduce(terms)
    stale += 1
    if len(terms) < best:
        best = len(terms)
        assert tensor(terms) == T
        stale = 0
        print(f"step {step}: length {best}", flush=True)
assert tensor(terms) == T
print(f"d={d} m={m} seed={seed} start={start} ({first} terms) steps={steps}: shortest found {best}")
