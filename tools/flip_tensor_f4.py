"""Flip-graph walks over F4 for multiplication in F_{4^n} (written by Claude).

The same walk as tools/flip_tensor.py, over F4 = {0, 1, w, w^2} instead of
F2, so that the scalars matter:
- a term is a (x) b (x) c, with a and b scaled so that their first nonzero
  coordinate is 1 (the scalar lives in c);
- a flip rewrites two terms that share a factor (up to a scalar), for a
  random lambda in F4*:  a(x)b1(x)c1 + a(x)b2(x)c2
                       = a(x)(b1 + lambda b2)(x)c1 + a(x)b2(x)(c2 + lambda c1);
- terms that agree in two factors merge, and zero terms disappear (a
  reduction);
- after many steps without a reduction, or when no flip exists, two terms
  are rewritten as three (Kauers and Moosbauer's "plus" transition), so the
  walk can leave a plateau.
Every shorter algorithm found is checked against the target tensor before it
is kept, and the run ends with a final check. Finding nothing is evidence,
not proof, that no shorter algorithm exists.

Vectors over F4 are packed two bits a coordinate (coordinate i in bits 2i,
2i + 1), F4 as F2[w]/(w^2 + w + 1) with w = 2 and w^2 = 3.

    python3 tools/flip_tensor_f4.py N START OUT SEED SECONDS [PLATEAU]

N is the extension degree; START is "schoolbook", "p1" (for N = 6: the
14-product algorithm on P^1/F4 of tools/check_gemini_towers42.py) or a JSON file with
{"terms": [[a, b, c], ...]} in this packing; the target is multiplication
in F4[X]/P for the first irreducible P of degree N (as in
tools/check_gemini_towers42.py).
"""
import json
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfield import Field  # noqa: E402

K4 = Field(2, 0b111)
INV = {1: 1, 2: 3, 3: 2}


class Vec:
    """Scalar multiples and normal forms of packed F4-vectors of length n."""
    def __init__(self, n):
        self.n = n
        size = 1 << (2 * n)
        self.scale = {s: [0] * size for s in (1, 2, 3)}
        self.lead = [0] * size
        for v in range(size):
            for s in (1, 2, 3):
                w = 0
                for i in range(n):
                    w |= K4.mul(s, (v >> (2 * i)) & 3) << (2 * i)
                self.scale[s][v] = w
            for i in range(n):
                c = (v >> (2 * i)) & 3
                if c:
                    self.lead[v] = c
                    break

    def norm(self, v):
        """(u, s) with v = s * u and u's first nonzero coordinate 1; (0, 0) for v = 0."""
        s = self.lead[v]
        return (self.scale[INV[s]][v], s) if s else (0, 0)


def target_tensor(terms, n, V):
    """T[(i, j)] = sum over terms of a_i b_j c, as a packed vector."""
    T = {}
    for a, b, c in terms:
        for i in range(n):
            ai = (a >> (2 * i)) & 3
            if not ai:
                continue
            for j in range(n):
                bj = (b >> (2 * j)) & 3
                if bj:
                    T[(i, j)] = T.get((i, j), 0) ^ V.scale[K4.mul(ai, bj)][c]
    return {k: v for k, v in T.items() if v}


class Walk:
    def __init__(self, terms, V, rng):
        self.V, self.rng = V, rng
        self.terms = {}
        self.by = ({}, {}, {})          # a -> ids, b -> ids, normalized c -> ids
        self.next_id = 0
        for t in terms:
            self.add(*t)

    def _index(self, i, a, b, c):
        cn = self.V.norm(c)[0]
        for k, v in enumerate((a, b, cn)):
            self.by[k].setdefault(v, set()).add(i)

    def remove(self, i):
        a, b, c = self.terms.pop(i)
        cn = self.V.norm(c)[0]
        for k, v in enumerate((a, b, cn)):
            s = self.by[k][v]
            s.discard(i)
            if not s:
                del self.by[k][v]

    def add(self, A, B, C):
        """Add the term A (x) B (x) C (any scaling), merging where two factors agree."""
        V = self.V
        a, sa = V.norm(A)
        b, sb = V.norm(B)
        if not (a and b and C):
            return
        c = V.scale[K4.mul(sa, sb)][C]
        cn, cs = V.norm(c)
        for j in list(self.by[0].get(a, ())):
            ta = self.terms[j]
            if ta[1] == b:                                   # same a, b: add the c's
                self.remove(j)
                self.add(a, b, ta[2] ^ c)
                return
            jn, js = V.norm(ta[2])
            if jn == cn:                                     # same a, c up to a scalar
                self.remove(j)
                # a (x) b (x) cs cn + a (x) b' (x) js cn = a (x) (cs b + js b') (x) cn
                self.add(a, V.scale[cs][b] ^ V.scale[js][ta[1]], cn)
                return
        for j in list(self.by[1].get(b, ())):
            tb = self.terms[j]
            jn, js = V.norm(tb[2])
            if jn == cn:                                     # same b, c up to a scalar
                self.remove(j)
                self.add(V.scale[cs][a] ^ V.scale[js][tb[0]], b, cn)
                return
        i = self.next_id
        self.next_id += 1
        self.terms[i] = (a, b, c)
        self._index(i, a, b, c)

    def flip(self):
        k = self.rng.randrange(3)
        groups = [s for s in self.by[k].values() if len(s) > 1]
        if not groups:
            for k in range(3):
                groups = [s for s in self.by[k].values() if len(s) > 1]
                if groups:
                    break
            else:
                return False
        i, j = self.rng.sample(sorted(self.rng.choice(groups)), 2)
        (a1, b1, c1), (a2, b2, c2) = self.terms[i], self.terms[j]
        lam = self.rng.choice((1, 2, 3))
        S = self.V.scale
        self.remove(i)
        self.remove(j)
        if k == 2:                                           # c's proportional: write both with c1
            n1, s1 = self.V.norm(c1)
            n2, s2 = self.V.norm(c2)
            A2 = S[K4.mul(s2, INV[s1])][a2]                  # T2 = A2 (x) b2 (x) c1
            if self.rng.randrange(2):
                self.add(a1 ^ S[lam][A2], b1, c1)
                self.add(A2, b2 ^ S[lam][b1], c1)
            else:
                self.add(a1, b1 ^ S[lam][b2], c1)
                self.add(A2 ^ S[lam][a1], b2, c1)
        elif k == 0:                                         # same a
            if self.rng.randrange(2):
                self.add(a1, b1 ^ S[lam][b2], c1)
                self.add(a1, b2, c2 ^ S[lam][c1])
            else:
                self.add(a1, b1, c1 ^ S[lam][c2])
                self.add(a1, b2 ^ S[lam][b1], c2)
        else:                                                # same b
            if self.rng.randrange(2):
                self.add(a1 ^ S[lam][a2], b1, c1)
                self.add(a2, b1, c2 ^ S[lam][c1])
            else:
                self.add(a1, b1, c1 ^ S[lam][c2])
                self.add(a2 ^ S[lam][a1], b1, c2)
        return True

    def plus(self):
        """Kauers and Moosbauer's plus transition: two terms become three,
        a(x)b(x)c + a'(x)b'(x)c' = (a + a')(x)b(x)c + a'(x)(b + b')(x)c + a'(x)b'(x)(c + c')
        (characteristic 2), with the three factors taken in a random order. (Splitting one
        term in two is almost always undone at once: the halves agree in two factors and
        merge; see plus() in tools/flip_tensor.py.)"""
        if len(self.terms) < 2:
            return
        i, j = self.rng.sample(sorted(self.terms), 2)
        t1, t2 = list(self.terms[i]), list(self.terms[j])
        p = [0, 1, 2]
        self.rng.shuffle(p)
        x, y, z = p
        self.remove(i)
        self.remove(j)
        u, v, w = [0] * 3, [0] * 3, [0] * 3
        u[x], u[y], u[z] = t1[x] ^ t2[x], t1[y], t1[z]
        v[x], v[y], v[z] = t2[x], t1[y] ^ t2[y], t1[z]
        w[x], w[y], w[z] = t2[x], t2[y], t1[z] ^ t2[z]
        for t in (u, v, w):
            self.add(*t)

    def __len__(self):
        return len(self.terms)


def field_setup(n):
    """The first irreducible P of degree n over F4 and schoolbook terms for F4[X]/P."""
    import check_gemini_towers42 as C
    P = C.first_irreducible(K4, n)
    mul = C.ext_mul(K4, P)
    terms = []
    for i in range(n):
        for j in range(n):
            terms.append((1 << (2 * i), 1 << (2 * j), mul(1 << (2 * i), 1 << (2 * j))))
    return P, terms


def p1_start():
    """The 14-product algorithm for F_{4^6} on P^1/F4 (tools/check_gemini_towers42.py), packed."""
    import check_gemini_towers42 as C
    K, P, quads, Q, outer = C.p1_f4_outer()
    assert P == field_setup(6)[0]
    pack = lambda v: sum(x << (2 * i) for i, x in enumerate(v))     # noqa: E731
    return [(pack(a), pack(b), pack(c)) for a, b, c in outer]


def run(n, start_terms, seed, seconds, plateau=50000, log=print, max_steps=None):
    V = Vec(n)
    P, school = field_setup(n)
    target = target_tensor(school, n, V)
    terms = start_terms if start_terms is not None else school
    assert target_tensor(terms, n, V) == target, "the start does not compute the target"
    rng = random.Random(seed)
    w = Walk(terms, V, rng)
    best, best_terms = len(w), list(w.terms.values())
    assert target_tensor(best_terms, n, V) == target
    t0, steps, since = time.time(), 0, 0
    history = [(0.0, 0, best)]
    while time.time() - t0 < seconds and (max_steps is None or steps < max_steps):
        if not w.flip():
            w.plus()
        steps += 1
        since += 1
        L = len(w)
        if L < best:
            cand = list(w.terms.values())
            if target_tensor(cand, n, V) != target:
                raise SystemExit("walk produced a wrong algorithm; stopping")
            best, best_terms, since = L, cand, 0
            history.append((round(time.time() - t0, 1), steps, best))
            log(f"[{time.time() - t0:8.1f}s] step {steps}: {best} terms")
        if since > plateau and L <= best + 2:
            w.plus()
            since = 0
        if L > best + 12:
            w = Walk(best_terms, V, rng)
            since = 0
    ok = target_tensor(best_terms, n, V) == target
    return dict(n=n, modulus=P, start_terms=len(terms), best_terms=best, valid=ok, steps=steps,
                seconds=round(time.time() - t0, 1), seed=seed, plateau=plateau, history=history,
                terms=[list(t) for t in best_terms])


def main():
    n, start, out, seed, seconds = int(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4]), float(sys.argv[5])
    plateau = int(sys.argv[6]) if len(sys.argv) > 6 else 50000
    if start == "schoolbook":
        terms = None
    elif start == "p1":
        assert n == 6, "the P^1 start is for n = 6"
        terms = p1_start()
    else:
        terms = [tuple(t) for t in json.load(open(start))["terms"]]
    res = run(n, terms, seed, seconds, plateau, log=lambda s: print(s, flush=True))
    json.dump(res, open(out, "w"))
    print(json.dumps({k: v for k, v in res.items() if k != "terms"}))


if __name__ == "__main__":
    main()
