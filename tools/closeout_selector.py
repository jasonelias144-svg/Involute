"""Replay the eight-address teaching table using two independently emitted circuits."""

from collections import Counter

import numpy as np

from vqcc import bitsim, kmx, loader_selector
from vqcc.build import Builder


def parity_selector():
    circuit = Builder()
    low, middle, high = circuit.alloc(3)
    word = circuit.alloc(16)
    circuit.register("selection", [low, middle, high])
    circuit.register("word_0", word[:8])
    circuit.register("word_1", word[8:])

    # Fan out the existing pivot on each side of the toggle. Its old value
    # cancels on every other bit, whatever the incoming word contained.
    circuit.cx(low, middle)
    for target in word[1:]:
        circuit.cx(word[0], target)
    circuit.ccx(high, middle, word[0])
    for target in word[1:]:
        circuit.cx(word[0], target)
    circuit.cx(low, middle)
    return circuit


def verify(name, circuit, outcomes):
    ops = kmx.parse_lines(circuit.to_kmx().splitlines())
    # Low three bits hold the address. The upper sixteen hold the incoming word.
    domain = 1 << 19
    batch = 1 << 14
    for start in range(0, domain, batch):
        cases = np.arange(start, start + batch, dtype=np.uint64)
        address = cases & 7
        flips = (address == 5) | (address == 6)
        expected_word = (cases >> 3) ^ np.where(flips, 65535, 0).astype(np.uint64)
        for mode in outcomes:
            state = bitsim.State(ops, circuit.num_qubits, cases, width=19,
                                 outcomes=mode, seed=start + 1).run()
            passed = (np.array_equal(state.register(0, 3), address)
                      and np.array_equal(state.register(3, 19), expected_word)
                      and not state.q[19:].any() and not state.bad_reset.any()
                      and not state.phase_units().any())
            if not passed:
                raise ValueError(f"{name}: failed {mode} check in batch starting at {start}")
    gates = Counter(op[0] for op in ops)
    print(f"{name}: {domain:,} input states per mode ({', '.join(outcomes)}); "
          f"{circuit.num_qubits} qubits, {gates['CCX']} CCX, {gates['CX']} CX")


def main():
    rows = [0, 0, 0, 0, 0, 65535, 65535, 0]
    general = loader_selector.emit(rows, 3, 2, (0, 1), "first")
    verify("General selector", general, ("zero", "one", "random"))
    verify("Parity selector", parity_selector(), ("zero",))  # No measurements.


if __name__ == "__main__":
    main()
