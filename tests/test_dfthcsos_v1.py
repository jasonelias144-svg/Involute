"""Our dfthcsos loaders on a small random word table, every address."""
import random

import numpy as np

from vqcc.bitsim import State
from vqcc.dfthcsos_v1 import batches, family, requantize
from vqcc.kmx import parse_lines


def test_requantize_rounds_half_up_and_wraps():
    assert requantize([[0, 1, 2, 3, 4095, 4094, 2048]], 12, 11) == [[0, 1, 1, 2, 0, 2047, 1024]]
    assert requantize([[7]], 12, 12) == [[7]]


def test_family_loads_the_batches_in_order_and_clears_them():
    rng = random.Random(3)
    brot, J, rows = 5, 9, 37
    words = [[rng.randrange(1 << brot) for _ in range(75)] for _ in range(rows)]
    fam = family(words, brot, J)
    bs = batches(words, brot, J)
    assert len(fam) == 9 and bs[-1][0] >> (3 * brot) == 0  # 75 = 8*9 + 3: the last batch padded
    xs = np.arange(rows, dtype=np.uint64)
    nsel = 6
    # Forward: the registers hold batch k after circuit k.
    state = None
    for k, b in enumerate(fam):
        ops = parse_lines(b.to_kmx().splitlines())
        st = State(ops, b.num_qubits, xs, width=nsel, outcomes="random", seed=k)
        if state is not None:  # carry the words over from the circuit before
            for i in range(nsel, nsel + J * brot):
                st.q[i] = state[i]
        st.run()
        got = st.register(nsel, nsel + J * brot)
        assert [int(v) for v in got] == bs[k]
        # The same, from the rows directly: word j of batch k at bits j*brot.
        for a in range(rows):
            for j in range(J):
                t = k * J + j
                want = words[a][t] if t < 75 else 0
                assert (int(got[a]) >> (j * brot)) & ((1 << brot) - 1) == want
        assert not st.q[nsel + J * brot:].any() and not st.sign.any()
        assert [name for name, _ in b.registers] == ["selection"] + [f"word_{j}" for j in range(J)]
        assert b.registers[0] == ("selection", list(range(nsel)))
        assert all(len(qs) == brot for _, qs in b.registers[1:])
        assert not any(line.startswith("Z_POW") for line in b.lines)
        state = [st.q[i].copy() for i in range(b.num_qubits)]
