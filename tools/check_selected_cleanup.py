#!/usr/bin/env python3
"""Independent exact audit of the emitted selected-inverse cleanup boundary.

Written independently by ChatGPT's circuit auditor. It imports neither the
emitter, its tests, the frozen closure checker, nor any existing circuit tracer.
The actual .kmx tape is interpreted twice: sparse Boolean polynomials, and
ordinary bits on a small explicitly listed population. HMR outcomes are fresh
independent variables in the symbolic interpretation.
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path


class InvalidCircuit(ValueError):
    pass


ZERO = frozenset()
ONE = frozenset({0})


def var(i):
    return frozenset({1 << i})


def plus(a, b):
    return a ^ b


def times(a, b):
    out = set()
    for x in a:
        for y in b:
            z = x | y
            if z in out:
                out.remove(z)
            else:
                out.add(z)
    return frozenset(out)


def evaluate(poly, assignment):
    return sum((assignment & m) == m for m in poly) & 1


def remainder(a, b):
    if not b:
        raise ValueError("polynomial division by zero")
    while a and a.bit_length() >= b.bit_length():
        a ^= b << (a.bit_length() - b.bit_length())
    return a


def gcd(a, b):
    while b:
        a, b = b, remainder(a, b)
    return a


class Field:
    def __init__(self, modulus):
        if type(modulus) is not int or modulus.bit_length() != 13:
            raise InvalidCircuit("expected a monic degree-12 binary modulus")
        self.modulus = modulus
        z = 2
        powers = {0: z}
        for i in range(1, 13):
            z = self.mul(z, z)
            powers[i] = z
        if powers[12] != 2 or any(gcd(powers[i] ^ 2, modulus) != 1 for i in (4, 6)):
            raise InvalidCircuit("modulus failed the degree-12 irreducibility test")

    def mul(self, a, b):
        out = 0
        while b:
            if b & 1:
                out ^= a
            b >>= 1
            a <<= 1
            if a & 4096:
                a ^= self.modulus
        return out

    def power(self, a, n):
        out = 1
        while n:
            if n & 1:
                out = self.mul(out, a)
            n >>= 1
            a = self.mul(a, a)
        return out

    def k_basis(self):
        sub8 = [a for a in range(4096) if self.power(a, 8) == a]
        sub64 = [a for a in range(4096) if self.power(a, 64) == a]
        lam = next(a for a in sub8 if self.power(a, 3) == (a ^ 1))
        zeta = next(a for a in sub64 if a not in sub8)
        basis = [self.power(lam, i) for i in range(3)]
        basis += [self.mul(x, zeta) for x in basis]
        values = [self.embed(x, basis) for x in range(64)]
        if len(set(values)) != 64 or sorted(values) != sub64:
            raise InvalidCircuit("independent tower coordinate construction failed")
        return basis, lam, zeta

    @staticmethod
    def embed(x, basis):
        out = 0
        for i, col in enumerate(basis):
            if (x >> i) & 1:
                out ^= col
        return out


@dataclass(frozen=True)
class Gate:
    op: str
    args: tuple[int, ...]
    cond: int | None = None


def index(token, prefix):
    if not token.startswith(prefix) or not token[len(prefix):].isdigit():
        raise InvalidCircuit(f"invalid {prefix} index {token!r}")
    return int(token[len(prefix):])


def parse(text):
    gates = []
    arities = {"X": 1, "Z": 1, "CX": 2, "CZ": 2, "CCX": 3,
               "CCZ": 3, "SWAP": 2, "CSWAP": 3, "NEG": 0}
    for lineno, line in enumerate(text.splitlines(), 1):
        words = line.split("#", 1)[0].split()
        if not words:
            continue
        op = words.pop(0)
        if op in {"APPEND_TO_REGISTER", "REGISTER", "QUBIT_COORDS"}:
            continue
        cond = None
        if len(words) >= 2 and words[-2] == "if":
            cond = index(words[-1], "b")
            words = words[:-2]
        if op == "PUSH_CONDITION":
            if words or cond is None:
                raise InvalidCircuit(f"bad PUSH_CONDITION at line {lineno}")
            args = ()
        elif op == "POP_CONDITION":
            if words or cond is not None:
                raise InvalidCircuit(f"bad POP_CONDITION at line {lineno}")
            args = ()
        elif op == "HMR":
            if len(words) != 2 or cond is not None:
                raise InvalidCircuit(f"conditional/invalid HMR at line {lineno}")
            args = (index(words[0], "q"), index(words[1], "b"))
        elif op in {"BIT_STORE0", "BIT_STORE1", "BIT_INVERT"}:
            if len(words) != 1:
                raise InvalidCircuit(f"bad bit operation at line {lineno}")
            args = (index(words[0], "b"),)
        elif op in arities:
            if len(words) != arities[op]:
                raise InvalidCircuit(f"bad {op} arity at line {lineno}")
            args = tuple(index(x, "q") for x in words)
            if len(set(args)) != len(args):
                raise InvalidCircuit(f"aliased {op} operands at line {lineno}")
        else:
            raise InvalidCircuit(f"unsupported opcode {op!r} at line {lineno}")
        gates.append(Gate(op, args, cond))
    return gates


def wire_roles(meta):
    w = meta["wires"]
    roles = {name: list(w[name]) for name in ("A", "B", "Fcopy", "W")}
    roles["c"] = w["c"]
    if any(len(roles[x]) != n for x, n in (("A", 12), ("B", 12), ("Fcopy", 12), ("W", 6))):
        raise InvalidCircuit("wrong selected-inverse interface widths")
    flat = [roles["c"]] + sum([roles[k] for k in ("A", "B", "Fcopy", "W")], [])
    if any(type(q) is not int or q < 0 for q in flat) or len(set(flat)) != len(flat):
        raise InvalidCircuit("wire roles must be disjoint nonnegative integer indices")
    return roles


def initial_polynomials(meta, field, basis):
    roles = wire_roles(meta)
    F = [var(i) for i in range(12)]
    W = [var(12 + i) for i in range(6)]
    c = var(18)
    G = [ZERO] * 12
    for i in range(12):
        for j in range(6):
            coeff = field.mul(field.power(1 << i, 64), basis[j])
            term = times(F[i], W[j])
            for k in range(12):
                if (coeff >> k) & 1:
                    G[k] = plus(G[k], term)
    q = {roles["c"]: c}
    for i in range(12):
        delta = times(c, plus(F[i], G[i]))
        q[roles["A"][i]] = plus(F[i], delta)
        q[roles["B"][i]] = plus(G[i], delta)
        q[roles["Fcopy"][i]] = F[i]
    for i in range(6):
        q[roles["W"][i]] = W[i]
    expected = dict(q)
    for i in range(12):
        expected[roles["A"][i]] = F[i]
        expected[roles["B"][i]] = ZERO
    return q, expected, G


def symbolic_run(gates, initial):
    q = dict(initial)
    bits = {}
    phase = ZERO
    stack = []
    measurements = 0
    max_phase_terms = 0
    for gate in gates:
        op, a = gate.op, gate.args
        if op == "PUSH_CONDITION":
            if gate.cond not in bits:
                raise InvalidCircuit("condition reads an undefined classical bit")
            stack.append(bits[gate.cond])
            continue
        if op == "POP_CONDITION":
            if not stack:
                raise InvalidCircuit("condition stack underflow")
            stack.pop()
            continue
        guard = ONE
        for item in stack:
            guard = times(guard, item)
        if gate.cond is not None:
            if gate.cond not in bits:
                raise InvalidCircuit("gate reads an undefined classical bit")
            guard = times(guard, bits[gate.cond])
        if op == "HMR":
            if guard != ONE:
                raise InvalidCircuit("measurement has a branch-dependent guard")
            m = var(19 + measurements)
            measurements += 1
            bits[a[1]] = m
            phase = plus(phase, times(m, q[a[0]]))
            q[a[0]] = ZERO
        elif op == "BIT_STORE0":
            if guard != ONE:
                raise InvalidCircuit("conditional store unsupported")
            bits[a[0]] = ZERO
        elif op == "BIT_STORE1":
            if guard != ONE:
                raise InvalidCircuit("conditional store unsupported")
            bits[a[0]] = ONE
        elif op == "BIT_INVERT":
            if a[0] not in bits:
                raise InvalidCircuit("inversion reads an undefined bit")
            bits[a[0]] = plus(bits[a[0]], guard)
        elif op in {"X", "CX", "CCX"}:
            change = guard
            for x in a[:-1]:
                change = times(change, q[x])
            q[a[-1]] = plus(q[a[-1]], change)
        elif op in {"Z", "CZ", "CCZ", "NEG"}:
            change = guard
            for x in a:
                change = times(change, q[x])
            phase = plus(phase, change)
        elif op in {"SWAP", "CSWAP"}:
            change = times(guard, plus(q[a[-2]], q[a[-1]]))
            if op == "CSWAP":
                change = times(change, q[a[0]])
            q[a[-2]] = plus(q[a[-2]], change)
            q[a[-1]] = plus(q[a[-1]], change)
        max_phase_terms = max(max_phase_terms, len(phase))
    if stack:
        raise InvalidCircuit("unclosed condition stack")
    return q, phase, measurements, max_phase_terms


def bit_run(gates, q0, outcomes):
    q, cb, stack = dict(q0), {}, []
    phase = 0
    nm = 0
    for gate in gates:
        op, a = gate.op, gate.args
        if op == "PUSH_CONDITION":
            stack.append(cb[gate.cond])
            continue
        if op == "POP_CONDITION":
            stack.pop()
            continue
        guard = all(stack) and (gate.cond is None or cb[gate.cond] == 1)
        if not guard:
            continue
        if op == "HMR":
            m = (outcomes >> nm) & 1
            nm += 1
            cb[a[1]] = m
            phase ^= m & q[a[0]]
            q[a[0]] = 0
        elif op.startswith("BIT_STORE"):
            cb[a[0]] = int(op[-1])
        elif op == "BIT_INVERT":
            cb[a[0]] ^= 1
        elif op == "X":
            q[a[0]] ^= 1
        elif op == "CX":
            q[a[1]] ^= q[a[0]]
        elif op == "CCX":
            q[a[2]] ^= q[a[0]] & q[a[1]]
        elif op == "SWAP":
            q[a[0]], q[a[1]] = q[a[1]], q[a[0]]
        elif op == "CSWAP":
            if q[a[0]]:
                q[a[1]], q[a[2]] = q[a[2]], q[a[1]]
        elif op in {"Z", "CZ", "CCZ", "NEG"}:
            v = 1
            for x in a:
                v &= q[x]
            phase ^= v
    return q, phase, nm


def checked(gates, initial, expected):
    q, phase, nm, peak = symbolic_run(gates, initial)
    wrong = [i for i in expected if q[i] != expected[i]]
    if wrong or phase:
        raise InvalidCircuit(f"wrong wires={wrong}; nonzero phase terms={len(phase)}")
    return nm, peak


def audit(meta, tape):
    if meta.get("backend") != "tower":
        raise InvalidCircuit("this independent audit covers the tower boundary")
    field = Field(meta["modulus"])
    basis, lam, zeta = field.k_basis()
    initial, expected, G = initial_polynomials(meta, field, basis)
    gates = parse(tape)
    nm, peak = checked(gates, initial, expected)
    counts = Counter(x.op for x in gates)
    # Independent bit-state execution on explicitly bounded retained values.
    ncases = 0
    outcome_masks = sorted({0, (1 << nm) - 1,
                            sum(1 << i for i in range(0, nm, 2)),
                            sum(1 << i for i in range(1, nm, 2))}
                           | {1 << i for i in range(nm)})
    for f in (0, 1, 2, 3, 17, 0x555, 0xAAA, 0xFFF):
        for w in (0, 1, 2, 63):
            g = field.mul(field.power(f, 64), field.embed(w, basis))
            for c in (0, 1):
                assignment = f | (w << 12) | (c << 18)
                q0 = {q: evaluate(p, assignment) for q, p in initial.items()}
                goal = {q: evaluate(p, assignment) for q, p in expected.items()}
                for k in range(12):
                    if evaluate(G[k], assignment) != ((g >> k) & 1):
                        raise InvalidCircuit("ANF field expansion disagrees with scalar field product")
                for mask in outcome_masks:
                    q, phase, count = bit_run(gates, q0, mask)
                    if q != goal or phase or count != nm:
                        raise InvalidCircuit("concrete bit-state check failed")
                    ncases += 1
    mutations = []
    # Removing a real correction, a real reset, or restoration must not pass.
    for label, predicate in (
        ("remove_first_CZ", lambda g: g.op == "CZ"),
        ("remove_first_Z", lambda g: g.op == "Z"),
        ("remove_last_CX", lambda g: g.op == "CX"),
    ):
        indices = [i for i, g in enumerate(gates) if predicate(g)]
        if not indices:
            continue
        idx = indices[-1] if label == "remove_last_CX" else indices[0]
        bad = gates[:idx] + gates[idx + 1:]
        try:
            checked(bad, initial, expected)
        except (InvalidCircuit, KeyError) as e:
            mutations.append({"mutation": label, "rejected": True, "reason": str(e)})
        else:
            raise InvalidCircuit(f"semantic mutation escaped rejection: {label}")
    return {
        "status": "passed", "backend": "tower",
        "field": {"modulus": field.modulus, "irreducible": True,
                  "lambda": lam, "zeta": zeta, "K_basis": basis},
        "data_variables": 19, "measurement_variables": nm,
        "symbolic_domain": "all retained Fcopy[12], W[6], c and all HMR outcomes",
        "final_phase_polynomial": [], "all_output_identities_exact": True,
        "maximum_intermediate_phase_terms": peak,
        "gate_counts": dict(sorted(counts.items())),
        "toffoli_class_gates": sum(counts[x] for x in ("CCX", "CCZ", "CSWAP")),
        "concrete_retained_inputs": 64, "concrete_outcome_patterns": len(outcome_masks),
        "concrete_branch_checks": ncases, "semantic_mutations": mutations,
        "non_claims": ["No official Kickmix verifier or Kaggle score was run.",
                       "Only the frozen cleanup boundary is audited; the full decoder is not reverified here.",
                       "An exact local identity does not certify the original decoder's promised input domain."]
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--metadata", type=Path, required=True)
    p.add_argument("--tape", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    report = audit(json.loads(a.metadata.read_text()), a.tape.read_text())
    report["input_hashes"] = {str(x): hashlib.sha256(x.read_bytes()).hexdigest()
                              for x in (a.metadata, a.tape)}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"status": report["status"], "measurement_variables": report["measurement_variables"],
                      "concrete_branch_checks": report["concrete_branch_checks"],
                      "toffoli_class_gates": report["toffoli_class_gates"]}))


if __name__ == "__main__":
    main()
