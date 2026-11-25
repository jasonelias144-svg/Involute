"""Worker for Involute dfthcsos fit 3a (written by Claude). Read only.

Fit 1b's worker with two changes: its files are named fit3a, and each
arm is judged at 12, 8 and 7 bits (the public chain's table uses 8).
Launched by tools/kaggle/dfthcsos_fit3a.py, once per GPU:

    python3 fit3a_worker.py WORKER ARMS_JSON SCALE

Trains each arm in ARMS_JSON in turn with the hosts' trainer (starter kit,
Part 1), the symmetry shift frozen, and judges the best factorization of
each with the competition's verifier: at 12 bits (where error_2 is close to
the unrounded error) and at 7, both with the hosts' encoder (Part 2). An arm
is {"name", "shape": [R, B, C], "start": "fit1" or {"seed": n}, "phases":
[[solver, lr, lr_final, minutes], ...]}; SCALE multiplies every time box.

- adam: one call to the trainer, its rate decaying from lr to lr_final; the
  number of steps is set by a short timing pilot whose result is discarded.
- lbfgs: the trainer's other solver, its step set by line search; run in
  chunks of a few minutes from the best point so far, and stopped when a
  chunk improves the cost by less than 0.5%, or when time is up.

Results: /kaggle/working/fit3a_w<WORKER>.json, and one .npz per arm
(competition-derived; kept out of the repository).
"""
import glob, json, math, pathlib, sys, time, traceback

import numpy as np

WORKER = int(sys.argv[1])
ARMS = json.loads(sys.argv[2])
SCALE = float(sys.argv[3])
OUT = pathlib.Path("/kaggle/working")
T0 = time.time()
LOG = {"worker": WORKER, "scale": SCALE, "arms": {}}


def plain(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    if hasattr(o, "item"):
        return o.item()
    return str(o)


def save():
    (OUT / f"fit3a_w{WORKER}.json").write_text(json.dumps(LOG, indent=1, default=plain))


def say(*a):
    print(f"[w{WORKER} {time.time() - T0:7.0f}s]", *a, flush=True)


comp = glob.glob("/kaggle/input/**/verify_submission_invsqrt.py", recursive=True)
ROOT = pathlib.Path(comp[0]).parents[2]
KIT = pathlib.Path(glob.glob("/kaggle/input/**/starter_kit/pyproject.toml", recursive=True)[0]).parent
sys.path[:0] = [str(KIT), str(ROOT / "kickmix"), str(ROOT / "verifiers")]
from dfthcsos import verify as vf  # noqa: E402  the judge
from verifier.score import load_inputs as kit_load_inputs  # noqa: E402
from starter.task2_angles.encode import encode_inputs  # noqa: E402

import jax  # noqa: E402
import jax.numpy as jnp  # noqa: E402
import optax  # noqa: E402,F401  the trainer needs it; the launcher checks it is there

from dfthc import df_thc_sga  # noqa: E402
from dfthc.train_df_thc_sga import Initialize, Params, Train  # noqa: E402
from starter.task1_factorization import train_df_thc_qaggle as tq  # noqa: E402

SYSTEM = "FeMoCo76o113e"
GAP_FLOOR = 3.914898
KEYS = ("U", "W", "H2_I", "H1_I", "Hsym_lower")
sample = next(ROOT.glob("sample_submission/**/submission.npz"))
with np.load(sample, allow_pickle=False) as z:
    TREE = np.array(z["tree_edges"])
REFERENCE_SCORE = 3355599588.3
REF = Initialize(tq.PACKAGED_FCIDUMP, -22140.27335)
SHIFT = tq.frozen_symmetry_params(REF)
FLOORS = {"lambda_floor": 49.0, "sos_gap_floor": GAP_FLOOR + 0.015}
EPS = 0.010   # the trainer's target for the two-body error, as in fit 1; the limit is 0.020
RHO = 1e-4    # the kit's setting for this system
DT = df_thc_sga.dtype
LOG["setup"] = {"jax": jax.__version__, "devices": [str(d) for d in jax.devices()], "eps": EPS, "rho": RHO}
say(LOG["setup"])
if jax.default_backend() == "cpu":
    raise SystemExit("no GPU: this run is not meant for a CPU")


def as_np(params):
    return {k: np.asarray(params[k], dtype=np.float64) for k in KEYS}


def values(v):
    return {k: plain(np.asarray(x)) for k, x in v.items() if np.ndim(np.asarray(x)) == 0}


def train(params, epochs, solver, lr, lr_final):
    kw = dict(generating_set="Qaggle", method="DF-THC-SOS", epochs=epochs, learning_rate=lr, rho=RHO,
              params=params, ref=REF, print_interval=max(100, epochs // 20 // 10 * 10), epsilon_dfthc=EPS,
              frozen_params=SHIFT, solver=solver, **FLOORS)
    if solver == "adam":
        kw["learning_rate_final"] = lr_final
    sol = Train(**kw)
    return sol["params_best"], values(sol["values"])


def evaluate(params):
    """The trainer's own values at `params` (its cost function, its settings)."""
    v = df_thc_sga.Compute_qaggle_df_thc_cost_function({**params, **SHIFT}, REF, RHO, "DF-THC-SOS",
                                                       epsilon_dfthc=EPS, **FLOORS)
    return values(v)


def judge(fact, b, label):
    words = encode_inputs(kit_load_inputs(SYSTEM, fact), TREE, b)
    vin = vf.load_inputs({k: np.asarray(v, dtype=np.float64) for k, v in fact.items()})
    m = vf.evaluate_words(vin, words, TREE, b)
    R, B, C = vin.w.shape
    h = vf.heuristic_costs(vin.num_orbitals, R, B, C, b)
    rows = int(words.shape[0])
    sel = math.ceil(math.log2(rows))
    J = (vf.QUBIT_CAP - sel - (sel - 1)) // b
    K = math.ceil(75 / J)
    T = 2 * K * (rows - 2) + h["toffoli"]
    # as vqcc/dfthcsos_costs.py prices our lookup
    Q = h["persistent_qubits"] + J * b + max(h["temporary_qubits"], sel - 1)
    ok = bool(vf.passes_accuracy(m))
    score = float(m["lambda_eff"]) * T * Q if ok else None
    rec = {"label": label, "brot": b, "R_B_C": [R, B, C], "rows": rows, "J": J, "K": K, "T": T, "Q": Q,
           "metrics": {k: plain(v) for k, v in m.items()}, "passes": ok, "score_estimate": score,
           "ratio_estimate": REFERENCE_SCORE / score if score else None}
    say(label, f"b={b}", "passes" if ok else "fails",
        {k: rec["metrics"].get(k) for k in ("error_1", "error_2", "Lambda", "E_gap", "lambda_eff")},
        f"T={T} Q={Q} ratio~{rec['ratio_estimate']}")
    return rec


def start_params(arm):
    R, B, C = arm["shape"]
    if arm["start"] == "fit1":
        found = [p for p in glob.glob(f"/kaggle/input/**/fit1_{R}_{B}_{C}.npz", recursive=True)]
        if not found:
            raise FileNotFoundError(f"fit 1's fit1_{R}_{B}_{C}.npz is not among the inputs")
        with np.load(found[0]) as z:
            p = {k: jnp.asarray(z[k], dtype=DT) for k in KEYS}
        return {**p, **SHIFT}, {"from": found[0]}
    seed = int(arm["start"]["seed"])
    return {**Params("Qaggle", R, B, C, 76, seed), **SHIFT}, {"seed": seed}


def run_adam(params, lr, lr_final, minutes, rec):
    t = time.time()
    train(params, 1000, "adam", lr, lr)                 # timing only; the result is discarded
    per = (time.time() - t) / 1000                      # an upper bound: it includes compiling
    epochs = int(min(1_000_000, max(1000, minutes * 60 / per)) // 1000 * 1000)
    rec.update({"pilot_seconds_per_step_upper": per, "epochs": epochs})
    say(f"adam lr {lr} -> {lr_final}, {epochs} steps")
    return train(params, epochs, "adam", lr, lr_final)


def run_lbfgs(params, best, minutes, rec):
    t_end = time.time() + minutes * 60
    chunk, chunks = 200, []
    while time.time() < t_end - 30:
        t = time.time()
        p, v = train(params, chunk, "lbfgs", None, None)
        dt = time.time() - t
        chunks.append({"steps": chunk, "seconds": round(dt, 1), "epsilon_fro": v["epsilon_fro"],
                       "cost": v["cost"], "lambda_eff": v["lambda_eff"]})
        say(f"lbfgs chunk {len(chunks)}: {chunks[-1]}")
        gain = (best["cost"] - v["cost"]) / best["cost"]
        if v["cost"] < best["cost"]:
            params, best = p, v
        if gain < 0.005:
            break
        # the next chunk about five minutes, or what is left
        left = min(300.0, t_end - time.time() - 30)
        chunk = int(max(100, left / (dt / chunk)) // 10 * 10)
    rec["chunks"] = chunks
    return params, best


def run_arm(arm):
    name = arm["name"]
    R, B, C = arm["shape"]
    rec = {"arm": arm, "phases": []}
    LOG["arms"][name] = rec
    params, rec["start"] = start_params(arm)
    best = evaluate(params)
    rec["start"]["values"] = best
    say(f"{name}: start {best}")
    for solver, lr, lr_final, minutes in arm["phases"]:
        ph = {"solver": solver, "lr": lr, "lr_final": lr_final, "minutes": minutes * SCALE}
        rec["phases"].append(ph)
        t = time.time()
        if solver == "adam":
            p, v = run_adam(params, lr, lr_final, minutes * SCALE, ph)
            ph["result"] = v
            if v["cost"] < best["cost"]:
                params, best = p, v
        else:
            params, best = run_lbfgs(params, best, minutes * SCALE, ph)
        ph.update({"seconds": round(time.time() - t, 1), "best_after": best})
        say(f"{name}: after {solver}: {best}")
        save()
    fact = as_np(params)
    np.savez(OUT / f"fit3a_{name}_{R}_{B}_{C}.npz", **fact)
    rec["trained"] = best
    rec["encoded"] = [judge(fact, b, f"{name} {R},{B},{C}") for b in (12, 8, 7)]
    save()


for arm in ARMS:
    try:
        run_arm(arm)
    except Exception:
        LOG["arms"].setdefault(arm["name"], {})["error"] = traceback.format_exc()
        say(arm["name"], "FAILED", traceback.format_exc())
    save()
say("done")
