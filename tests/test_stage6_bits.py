"""Tests for tools/stage6_bits.py on made-up tables (written by Claude)."""
import importlib.util
import pathlib

import numpy as np

spec = importlib.util.spec_from_file_location(
    "stage6_bits", pathlib.Path(__file__).resolve().parents[1] / "tools" / "stage6_bits.py")
S6 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S6)


def planted(rows=200, cols=10, seed=1):
    """Random words whose bit 7 is bit 6 XOR a product of two address bits."""
    rng = np.random.default_rng(seed)
    w = rng.integers(0, 256, (rows, cols))
    r = np.arange(rows)
    pairs = [(0, 1), (0, 2), (1, 2), (0, 3), (1, 3)]
    for c in range(cols):
        i, j = pairs[c % 5]
        b7 = ((w[:, c] >> 6) & 1) ^ (((r >> i) & 1) & ((r >> j) & 1))
        w[:, c] = (w[:, c] & 0x7F) | (b7 << 7)
    return w


def test_the_planted_pair_is_found_on_every_row():
    out = S6.top_pair(planted())
    assert out["single_product_on_every_row"]
    assert out["pairs"][:5] == [[0, 1], [0, 2], [1, 2], [0, 3], [1, 3]]


def test_random_words_have_no_such_pair():
    w = np.random.default_rng(2).integers(0, 256, (200, 10))
    assert not S6.top_pair(w)["single_product_on_every_row"]


def test_the_planted_pair_saves_one_rank_per_word():
    w = planted(rows=300, cols=5)
    rnd = np.random.default_rng(3).integers(0, 256, (300, 5))
    ours = S6.L.price(w, 8)["toffoli"]
    base = S6.L.price(rnd, 8)["toffoli"]
    assert ours < base
