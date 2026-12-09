import numpy as np

from vqcc import dfthcsos_gauge as g


def _tensors(W, om, U):
    X = np.einsum("rbc,rbp,rbq->rcpq", W, U, U)
    two = np.einsum("rcpq,rcst->pqst", X, X)
    one = np.einsum("rc,rcpq->pq", om, X)
    return two, one, float(np.sum(om ** 2))


def _case(seed, R=3, B=5, C=4, N=6):
    rng = np.random.default_rng(seed)
    U = rng.normal(size=(R, B, N))
    U /= np.linalg.norm(U, axis=-1, keepdims=True)
    return U, rng.normal(size=(R, B, C)), rng.normal(size=(R, C))


def test_the_gauge_keeps_the_tensors_and_lowers_the_l1_term():
    for seed in range(5):
        U, W, om = _case(seed)
        W2, om2, hist = g.gauge(W, om)
        before, after = _tensors(W, om, U), _tensors(W2, om2, U)
        assert np.allclose(before[0], after[0], atol=1e-12)
        assert np.allclose(before[1], after[1], atol=1e-12)
        assert abs(before[2] - after[2]) < 1e-12
        assert all(b >= a - 1e-12 for a, b in zip(hist[1:], hist[:-1]))
        assert hist[-1] < hist[0]  # random weights are never at the optimum
        assert abs(hist[-1] - g.l1_term(W2, om2)) < 1e-9


def test_the_best_angle_is_a_sign_change_angle():
    rng = np.random.default_rng(7)
    grid = np.linspace(0, np.pi / 2, 4001)
    for _ in range(200):
        u, v = rng.normal(size=(2, 9))
        _, fbest, _ = g.best_angle(u, v)
        assert fbest <= g._pair_objective(u, v, grid).min() * (1 + 1e-9)


def test_an_identity_gauge_leaves_the_l1_term():
    U, W, om = _case(3)
    assert abs(g.l1_term(W, om) - g.l1_term(W @ np.eye(4), om @ np.eye(4))) < 1e-12
