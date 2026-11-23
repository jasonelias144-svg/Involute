"""What the rescaled Berlekamp-Massey needs on the verifier's shots (written
by Claude): per error weight, the coefficient range each round needs and
the retain rounds a circuit must keep on its stack. Pure numpy, our own
model (vqcc/dqi_bm.py); runs anywhere.

    python3 tools/dqi_bm_stats.py [shots per weight] [seed] > out.json
"""
import json
import sys

import numpy as np

from vqcc.dqi_bm import batch_rounds, batch_syndromes
from vqcc.dqi_model import GF, weight_probs


def main(per_weight: int = 50_000, seed: int = 0) -> dict:
    gf, rng, probs = GF(), np.random.default_rng(seed), weight_probs()
    out = {"per_weight": per_weight, "seed": seed, "weights": {}}
    needs = {}
    for k in range(18, 36):
        need = np.empty((0, 70), dtype=np.int8)
        retains = np.empty(0, dtype=np.int64)
        for start in range(0, per_weight, 10_000):
            b = batch_rounds(gf, batch_syndromes(gf, rng, k, min(10_000, per_weight - start)))
            assert (b.degree == k).all()
            need = np.vstack([need, b.need])
            retains = np.concatenate([retains, b.retains])
        needs[k] = need
        out["weights"][k] = {
            "p": float(probs[k]),
            "retains": {int(v): int((retains == v).sum()) for v in np.unique(retains)},
            "need_max": need.max(axis=0).tolist(),
            "need_q999": np.quantile(need, 0.999, axis=0).astype(int).tolist(),
        }
        print(f"weight {k}: retains {out['weights'][k]['retains']}", file=sys.stderr)
    np.savez_compressed("dqi_bm_needs.npz", **{str(k): v for k, v in needs.items()})
    return out


if __name__ == "__main__":
    args = [int(a) for a in sys.argv[1:]]
    json.dump(main(*args), sys.stdout)


def schedule_failures(needs: dict, retains: dict, probs, extra: int, stack: int) -> dict:
    """P(fail) for the cutoffs k_r = min(ceil(r/2) + extra, 35) and a stack of
    `stack` entries, over weights 18 to 35 (weights below 18 have total
    probability 7.7e-7 and are counted as failures, an upper bound)."""
    r = np.arange(1, 71)
    k = np.minimum((r + 1) // 2 + extra, 35)
    cut = stack_ = 0.0
    for w, need in needs.items():
        cut += probs[int(w)] * float((need > k).any(axis=1).mean())
        n = sum(retains[w].values())
        stack_ += probs[int(w)] * sum(c for v, c in retains[w].items() if int(v) > stack) / n
    low = float(probs[:18].sum())
    return {"cutoff": cut, "stack": stack_, "below_18": low, "total_bound": cut + stack_ + low,
            "update_terms": int((k + 1).sum())}
