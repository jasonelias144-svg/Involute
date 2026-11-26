"""A block lookup that shares short one-hot address flags across target bits.

The low address wires need not be contiguous. For each high address, factor
the 40-bit output differences over GF(2). One controlled parity of low flags
then supplies a whole basis vector of outputs. All flags depend on address
alone, so the same emitted circuit XORs the table into arbitrary word values.
"""
from itertools import combinations

from .build import Builder
from .loader_anf import _bits, _sub, basis


def blocks(rows, n, low):
    """Group packed output words by high address and then by low address."""
    high = tuple(i for i in range(n) if i not in low)
    offsets = [_sub(low, i) for i in range(1 << len(low))]
    groups = []
    for i in range(1 << len(high)):
        start = _sub(high, i)
        if start >= len(rows):
            break
        groups.append([rows[start | offset] for offset in offsets if (start | offset) < len(rows)])
    return groups


def residuals(group, anchor):
    """Remove the common low-only function and the high-only constant."""
    constant = group[0] ^ anchor[0]
    return constant, [value ^ anchor[i] ^ constant for i, value in enumerate(group)]


def anchor_lower_bound(groups):
    """Lower-bound the sum of block ranks for any common low-only function.

    Center each block at its first row. On the low indices both blocks
    specify, XOR cancels the common anchor. Rank subadditivity bounds the
    cost of the pair. Each matching counts every block at most once.
    """
    def pair_rank(left, right):
        center = left[0] ^ right[0]
        differences = [a ^ b ^ center for a, b in zip(left, right)]
        return len(basis(differences)[0])

    half = len(groups) // 2
    first, last = groups[:half], groups[len(groups) - half:]
    matchings = (zip(groups[::2], groups[1::2]), zip(first, last), zip(first, reversed(last)))
    return max(sum(pair_rank(left, right) for left, right in pairs) for pairs in matchings)


def search(rows, n, word_count, cap=128):
    """Price every selection of 2..6 address bits (one bit on tiny tables).

    Compare a zero anchor with the first high-address block as a common term.
    Reachable low indices are prefixes for every high address.
    """
    choices = []
    best = None
    for width in range(min(2, n), min(6, n) + 1):
        prepared = (1 << width) - 1 - width
        width_best = None
        width_bound = None
        tried = 0
        for low in combinations(range(n), width):
            groups = blocks(rows, n, low)
            high_gates = max(0, len(groups) - 2)
            depth = max(0, (len(groups) - 1).bit_length() - 1)
            qubit_bound = n + 8 * word_count + prepared + depth + 2
            if qubit_bound > cap:
                continue
            bound = prepared + high_gates + anchor_lower_bound(groups)
            width_bound = bound if width_bound is None else min(width_bound, bound)
            for anchor_name in ('zero', 'first'):
                anchor = groups[0] if anchor_name == 'first' else [0] * len(groups[0])
                products = sum(len(basis(residuals(group, anchor)[1])[0]) for group in groups)
                # With only one group the parity can be copied unconditionally.
                if len(groups) == 1:
                    products = 0
                cost = prepared + high_gates + products
                tried += 1
                order = (cost, qubit_bound, low, anchor_name)
                if best is None or order < best[0]:
                    best = (order, {'selector_bits': list(low), 'anchor': anchor_name,
                                    'low_flag_toffolis': prepared, 'high_decode_toffolis': high_gates,
                                    'controlled_parity_toffolis': products, 'qubit_bound': qubit_bound,
                                    'toffolis': cost})
                width_best = cost if width_best is None else min(width_best, cost)
        choices.append({'selector_width': width, 'plans_priced': tried, 'best_toffolis': width_best,
                        'any_anchor_lower_bound': width_bound})
    if best is None:
        raise ValueError('no selector plan within qubit cap')
    return best[1], choices


def emit(rows, n, word_count, low, anchor_name):
    high = tuple(i for i in range(n) if i not in low)
    groups = blocks(rows, n, low)
    b = Builder()
    addr = b.alloc(n)
    b.register('selection', addr)
    targets = []
    for j in range(word_count):
        word = b.alloc(8)
        b.register(f'word_{j}', word)
        targets.extend(word)

    # Build every nonconstant low monomial. In this basis the linear
    # superset transform turns them into the disjoint equality flags [low=i].
    end = 1 << len(low)
    flags = {1 << j: addr[bit] for j, bit in enumerate(low)}
    for mask in range(1, end):
        if mask not in flags:
            last = mask & -mask
            flags[mask] = b.and_(flags[mask ^ last], flags[last])

    def transform(bits):
        for j in bits:
            bit = 1 << j
            for mask in range(1, end):
                if not mask & bit:
                    b.cx(flags[mask | bit], flags[mask])

    def write_mask(control, value):
        for j in _bits(value):
            if control is None:
                b.x(targets[j])
            else:
                b.cx(control, targets[j])

    transform(range(len(low)))
    anchor = groups[0] if anchor_name == 'first' else [0] * len(groups[0])
    write_mask(None, anchor[0])
    for i in range(1, len(anchor)):
        write_mask(flags[i], anchor[i] ^ anchor[0])

    def leaf(index, control):
        constant, rows_low = residuals(groups[index], anchor)
        write_mask(control, constant)
        vectors, expressions = basis(rows_low)
        for j, vector in enumerate(vectors):
            selected = [flags[i] for i, e in enumerate(expressions) if e >> j & 1]
            [parity] = b.alloc()
            for wire in selected:
                b.cx(wire, parity)
            if control is None:
                write_mask(parity, vector)
            else:
                product = b.and_(control, parity)
                write_mask(product, vector)
                b.unand(product, control, parity)
            for wire in selected:
                b.cx(wire, parity)
            b.release([parity])

    b.unary_iteration([addr[i] for i in high], len(groups), leaf)
    transform(reversed(range(len(low))))
    for mask in reversed(range(1, end)):
        last = mask & -mask
        if mask != last:
            b.unand(flags[mask], flags[mask ^ last], flags[last])
    return b
