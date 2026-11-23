"""Angle words for dfthcsos rows, and the one-body word optimizer."""
import numpy as np

from vqcc.dfthcsos_words import decode, encode, error_1, log_depth_tree, optimize_one_body


def test_tree_is_the_documented_one():
    # the verifier's notes give this order for N = 8
    assert log_depth_tree(8).tolist() == [[0, 1], [0, 2], [1, 3], [0, 4], [2, 6], [1, 5], [3, 7]]
    t = log_depth_tree(76)
    assert t.shape == (75, 2) and sorted(set(t.ravel())) == list(range(76))


def test_decode_inverts_encode_on_exact_rows():
    rng = np.random.default_rng(0)
    tree = log_depth_tree(76)
    for brot in (7, 12):
        words = rng.integers(0, 1 << brot, size=(20, 75))
        v = decode(words, tree, brot)
        assert np.allclose(np.linalg.norm(v, axis=1), 1)
        # words that differ only by the sign of a whole row are equivalent,
        # so compare the vectors they prepare
        assert np.allclose(np.abs(decode(encode(v, tree, brot), tree, brot) @ v.T).diagonal(), 1)


def test_nearest_words_are_close():
    rng = np.random.default_rng(1)
    tree = log_depth_tree(76)
    u = rng.normal(size=(30, 76))
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    for brot, tol in ((7, 0.06), (12, 0.002)):
        assert np.abs(decode(encode(u, tree, brot), tree, brot) - u).max() < tol


def test_optimizer_lowers_error_1_and_reports_it_truly():
    rng = np.random.default_rng(2)
    n, brot = 76, 7
    tree = log_depth_tree(n)
    Q, _ = np.linalg.qr(rng.normal(size=(n, n)))
    h1p = (Q * (0.3 * rng.normal(size=n))) @ Q.T
    nearest = encode(np.linalg.eigh(h1p)[1].T, tree, brot)
    W, hist = optimize_one_body(h1p, tree, brot, sweeps=10)
    # it only ever lowers the error; ten sweeps give about 1.4x here (300
    # sweeps about 4x)
    assert all(b <= a for a, b in zip(hist, hist[1:]))
    assert hist[-1] < hist[0] / 1.3
    # the history's last value is the verifier's error_1 (the pairing holds)
    assert abs(error_1(W, h1p, tree, brot) - hist[-1]) < 1e-9
    assert abs(error_1(nearest, h1p, tree, brot) - hist[0]) < 1e-9
