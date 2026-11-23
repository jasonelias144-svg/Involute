"""What the rescaled Berlekamp-Massey needs on the verifier's shots (written
by Claude): per error weight, the coefficient range each round needs, the
retain rounds a circuit must keep on its stack, and the shots whose rounds
the reverse pass's rule would misread (`vqcc/dqi_bm.py`). Pure numpy, our
own model; runs anywhere.

    PYTHONPATH=. python3 tools/dqi_bm_stats.py SHOTS_PER_WEIGHT SEED NEEDS.npz > out.json

Weights 18 to 35 get SHOTS_PER_WEIGHT shots each, weights 0 to 17 a tenth
as many (their total probability is 7.7e-7). NEEDS.npz receives the
per-round needs, for `schedule_failures`.
"""
import json
import sys

import numpy as np

from vqcc.dqi_bm import batch_rounds, batch_syndromes
from vqcc.dqi_model import GF, weight_probs


def schedule_failures(needs: dict, stats: dict, probs, extra: int, stack: int) -> dict:
    """Failure probability on the verifier's distribution for the cutoffs
    k_r = min(ceil(r/2) + extra, 35) and a stack of `stack` entries, from
    the measured shots: per weight, the share of shots that break a cutoff,
    overflow the stack or would be misread in reverse (counted separately,
    then summed, an upper bound), weighted by the weight's probability.
    Also the raw counts of failing shots, so the reader can judge them."""
    r = np.arange(1, 71)
    k = np.minimum((r + 1) // 2 + extra, 35)
    out = {"cutoff": 0.0, "stack": 0.0, "misread": 0.0,
           "events": {"cutoff": 0, "stack": 0, "misread": 0},
           "update_terms": int((k + 1).sum())}
    for w, need in needs.items():
        st = stats[w]
        n = st["shots"]
        cut = int((need > k).any(axis=1).sum())
        over = sum(c for v, c in st["retains"].items() if int(v) > stack)
        mis = st["misread"]
        p = probs[int(w)]
        out["cutoff"] += p * cut / n
        out["stack"] += p * over / n
        out["misread"] += p * mis / n
        out["events"]["cutoff"] += cut
        out["events"]["stack"] += over
        out["events"]["misread"] += mis
    out["total"] = out["cutoff"] + out["stack"] + out["misread"]
    return out


def main(per_weight: int, seed: int, needs_path: str) -> dict:
    gf, rng, probs = GF(), np.random.default_rng(seed), weight_probs()
    out = {"per_weight": per_weight, "seed": seed, "weights": {}}
    needs = {}
    for k in range(0, 36):
        shots = per_weight if k >= 18 else max(per_weight // 10, 1)
        need = np.empty((0, 70), dtype=np.int8)
        retains = np.empty(0, dtype=np.int64)
        misread = 0
        for start in range(0, shots, 10_000):
            b = batch_rounds(gf, batch_syndromes(gf, rng, k, min(10_000, shots - start)))
            assert (b.degree == k).all()
            need = np.vstack([need, b.need])
            retains = np.concatenate([retains, b.retains])
            misread += int(b.misread.sum())
        needs[str(k)] = need
        out["weights"][str(k)] = {
            "p": float(probs[k]),
            "shots": shots,
            "retains": {int(v): int((retains == v).sum()) for v in np.unique(retains)},
            "misread": misread,
            "need_max": need.max(axis=0).tolist(),
        }
        print(f"weight {k}: retains {out['weights'][str(k)]['retains']} misread {misread}", file=sys.stderr)
    np.savez_compressed(needs_path, **needs)
    out["schedules"] = {f"extra{e}_stack{s}": schedule_failures(needs, out["weights"], probs, e, s)
                        for e in (0, 1, 2) for s in (1, 2, 3)}
    return out


if __name__ == "__main__":
    json.dump(main(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]), sys.stdout)
