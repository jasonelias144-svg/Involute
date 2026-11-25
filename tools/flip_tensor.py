"""Flip-graph walks for shorter bilinear algorithms of any binary tensor (written by Claude).

An algorithm is a list of terms (a, b, c): bit masks for a linear form on the
left input, one on the right input, and an output vector. It computes the
tensor sum_k a_k (x) b_k (x) c_k over GF(2). The walk follows Kauers and
Moosbauer's flip graphs:
- a flip rewrites two terms that share a factor, keeping the length:
  a(x)b(x)c + a(x)b'(x)c' = a(x)(b + b')(x)c + a(x)b'(x)(c + c');
- when a flip makes a factor zero, the term disappears (a reduction), and two
  terms that agree in two factors merge into one;
- after many steps without a reduction, or when no flip exists, two terms
  are rewritten as three (Kauers and Moosbauer's "plus" transition), so the
  walk can leave a plateau. (Until 2026-11-25 the command line split one
  term in two instead, which the merge rule almost always undid at once;
  see plus().)
Every shorter algorithm found is checked against the target tensor before it
is kept; the run ends with a final check. Finding nothing is evidence, not
proof, that no shorter algorithm exists.

    python3 tools/flip_tensor.py START.json OUT.json SEED SECONDS [PLATEAU]

START.json holds {"terms": [[a, b, c], ...]} and, optionally, "dims": [nl, nr, no];
the target tensor is the one the starting terms compute.
"""
import json
import random
import sys
import time


def tensor_of(terms, no):
    """The tensor as, for each output bit r, a dict left-bit -> right-mask (sparse rows)."""
    rows = [dict() for _ in range(no)]
    for a, b, c in terms:
        r = 0
        while c:
            if c & 1:
                row = rows[r]
                aa, i = a, 0
                while aa:
                    if aa & 1:
                        row[i] = row.get(i, 0) ^ b
                    aa >>= 1
                    i += 1
            c >>= 1
            r += 1
    return [{i: m for i, m in row.items() if m} for row in rows]


class Walk:
    def __init__(self, terms, rng):
        self.rng = rng
        self.terms = {}          # id -> [a, b, c]
        self.by = ({}, {}, {})   # factor value -> set of ids, for each of the three factors
        self.next_id = 0
        for t in terms:
            self.add(*t)

    def add(self, a, b, c):
        if not (a and b and c):
            return
        # merge with a term that agrees in two factors
        for j in list(self.by[0].get(a, ())):
            ta = self.terms[j]
            if ta[1] == b:
                self.remove(j)
                self.add(a, b, ta[2] ^ c)
                return
            if ta[2] == c:
                self.remove(j)
                self.add(a, ta[1] ^ b, c)
                return
        for j in list(self.by[1].get(b, ())):
            tb = self.terms[j]
            if tb[2] == c:
                self.remove(j)
                self.add(tb[0] ^ a, b, c)
                return
        i = self.next_id
        self.next_id += 1
        self.terms[i] = [a, b, c]
        for k, v in enumerate((a, b, c)):
            self.by[k].setdefault(v, set()).add(i)

    def remove(self, i):
        t = self.terms.pop(i)
        for k, v in enumerate(t):
            s = self.by[k][v]
            s.discard(i)
            if not s:
                del self.by[k][v]

    def flip(self):
        """One random flip; returns False when no two terms share a factor."""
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
        ti, tj = self.terms[i], self.terms[j]
        o1, o2 = [x for x in range(3) if x != k]          # the two factors not shared
        if self.rng.randrange(2):
            o1, o2 = o2, o1
        new_i, new_j = list(ti), list(tj)
        new_i[o1] = ti[o1] ^ tj[o1]
        new_j[o2] = ti[o2] ^ tj[o2]
        self.remove(i)
        self.remove(j)
        self.add(*new_i)
        self.add(*new_j)
        return True

    def plus(self):
        """Split a random term in two along a random factor.

        Found 2026-11-25: the two halves agree in two factors, so add() merges
        them back at once, unless the first half has merged with another term
        first. Measured: the move changed the walk's state in 7 of 2,000 calls
        at a GF(64) plateau and in none of 2,000 on the 42-term GF(4096)
        algorithm. It is kept unchanged because recorded audits
        (tools/check_gemini_mu12.py, tools/check_gemini_towers42.py) replay
        walks that call it; new searches use plus_km."""
        i = self.rng.choice(list(self.terms))
        t = self.terms[i]
        k = self.rng.randrange(3)
        width = max(t[k].bit_length(), 1) + 2
        r = self.rng.getrandbits(width) or 1
        if r == t[k]:
            return
        self.remove(i)
        u, v = list(t), list(t)
        u[k], v[k] = r, t[k] ^ r
        self.add(*u)
        self.add(*v)

    def plus_km(self):
        """Kauers and Moosbauer's plus transition: two terms become three,
        a(x)b(x)c + a'(x)b'(x)c' = (a + a')(x)b(x)c + a'(x)(b + b')(x)c + a'(x)b'(x)(c + c'),
        with the three factors taken in a random order."""
        if len(self.terms) < 2:
            return
        i, j = self.rng.sample(sorted(self.terms), 2)
        t1, t2 = list(self.terms[i]), list(self.terms[j])
        x, y, z = self.rng.sample([0, 1, 2], 3)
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


def main():
    start, out, seed, seconds = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
    plateau = int(sys.argv[5]) if len(sys.argv) > 5 else 50000
    data = json.load(open(start))
    terms = [tuple(t) for t in data["terms"]]
    no = max(t[2].bit_length() for t in terms)
    target = tensor_of(terms, no)
    rng = random.Random(seed)
    w = Walk(terms, rng)
    best = len(w)
    best_terms = [list(t) for t in w.terms.values()]
    assert tensor_of(best_terms, no) == target
    t0, steps, since, flips_failed = time.time(), 0, 0, 0
    history = [(0.0, 0, best)]
    while time.time() - t0 < seconds:
        if not w.flip():
            w.plus_km()
            flips_failed += 1
        steps += 1
        since += 1
        n = len(w)
        if n < best:
            cand = [list(t) for t in w.terms.values()]
            if tensor_of(cand, no) == target:
                best, best_terms, since = n, cand, 0
                history.append((round(time.time() - t0, 1), steps, best))
                print(f"[{time.time() - t0:8.1f}s] step {steps}: {best} terms", flush=True)
            else:
                raise SystemExit("walk produced a wrong algorithm; stopping")
        if since > plateau and n <= best + 2:
            w.plus_km()
            since = 0
        if n > best + 12:          # wandered too far: restart from the best
            w = Walk([tuple(t) for t in best_terms], rng)
            since = 0
    final_ok = tensor_of(best_terms, no) == target
    res = {"start_terms": len(terms), "best_terms": best, "valid": final_ok, "steps": steps,
           "seconds": round(time.time() - t0, 1), "steps_per_s": round(steps / max(time.time() - t0, 1e-9)),
           "seed": seed, "plateau": plateau, "history": history, "terms": best_terms}
    json.dump(res, open(out, "w"))
    print(json.dumps({k: v for k, v in res.items() if k != "terms"}))


if __name__ == "__main__":
    main()
