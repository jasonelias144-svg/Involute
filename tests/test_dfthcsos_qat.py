"""Training rows on the word grid beats rounding them and refitting the weights."""
import numpy as np
import pytest

jax = pytest.importorskip("jax")
optax = pytest.importorskip("optax")
import jax.numpy as jnp  # noqa: E402

from vqcc.dfthcsos_qat import decode, decode_q, train, words  # noqa: E402
from vqcc.dfthcsos_words import angles, decode as decode_np, log_depth_tree  # noqa: E402


def test_decode_matches_the_numpy_decode_and_rounding_matches_words():
    rng = np.random.default_rng(0)
    tree, brot = log_depth_tree(12), 6
    w = rng.integers(0, 1 << brot, size=(9, 11))
    assert np.allclose(decode(jnp.asarray(w, dtype=jnp.float32), tree, brot), decode_np(w, tree, brot), atol=1e-5)
    t = rng.uniform(-70, 70, size=(9, 11)).astype(np.float32)
    assert np.allclose(decode_q(jnp.asarray(t), tree, brot), decode_np(words(t, brot), tree, brot), atol=1e-5)


def test_rounding_passes_the_gradient_through():
    tree, brot = log_depth_tree(6), 5
    t = jnp.asarray(np.random.default_rng(1).uniform(0, 32, size=(3, 5)), dtype=jnp.float32)
    g = jax.grad(lambda t: jnp.sum(decode_q(t, tree, brot)[:, 1:] ** 2))(t)
    assert float(jnp.abs(g).sum()) > 0


def _refit(rows, target):
    C = target.shape[0]
    A = np.stack([np.outer(r, r).ravel() for r in rows], axis=1)
    return np.linalg.lstsq(A, target.reshape(C, -1).T, rcond=None)[0]


def test_training_on_the_grid_beats_round_then_refit():
    # A small stand-in for the two-body fit: C target matrices, each a weighted
    # sum of B rank-one terms u_b u_b^T with rows that are not on the grid.
    rng = np.random.default_rng(4)
    n, B, C, brot = 8, 12, 3, 4
    tree = log_depth_tree(n)
    u = rng.normal(size=(B, n))
    u /= np.linalg.norm(u, axis=1, keepdims=True)
    w = rng.normal(size=(B, C))
    target = np.einsum("bc,bp,bq->cpq", w, u, u)

    def err(rows, weights):
        return float(np.linalg.norm(np.einsum("bc,bp,bq->cpq", weights, rows, rows) - target))

    # round the rows to their nearest words, then the best weights for them
    t_exact = angles(u, tree) * (1 << (brot - 1))
    rows = decode_np(words(t_exact, brot), tree, brot)
    e_refit = err(rows, _refit(rows, target))

    target_j = jnp.asarray(target, dtype=jnp.float32)
    cost = lambda p: jnp.sum((jnp.einsum("bc,bp,bq->cpq", p["W"], p["U"], p["U"]) - target_j) ** 2)
    t, others, best = train(cost, t_exact.astype(np.float32), {"W": w.astype(np.float32)}, tree, brot,
                            epochs=4000, mode="soft", mu_max=3.0)
    rows_q = decode_np(words(t, brot), tree, brot)
    # the returned cost is the rounded table's
    assert abs(err(rows_q, others["W"].astype(np.float64)) ** 2 - best) < 1e-3 * max(1.0, best)
    assert err(rows_q, _refit(rows_q, target)) < 0.9 * e_refit
