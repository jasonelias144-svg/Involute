"""Ours. unit/gf2_delta.py: over GF(2) the delta rule is either a perfect
overwrite that cannot be undone (keys of odd weight) or an update that
undoes itself and writes nothing its key reads (keys of even weight).
Checked exhaustively for small sizes."""
from itertools import product

import pytest

from unit.gf2_delta import all_memories, read, write


@pytest.mark.parametrize("d_key,d_val", [(2, 1), (3, 2), (4, 2)])
def test_odd_keys_overwrite_and_even_keys_undo_themselves(d_key, d_val):
    memories = list(all_memories(d_key, d_val))
    for key in product((0, 1), repeat=d_key):
        if not any(key):
            continue
        for value in product((0, 1), repeat=d_val):
            after = [write(m, key, value) for m in memories]
            if sum(key) % 2 == 1:
                assert all(read(m, key) == value for m in after)  # a perfect overwrite
                assert len(set(after)) < len(memories)  # which cannot be undone
            else:
                assert all(write(a, key, value) == m for a, m in zip(after, memories))  # self-inverse
                assert all(read(a, key) == read(m, key) for a, m in zip(after, memories))  # no write at k


def test_the_zero_key_changes_nothing():
    memories = list(all_memories(3, 2))
    assert all(write(m, (0, 0, 0), (1, 1)) == m for m in memories)
