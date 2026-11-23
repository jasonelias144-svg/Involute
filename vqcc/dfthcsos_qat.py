"""Training two-body rows on the angle-word grid (quantization-aware training)
for `dfthcsos`. Written by Claude for Involute.

The verifier judges the factorization through its angle words: each row is
decoded from `brot`-bit words on a Givens tree, so error_2 is the error of
the *decoded* rows. Rounding a trained factorization's rows to 7 bits
raises error_2 far past the 20 mHa limit (303 mHa on the reference,
docs/analysis/dfthcsos-starter-kit.md), and refitting only the weights
leaves the rows where rounding put them.

Here the rows are kept as continuous angles t in word units (t = word on
the grid) and trained towards the grid. Two ways:

- "soft": decode t as it is and add a penalty mu * mean(sin^2(pi t)),
  zero on the grid, with mu rising during training, so the rows settle on
  grid points the fit can live with;
- "ste": round in the forward pass and pass the gradient straight through,
  t_q = t + stop_gradient(round(t) - t).

On a small stand-in problem (8 orbitals, 12 rows, 4 bits; seeds 0 to 9),
either mode followed by a refit of the weights beats rounding and then
refitting: soft (mu_max 3) on all ten seeds, by 18% on average; ste on
nine (one tied), by 18% on average over all ten, and better than soft on
four. The best point is
always judged on the rounded table. The cost is supplied by the caller (on
Kaggle, the hosts' DF-THC cost); this module holds only our own pieces.
"""
from __future__ import annotations

import time
from typing import Callable

import numpy as np

import jax
import jax.numpy as jnp
import optax


def round_half_up(t):
    return jnp.floor(t + 0.5)


def ste_round(t):
    """round(t) in the forward pass, the identity in the backward pass."""
    return t + jax.lax.stop_gradient(round_half_up(t) - t)


def decode(t, tree: np.ndarray, brot: int):
    """Rows of word-unit angles (..., N - 1) to unit vectors (..., N), the
    verifier's map with theta / pi = t / 2^(brot - 1); differentiable."""
    theta = jnp.pi * t / (1 << (brot - 1))
    c, s = jnp.cos(theta), jnp.sin(theta)
    v = jnp.zeros(t.shape[:-1] + (t.shape[-1] + 1,), dtype=t.dtype).at[..., 0].set(1.0)
    for k, (p, q) in enumerate(np.asarray(tree)):
        vp, vq = v[..., p], v[..., q]
        v = v.at[..., p].set(c[..., k] * vp - s[..., k] * vq)
        v = v.at[..., q].set(s[..., k] * vp + c[..., k] * vq)
    return v


def words(t, brot: int) -> np.ndarray:
    """The words a trained t stands for: round(t) mod 2^brot, rounded in t's
    own precision, exactly as decode_q rounds it."""
    t = np.asarray(t)
    if not np.issubdtype(t.dtype, np.floating):
        t = t.astype(np.float64)
    return np.mod(np.floor(t + t.dtype.type(0.5)), 1 << brot).astype(np.int64)


def decode_q(t, tree: np.ndarray, brot: int):
    """The rows the verifier will see for these t: decode of the rounded words."""
    return decode(ste_round(t), tree, brot)


def train(cost: Callable[[dict], jax.Array], t0, others: dict, tree: np.ndarray, brot: int, *,
          epochs: int, mode: str = "soft", mu_max: float = 1.0, lr_t: float = 3e-3,
          lr_others: float = 1e-3, chunk: int = 10, seconds: float | None = None,
          log: Callable[[str], None] | None = None):
    """Train the rows' angles t (word units) and `others` with Adam so that
    the *rounded* table has a small cost({**others, "U": rows}).

    mode "soft": the forward pass decodes t as it is, plus a penalty
    mu * mean(sin^2(pi t)), which is zero on the grid; mu rises from 0 to
    mu_max (quadratically in the epoch), drawing t onto the grid.
    mode "ste": the forward pass rounds t (a straight-through rounding).

    Either way the best point is judged by the cost of the rounded table,
    which is what the verifier sees; it is returned as (t, others, cost).
    `seconds` stops early once that much time has passed.
    """
    if mode not in ("soft", "ste"):
        raise ValueError(f"mode must be 'soft' or 'ste', not {mode!r}")
    params = {"t": jnp.asarray(t0), **{k: jnp.asarray(v) for k, v in others.items()}}
    labels = {k: ("t" if k == "t" else "others") for k in params}
    opt = optax.multi_transform({"t": optax.adam(lr_t), "others": optax.adam(lr_others)}, labels)
    state = opt.init(params)

    def rounded_cost(p):
        full = {k: v for k, v in p.items() if k != "t"}
        full["U"] = decode_q(p["t"], tree, brot)
        return cost(full)

    def loss(p, mu):
        if mode == "ste":
            return rounded_cost(p)
        full = {k: v for k, v in p.items() if k != "t"}
        full["U"] = decode(p["t"], tree, brot)
        return cost(full) + mu * jnp.mean(jnp.sin(jnp.pi * p["t"]) ** 2)

    rounded_jit = jax.jit(rounded_cost)

    @jax.jit
    def steps(p, s, mu):
        def body(_, carry):
            p, s = carry
            g = jax.grad(loss)(p, mu)
            u, s = opt.update(g, s, p)
            return optax.apply_updates(p, u), s
        return jax.lax.fori_loop(0, chunk, body, (p, s))

    best = (params, float(rounded_jit(params)))
    start = time.time()
    for i in range(0, epochs, chunk):
        # the penalty rises with the epoch or the time box, whichever is further
        # on, so a run stopped by the clock still reaches mu_max
        progress = i / epochs
        if seconds is not None:
            progress = max(progress, (time.time() - start) / seconds)
        mu = mu_max * min(1.0, progress) ** 2
        params, state = steps(params, state, mu)
        value = float(rounded_jit(params))
        if not np.isfinite(value):
            if log:
                log(f"epoch {i + chunk}: the cost is not finite; stopping")
            break
        if value < best[1]:
            best = (params, value)
        if log and (i // chunk) % max(1, epochs // chunk // 20) == 0:
            log(f"epoch {i + chunk}: rounded cost {value:.6g} (best {best[1]:.6g}), mu {mu:.3g}")
        if seconds is not None and time.time() - start > seconds:
            break
    p, value = best
    return np.asarray(p["t"]), {k: np.asarray(v) for k, v in p.items() if k != "t"}, value
