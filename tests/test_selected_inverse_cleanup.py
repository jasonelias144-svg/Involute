"""Actual emitted-gate checks for selected inverse cleanup.

Written by ChatGPT for Involute. All 4,096 field inputs and both selector
values run in parallel as exact Python integer bit lanes. Measurement
patterns are finite tests; the separate polynomial audit covers every
outcome of the changed boundary.
"""
from collections import Counter
from functools import lru_cache
import random
import unittest

from vqcc.build import Builder
from vqcc.gf_tower import TowerInverse


LANES = 8192
ALL = (1 << LANES) - 1


@lru_cache(maxsize=1)
def input_columns():
    return tuple(sum(1 << lane for lane in range(LANES) if lane >> i & 1)
                 for i in range(13))


def execute(lines, nq, initial, pattern):
    """Independent integer-lane interpreter for the gates in this fixture."""
    q = [0] * nq
    for wire, values in initial.items():
        q[wire] = values
    bits, stack, phase = {}, [ALL], 0
    rng = random.Random(1917 if pattern == 'random-1' else 9473)
    for line in lines:
        tokens = line.split()
        if not tokens or tokens[0].startswith('#'):
            continue
        condition = None
        if len(tokens) >= 3 and tokens[-2] == 'if':
            condition = int(tokens[-1][1:])
            tokens = tokens[:-2]
        gate = tokens[0]
        args = [int(token[1:]) for token in tokens[1:]]
        active = stack[-1]
        if condition is not None:
            active &= bits[condition]
        if gate == 'PUSH_CONDITION':
            stack.append(active)
        elif gate == 'POP_CONDITION':
            if len(stack) == 1:
                raise AssertionError('unbalanced condition stack')
            stack.pop()
        elif gate == 'X':
            q[args[0]] ^= active
        elif gate == 'CX':
            q[args[1]] ^= active & q[args[0]]
        elif gate == 'CCX':
            q[args[2]] ^= active & q[args[0]] & q[args[1]]
        elif gate in ('SWAP', 'CSWAP'):
            if gate == 'CSWAP':
                active &= q[args[0]]
                args = args[1:]
            difference = (q[args[0]] ^ q[args[1]]) & active
            q[args[0]] ^= difference
            q[args[1]] ^= difference
        elif gate in ('Z', 'CZ', 'CCZ'):
            for wire in args:
                active &= q[wire]
            phase ^= active
        elif gate == 'HMR':
            outcome = 0 if pattern == 'zero' else ALL if pattern == 'one' else rng.getrandbits(LANES)
            phase ^= active & outcome & q[args[0]]
            q[args[0]] &= ALL ^ active
            bits[args[1]] = (bits.get(args[1], 0) & (ALL ^ active)) | (outcome & active)
        elif gate == 'NEG':
            phase ^= active
        else:
            raise AssertionError(f'unsupported gate {gate}')
    if len(stack) != 1:
        raise AssertionError('unterminated condition stack')
    return q, phase


def inverse_fixture(selected):
    b = Builder()
    a, out, control = b.alloc(12), b.alloc(12), b.alloc(1)[0]
    inv = TowerInverse(b, a, out)
    for x, y in zip(a, out):
        b.cswap(control, x, y)
    selection_end = len(b.lines)
    if selected:
        inv.close_selected(control)
    else:
        for x, y in zip(a, out):
            b.cswap(control, x, y)
        inv.close()
    return b, a, out, control, selection_end


def multiply(a, b):
    value = 0
    while b:
        if b & 1:
            value ^= a
        a <<= 1
        b >>= 1
        if a & 4096:
            a ^= 4179
    return value


@lru_cache(maxsize=1)
def inverse_values():
    result = []
    for value in range(4096):
        power, exponent, out = value, 4094, 1
        while exponent:
            if exponent & 1:
                out = multiply(out, power)
            power = multiply(power, power)
            exponent >>= 1
        result.append(out)
    return tuple(result)


class SelectedInverseCleanupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = inverse_fixture(False)
        cls.candidate = inverse_fixture(True)

    def initial(self, fixture):
        _, a, _, control, _ = fixture
        columns = input_columns()
        return dict(zip(a + [control], columns))

    def test_selected_values_cover_the_whole_field(self):
        b, a, out, control, boundary = self.candidate
        q, phase = execute(b.lines[:boundary], b.num_qubits,
                           self.initial(self.candidate), 'random-1')
        self.assertEqual(phase, 0)
        self.assertEqual(q[control], input_columns()[12])
        inverse = inverse_values()
        for bit in range(12):
            expected_a = sum(1 << lane for lane in range(LANES)
                             if (inverse[lane & 4095] if lane >> 12 else lane) >> bit & 1)
            expected_b = sum(1 << lane for lane in range(LANES)
                             if (lane if lane >> 12 else inverse[lane]) >> bit & 1)
            self.assertEqual(q[a[bit]], expected_a)
            self.assertEqual(q[out[bit]], expected_b)

    def test_all_inputs_restore_values_workspace_and_phase(self):
        for name, fixture in [('baseline', self.baseline), ('candidate', self.candidate)]:
            b, a, out, control, _ = fixture
            initial = self.initial(fixture)
            for pattern in ('zero', 'one', 'random-1', 'random-2'):
                with self.subTest(circuit=name, outcomes=pattern):
                    q, phase = execute(b.lines, b.num_qubits, initial, pattern)
                    self.assertEqual(phase, 0)
                    self.assertEqual(q, [initial.get(wire, 0) for wire in range(b.num_qubits)])
                    self.assertEqual(b.live, set(a + out + [control]))

    def test_emitted_cost_and_allocation(self):
        old, new = self.baseline[0], self.candidate[0]
        before = Counter(line.split()[0] for line in old.lines)
        after = Counter(line.split()[0] for line in new.lines)
        self.assertEqual(before['CSWAP'] - after['CSWAP'], 12)
        self.assertEqual(before['CCX'], after['CCX'])
        self.assertEqual(before['CCZ'], after['CCZ'])
        self.assertEqual(after['HMR'] - before['HMR'], 12)
        self.assertEqual(new.num_qubits, old.num_qubits)
        self.assertEqual(new.live, old.live)
        self.assertEqual(new.free, old.free)

    def test_missing_selector_correction_is_detected(self):
        b, _, _, control, start = self.candidate
        lines = list(b.lines)
        index = next(i for i in range(start, len(lines))
                     if lines[i].startswith(f'CZ q{control} '))
        del lines[index]
        _, phase = execute(lines, b.num_qubits, self.initial(self.candidate), 'one')
        self.assertNotEqual(phase, 0)

    def test_no_output_rejected_before_emitting(self):
        inv = TowerInverse.__new__(TowerInverse)
        inv.out = None
        with self.assertRaisesRegex(ValueError, 'requires an inverse output'):
            inv.close_selected(0)


if __name__ == '__main__':
    unittest.main()
