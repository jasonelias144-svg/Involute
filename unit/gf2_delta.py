"""Ours. The delta rule over GF(2), the binary arithmetic of reversible
circuits (unit/DESIGN.md, "The delta rule over GF(2): writing is erasing").

A memory S holds d_k rows of d_v bits. Writing value v under key k (both bit
vectors) by the delta rule is

    S' = S + k^T (v + k S)        (all arithmetic mod 2)

which is (I + k^T k) S + k^T v. With P = k^T k, P^2 = k^T (k k^T) k =
(k . k) P, and k . k is the parity of the key's weight:

- odd weight: (I + P) k^T = 0, so the update is not invertible, and k S' = v
  exactly: a perfect overwrite, which erases what k read before;
- even weight: P^2 = 0, so (I + P)^2 = I, and (I + P) k^T = k^T, so a second
  write of the same v gives back S; and k S' = k S: reversible, but it
  writes nothing that its own key reads.
"""
from itertools import product
from typing import Sequence, Tuple

Bits = Tuple[int, ...]
Memory = Tuple[Bits, ...]


def read(memory: Memory, key: Sequence[int]) -> Bits:
    """k S: the XOR of the rows that the key selects."""
    width = len(memory[0])
    return tuple(sum(key[i] * memory[i][j] for i in range(len(key))) % 2 for j in range(width))


def write(memory: Memory, key: Sequence[int], value: Sequence[int]) -> Memory:
    """The delta rule: add k^T (v + k S) to S."""
    error = tuple((v + r) % 2 for v, r in zip(value, read(memory, key)))
    return tuple(tuple((row[j] + key[i] * error[j]) % 2 for j in range(len(row)))
                 for i, row in enumerate(memory))


def all_memories(d_key: int, d_val: int):
    for bits in product((0, 1), repeat=d_key * d_val):
        yield tuple(tuple(bits[i * d_val:(i + 1) * d_val]) for i in range(d_key))
