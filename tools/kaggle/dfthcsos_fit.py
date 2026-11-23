"""Involute dfthcsos fit 1 (written by Claude). Read only; nothing is submitted.

A. The hosts' encoder (starter kit, Part 2: two-body rows rounded, X rebuilt
   from the decoded rows, the one-body rows taken as eigenvectors of that
   h1') on the reference factorization at 12 down to 7 bits, judged by the
   competition's verifier. Our scan 1 re-rounded the 12-bit words instead,
   keeping one-body rows made for the unrounded h1'.
B. Factorizations of a few shapes (R, B, C) trained with the hosts' trainer
   (starter kit, Part 1), from random starts, the symmetry shift frozen.
C. Each encoded at 10 down to 7 bits and judged; then its weights refit with
   the two-body vectors frozen at their 7-bit decoded values, and judged.

On a GPU it trains four shapes; on a CPU (no GPU to be had), only the
first, with longer time boxes. The refit is time-boxed too.

Costs are for our own loaders (one unary-iteration lookup per batch, rows - 2
Toffolis each way, the widest batch under the 128-qubit cap), with the
verifier's own heuristic_costs for the rest. Results: /kaggle/working/fit1.json
and one .npz per factorization (competition-derived; kept out of the repo).
"""
import glob, json, math, pathlib, subprocess, sys, time, traceback

import numpy as np

OUT = pathlib.Path("/kaggle/working")
T0 = time.time()
BUDGET = 5.0 * 3600              # seconds for the whole run (10.5 h on a CPU, below)
LOG = {"stages": {}, "notes": []}


def plain(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    if hasattr(o, "item"):
        return o.item()
    return str(o)


def save():
    (OUT / "fit1.json").write_text(json.dumps(LOG, indent=1, default=plain))


def say(*a):
    print(f"[{time.time() - T0:7.0f}s]", *a, flush=True)


comp = glob.glob("/kaggle/input/**/verify_submission_invsqrt.py", recursive=True)
ROOT = pathlib.Path(comp[0]).parents[2]
KIT = pathlib.Path(glob.glob("/kaggle/input/**/starter_kit/pyproject.toml", recursive=True)[0]).parent
sys.path[:0] = [str(KIT), str(ROOT / "kickmix"), str(ROOT / "verifiers")]
from dfthcsos import verify as vf  # noqa: E402  the judge
from verifier.score import load_inputs as kit_load_inputs  # noqa: E402
from starter.task2_angles.encode import angles_to_words, encode_inputs, words_to_vectors  # noqa: E402
from starter.task2_angles.trees import tree_angles  # noqa: E402

SYSTEM = "FeMoCo76o113e"
GAP_FLOOR = 3.914898
KEYS = ("U", "W", "H2_I", "H1_I", "Hsym_lower")
sample = next(ROOT.glob("sample_submission/**/submission.npz"))
with np.load(sample, allow_pickle=False) as z:
    ref_arrays = {k: np.array(z[k]) for k in z.files}
TREE = ref_arrays["tree_edges"]
REF_FACT = {k: ref_arrays[k] for k in KEYS}
REFERENCE_SCORE = 3355599588.3


def judge(fact, words, b, label):
    vin = vf.load_inputs({k: np.asarray(v, dtype=np.float64) for k, v in fact.items()})
    m = vf.evaluate_words(vin, words, TREE, b)
    R, B, C = vin.w.shape
    h = vf.heuristic_costs(vin.num_orbitals, R, B, C, b)
    rows = int(words.shape[0])
    sel = math.ceil(math.log2(rows))
    J = (vf.QUBIT_CAP - sel - (sel - 1)) // b
    K = math.ceil(75 / J)
    angle_t = 2 * K * (rows - 2)
    T = angle_t + h["toffoli"]
    Q = h["persistent_qubits"] + J * b + max(h["temporary_qubits"], sel - 1)  # as vqcc/dfthcsos_costs.py prices our lookup
    ok = bool(vf.passes_accuracy(m))
    score = float(m["lambda_eff"]) * T * Q if ok else None
    rec = {"label": label, "brot": b, "R_B_C": [R, B, C], "rows": rows, "J": J, "K": K, "T": T, "Q": Q,
           "metrics": {k: plain(v) for k, v in m.items()}, "passes": ok, "score_estimate": score,
           "ratio_estimate": REFERENCE_SCORE / score if score else None}
    say(label, f"b={b}", "passes" if ok else "fails",
        {k: rec["metrics"].get(k) for k in ("error_1", "error_2", "Lambda", "E_gap", "lambda_eff")},
        f"T={T} Q={Q} ratio~{rec['ratio_estimate']}")
    return rec


def stage(name, fn):
    t = time.time()
    try:
        LOG["stages"][name] = {"result": fn(), "seconds": round(time.time() - t, 1)}
    except Exception:
        LOG["stages"][name] = {"error": traceback.format_exc(), "seconds": round(time.time() - t, 1)}
        say(name, "FAILED", traceback.format_exc())
    save()


# A. the hosts' encoder on the reference
def stage_a():
    kin = kit_load_inputs(SYSTEM, REF_FACT)
    out = []
    for b in (12, 11, 10, 9, 8, 7):
        words = encode_inputs(kin, TREE, b)
        rec = judge(REF_FACT, words, b, "reference")
        if b == 12:
            rec["words_differing_from_sample"] = int(np.sum(words != ref_arrays["angle_words"]))
        out.append(rec)
    return out


stage("A_reference_sweep", stage_a)

# B and C need JAX and optax
import jax  # noqa: E402
import jax.numpy as jnp  # noqa: E402

try:
    import optax  # noqa: E402,F401
except ImportError:  # only with the internet on
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "optax"], check=True)
    import optax  # noqa: E402,F401
ON_GPU = jax.default_backend() != "cpu"
if ON_GPU:
    SHAPES = [(9, 127, 46), (9, 63, 60), (8, 127, 52), (18, 63, 30)]
    PILOT, MAIN_MINUTES, REFIT_MINUTES = 2000, 45, 60
else:
    BUDGET = 10.5 * 3600
    SHAPES = [(9, 127, 46)]
    PILOT, MAIN_MINUTES, REFIT_MINUTES = 500, 180, 180
LOG["jax"] = {"version": jax.__version__, "devices": [str(d) for d in jax.devices()],
              "optax": optax.__version__, "on_gpu": ON_GPU, "shapes": SHAPES,
              "pilot_epochs": PILOT, "main_minutes": MAIN_MINUTES, "refit_minutes": REFIT_MINUTES}
say("jax", LOG["jax"])
from dfthc import df_thc_sga  # noqa: E402
from dfthc.train_df_thc_sga import Initialize, Params, Train  # noqa: E402
from starter.task1_factorization import train_df_thc_qaggle as tq  # noqa: E402

REF = Initialize(tq.PACKAGED_FCIDUMP, -22140.27335)
SHIFT = tq.frozen_symmetry_params(REF)
FLOORS = {"lambda_floor": 49.0, "sos_gap_floor": GAP_FLOOR + 0.015}


def as_np(params):
    return {k: np.asarray(params[k], dtype=np.float64) for k in KEYS}


def values(v):
    return {k: plain(np.asarray(x)) for k, x in v.items() if np.ndim(np.asarray(x)) == 0}


def train(params, epochs, frozen, eps, lr=1e-3):
    sol = Train(generating_set="Qaggle", method="DF-THC-SOS", epochs=epochs, learning_rate=lr,
                rho=1e-4, params=params, ref=REF, print_interval=max(1000, epochs // 20),
                epsilon_dfthc=eps, frozen_params=frozen, **FLOORS)
    return sol["params_best"], values(sol["values"])


def fit_shape(R, B, C, minutes):
    rec = {"R_B_C": [R, B, C]}
    LOG.setdefault("in_progress", {})[f"{R}_{B}_{C}"] = rec  # saved as it fills, in case a later step fails
    params = {**Params("Qaggle", R, B, C, 76, 0), **SHIFT}
    t = time.time()
    params, rec["pilot"] = train(params, PILOT, SHIFT, 0.010)
    per_epoch = (time.time() - t) / PILOT
    epochs = int(min(300_000, max(1000, minutes * 60 / per_epoch)) // 1000 * 1000)
    refit_epochs = int(min(20_000, max(1000, REFIT_MINUTES * 60 / per_epoch)) // 1000 * 1000)
    rec["pilot_seconds_per_epoch_upper"] = per_epoch
    rec["epochs"] = epochs
    rec["refit_epochs"] = refit_epochs
    say(f"shape {R},{B},{C}: pilot {rec['pilot']}, main {epochs} epochs")
    params, rec["trained"] = train(params, epochs, SHIFT, 0.010)
    fact = as_np(params)
    np.savez(OUT / f"fit1_{R}_{B}_{C}.npz", **fact)
    say(f"shape {R},{B},{C}: trained {rec['trained']}")
    kin = kit_load_inputs(SYSTEM, fact)
    rec["encoded"] = [judge(fact, encode_inputs(kin, TREE, b), b, f"{R},{B},{C} trained") for b in (10, 9, 8, 7)]
    save()
    # refit with the two-body vectors frozen at their decoded values
    rec["refit"] = []
    for b in (7,):
        u = fact["U"].reshape(-1, 76)
        u = u / np.linalg.norm(u, axis=1, keepdims=True)
        words2 = angles_to_words(tree_angles(u, TREE), b)
        vecs = words_to_vectors(words2, TREE, b).reshape(R, B, 76)
        frozen = {**SHIFT, "U": jnp.asarray(vecs, dtype=df_thc_sga.dtype)}
        start = {**{k: jnp.asarray(fact[k], dtype=df_thc_sga.dtype) for k in ("W", "H2_I")}, **frozen}
        p2, v2 = train(start, refit_epochs, frozen, 0.017)
        f2 = as_np(p2)
        f2["U"] = vecs
        np.savez(OUT / f"fit1_{R}_{B}_{C}_refit{b}.npz", **f2)
        words = encode_inputs(kit_load_inputs(SYSTEM, f2), TREE, b)
        r = judge(f2, words, b, f"{R},{B},{C} refit")
        r["trainer_values"] = v2
        r["two_body_words_changed_by_reencoding"] = int(np.sum(words[76:] != words2))
        rec["refit"].append(r)
    return rec


for k, (R, B, C) in enumerate(SHAPES):
    left = BUDGET - (time.time() - T0)
    if left < 40 * 60:
        LOG["notes"].append(f"stopped before {R},{B},{C}: {left:.0f} s left")
        break
    minutes = min(MAIN_MINUTES, max(10, (left / 60 - 30 - REFIT_MINUTES) / (len(SHAPES) - k)))
    stage(f"B_C_{R}_{B}_{C}", lambda: fit_shape(R, B, C, minutes=minutes))
say("done")
save()
