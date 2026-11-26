"""Compile a reversible 8-bit chemistry batch transition (Codex, Stage 6 follow-up).

The Stage 6 ANF is for the XOR difference between two adjacent batches. Some
address products are already present as bit 6 XOR bit 7 in BOTH batches.
Copy such a product before changing any output and erase the copy from the
new words. The same circuit implements the return trip. The address-only
control works for arbitrary target words; the specialized circuit assumes
the proved parities. All comparisons are on the fixed table.
"""
from __future__ import annotations

from collections import defaultdict
from itertools import combinations

import numpy as np

from . import loader_anf as anf
from .build import Builder


def select_plans(before, after, cap=128):
    """Return (control, specialized plan, used product-to-word map)."""
    if (before.dtype != np.uint8 or after.dtype != np.uint8 or before.ndim != 2
            or before.shape != after.shape or min(before.shape) < 1):
        raise ValueError("expected matching, nonempty (address, word) uint8 arrays")
    rows, words = before.shape
    n = max(1, (rows - 1).bit_length())
    addr = np.arange(rows)
    parity = ((before >> 6) ^ (before >> 7)) & 1
    after_parity = ((after >> 6) ^ (after >> 7)) & 1
    witnesses = {}
    for i, j in combinations(range(n), 2):
        mask = (1 << i) | (1 << j)
        product = (addr & mask) == mask
        for w in range(words):
            if np.array_equal(parity[:, w], product) and np.array_equal(after_parity[:, w], product):
                witnesses[mask] = w
                break

    coef = anf.anf(anf.complete(anf.word_bits(before ^ after, 8), n))
    control = best = None
    best_used = {}
    best_cost = None
    sizes = tuple(sorted({min(n, 5), min(n, 6)}))
    for p in anf.splits(coef, n, sizes):
        if p.qubits > cap:
            continue
        if control is None or p.toffoli < control.toffoli:
            control = p
        used = {}
        for bits, masks in ((p.low, p.need_low), (p.high, p.need_high)):
            for local in masks:
                if local.bit_count() == 2:
                    m = anf._sub(bits, local)
                    if m in witnesses:
                        used[m] = witnesses[m]
        # Snapshot wires stay live until the end; this is a conservative cap.
        if p.qubits + len(used) > cap:
            used = {}
        cost = p.toffoli - len(used)
        if best_cost is None or cost < best_cost:
            best, best_cost, best_used = p, cost, used
    if control is None:
        raise ValueError("no split fits the cap")
    return control, best, best_used


def emit(plan, words, witnesses):
    """Materialize the priced ANF, with depth-first reuse of high-product wires."""
    b = Builder()
    addr = b.alloc(plan.n)
    b.register("selection", addr)
    targets = []
    for j in range(words):
        qs = b.alloc(8)
        b.register(f"word_{j}", qs)
        targets.extend(qs)

    saved = {}
    def copy_parity(word, wire):
        b.cx(targets[8 * word + 6], wire)
        b.cx(targets[8 * word + 7], wire)

    for mask, word in witnesses.items():
        [wire] = b.alloc()
        copy_parity(word, wire)
        saved[mask] = wire

    def product(bits, local, wires):
        top = local.bit_length() - 1
        a, c = wires[local ^ (1 << top)], addr[bits[top]]
        mask = anf._sub(bits, local)
        if mask in saved:
            return saved[mask]
        return b.and_(a, c)

    def erase(bits, local, wires):
        if anf._sub(bits, local) not in saved:
            top = local.bit_length() - 1
            b.unand(wires[local], wires[local ^ (1 << top)], addr[bits[top]])

    low = {1 << i: addr[bit] for i, bit in enumerate(plan.low)}
    for m in plan.need_low:
        low[m] = product(plan.low, m, low)

    def xor_low(mask, target):
        if mask & 1:
            b.x(target)
        for term in anf._bits(mask & ~1):
            b.cx(low[term], target)

    if 0 in plan.terms:
        for target, row in zip(targets, plan.terms[0][0]):
            xor_low(row, target)

    children = defaultdict(list)
    for m in plan.need_high:
        children[m ^ (1 << (m.bit_length() - 1))].append(m)
    high = {1 << i: addr[bit] for i, bit in enumerate(plan.high)}

    def visit(m):
        if m in plan.terms:
            rows, basis, expr = plan.terms[m]
            for target, row in zip(targets, rows):
                if row & 1:
                    b.cx(high[m], target)
            for i, row in enumerate(basis):
                [parity] = b.alloc()
                xor_low(row, parity)
                wire = b.and_(high[m], parity)
                for target, coefficients in zip(targets, expr):
                    if coefficients & (1 << i):
                        b.cx(wire, target)
                b.unand(wire, high[m], parity)
                xor_low(row, parity)
                b.release([parity])
        for child in children[m]:
            high[child] = product(plan.high, child, high)
            visit(child)
            erase(plan.high, child, high)
            del high[child]

    for root in tuple(high):
        visit(root)
    for m in reversed(plan.need_low):
        erase(plan.low, m, low)
    for mask, wire in saved.items():
        copy_parity(witnesses[mask], wire)
        b.release([wire])
    return b
