"""Ours. unit/gf2_delta.py: over GF(2) the delta rule is either a perfect
overwrite that cannot be undone (keys of odd weight) or an update that
undoes itself and writes nothing its key reads (keys of even weight).
Checked exhaustively for small sizes."""
from itertools import product

import pytest

from unit.gf2_delta import all_memories, read, write


def closed_form(memory, key, value):
    """(I + k^T k) S + k^T v, computed as matrices, apart from write()."""
    d_key, d_val = len(memory), len(memory[0])
    m = [[(int(i == j) + key[i] * key[j]) % 2 for j in range(d_key)] for i in range(d_key)]
    return tuple(tuple((sum(m[i][j] * memory[j][c] for j in range(d_key)) + key[i] * value[c]) % 2
                       for c in range(d_val)) for i in range(d_key))


@pytest.mark.parametrize("d_key,d_val", [(2, 1), (3, 2), (4, 2)])
def test_every_write_equals_the_closed_form(d_key, d_val):
    for memory in all_memories(d_key, d_val):
        for key in product((0, 1), repeat=d_key):
            for value in product((0, 1), repeat=d_val):
                assert write(memory, key, value) == closed_form(memory, key, value)


def test_an_even_key_write_changes_the_memory_unless_it_already_reads_v():
    for memory in all_memories(4, 2):
        for key in [(1, 1, 0, 0), (1, 0, 1, 0), (1, 1, 1, 1)]:
            for value in product((0, 1), repeat=2):
                changed = write(memory, key, value) != memory
                assert changed == (read(memory, key) != value)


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
