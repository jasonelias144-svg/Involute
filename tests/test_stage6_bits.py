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


def test_the_planted_pair_saves_one_product_per_word_and_high_monomial():
    # Full size: 1,220 rows, 11 address bits, five 8-bit words. The planted
    # bit 7 needs no product of its own for any of the 18 high monomials the
    # compile uses, so it saves exactly 5 x 18 = 90 against the same words
    # with a random bit 7.
    rng = np.random.default_rng(3)
    rnd = rng.integers(0, 256, (1220, 5))
    r = np.arange(1220)
    planted_w = rnd.copy()
    for c, (i, j) in enumerate([(0, 1), (0, 2), (1, 2), (0, 3), (1, 3)]):
        b7 = ((rnd[:, c] >> 6) & 1) ^ (((r >> i) & 1) & ((r >> j) & 1))
        planted_w[:, c] = (rnd[:, c] & 0x7F) | (b7 << 7)
    assert S6.L.price(rnd, 8)["toffoli"] - S6.L.price(planted_w, 8)["toffoli"] == 90


def test_changes_follow_the_loader_contract():
    w = planted(rows=50, cols=15)
    ch = S6.changes(w)
    assert len(ch) == 3
    assert (ch[0] == w[:, 0:5]).all()
    assert (ch[2] == (w[:, 10:15] ^ w[:, 5:10])).all()
    # The planted product depends only on the word's place in its batch, so
    # it cancels in every change after the first.
    for d in ch[1:]:
        assert (((d >> 7) & 1) == ((d >> 6) & 1)).all()
