"""Involute dfthcsos round 2 (written by Claude). Read only; nothing is submitted.

Our own chemistry step for round 2 of the own track (the founder, 2026-11-29).
It starts from the competition's reference factorization, the sample's
submission.npz, and tries to lower its cost in two ways:

- r12: keep the sample's own 12-bit two-body words, and refit the weights
  (W, H2_I) with the hosts' trainer, the rows frozen at their decoded values.
  The aim is a lower lambda_eff within the two-body limit: the loaders' T and
  Q stay as they are.
- at 11 bits, where T falls by about 9% (docs/analysis/dfthcsos-baseline.md),
  but plain rounding fails on error_2 (25.0 mHa, docs/analysis/
  dfthcsos-starter-kit.md):
  - n11: the two-body rows rounded to their nearest 11-bit words, then the
    weights refit;
  - ste11 and soft11: the rows trained towards the 11-bit grid by
    vqcc/dfthcsos_qat.py (straight-through rounding; or a soft penalty, mu up
    to 0.01), the hosts' DF-THC cost as the fit term, then rounded and refit.

Every table is judged by the competition's verifier (evaluate_words), with our
one-body words (vqcc/dfthcsos_words.py) and T and Q priced for our own loaders
(vqcc/dfthcsos_v1.py), as in fit 2. A table is "usable" only if it passes the
verifier's accuracy checks with error_2 at most 19.5 mHa. That margin is for
the open question of topic 762844 (docs/watch/2026-11-29.md): whether the
bounds must hold for the weights a 10-bit alias prepares.

Results: /kaggle/working/round2.json, and per arm the factorization (.npz) and
its word table (.npy). These are competition-derived and stay out of the
repository.
"""
import glob, hashlib, json, math, pathlib, subprocess, sys, time, traceback, types

import numpy as np

OUT = pathlib.Path("/kaggle/working")
T0 = time.time()
LOG = {"arms": [], "notes": []}
N = 76
USABLE_ERROR_2 = 0.0195


def load_module(name, src, sha):
    assert hashlib.sha256(src.encode()).hexdigest() == sha, f"embedded {name} changed"
    mod = types.ModuleType(name)
    sys.modules[name] = mod
    exec(compile(src, name, "exec"), mod.__dict__)
    LOG.setdefault("modules", {})[name] = sha
    return mod


# dfthcsos_qat imports jax and optax, so they come first; optax is installed
# only if missing, which needs the internet on
import jax  # noqa: E402
import jax.numpy as jnp  # noqa: E402

try:
    import optax  # noqa: E402,F401
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "optax"], check=True)

words_mod = load_module("vqcc.dfthcsos_words", r'''@@SRC:vqcc/dfthcsos_words.py@@''',
                        "@@SHA256:vqcc/dfthcsos_words.py@@")
qat = load_module("vqcc.dfthcsos_qat", r'''@@SRC:vqcc/dfthcsos_qat.py@@''',
                  "@@SHA256:vqcc/dfthcsos_qat.py@@")


def say(*a):
    print(f"[{time.time() - T0:7.0f}s]", *a, flush=True)


def plain(o):
    if o is None or isinstance(o, (bool, int, float, str)):
        return o
    if hasattr(o, "item") and np.ndim(o) == 0:
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


def save():
    (OUT / "round2.json").write_text(json.dumps(LOG, indent=1, default=plain))


comp = glob.glob("/kaggle/input/**/verify_submission_invsqrt.py", recursive=True)
ROOT = pathlib.Path(comp[0]).parents[2]
KIT = pathlib.Path(glob.glob("/kaggle/input/**/starter_kit/pyproject.toml", recursive=True)[0]).parent
sys.path[:0] = [str(KIT), str(ROOT / "kickmix"), str(ROOT / "verifiers")]
from dfthcsos import verify as vf  # noqa: E402  the judge
from dfthc import df_thc_sga  # noqa: E402
from dfthc.train_df_thc_sga import Initialize, Train  # noqa: E402
from starter.task1_factorization import train_df_thc_qaggle as tq  # noqa: E402

ON_GPU = jax.default_backend() != "cpu"
BUDGET = (5.0 if ON_GPU else 10.5) * 3600
ARMS_11 = [("ste", None), ("soft", 0.01)]
LOG["setup"] = {"jax": jax.__version__, "devices": [str(d) for d in jax.devices()], "on_gpu": ON_GPU,
                "budget_s": BUDGET, "arms_11": ARMS_11, "usable_error_2": USABLE_ERROR_2}
say(LOG["setup"])

KEYS = ("U", "W", "H2_I", "H1_I", "Hsym_lower")
sample = next(ROOT.glob("sample_submission/**/submission.npz"))
with np.load(sample, allow_pickle=False) as z:
    TREE = np.asarray(z["tree_edges"], dtype=np.int64)
    SAMPLE_WORDS = np.asarray(z["angle_words"], dtype=np.int64)
    FACT = {k: np.asarray(z[k], dtype=np.float64) for k in KEYS}
    LOG["sample_keys"] = list(z.files)
LOG["sample_sha256"] = hashlib.sha256(sample.read_bytes()).hexdigest()
REFERENCE_SCORE = 3355599588.3
GAP_FLOOR = 3.914898
REF = Initialize(tq.PACKAGED_FCIDUMP, -22140.27335)
SHIFT = tq.frozen_symmetry_params(REF)
FLOORS = {"lambda_floor": 49.0, "sos_gap_floor": GAP_FLOOR + 0.015}
EPS = 0.019  # the trainer's target for the two-body error; the limit is 0.020
DT = df_thc_sga.dtype
H1_THC = None


def h1_prime(vin, two_body_rows):
    """h1' from the decoded two-body rows, as the verifier builds it."""
    global H1_THC
    if H1_THC is None:
        tei = np.asarray(vin.ref["tei"], dtype=np.float64)
        H1_THC = np.asarray(vin.ref["oei"], dtype=np.float64) - 0.5 * np.einsum("prrq->pq", tei)
    R, B, _ = vin.w.shape
    coef = np.einsum("rc,rbc->rb", vin.W, vin.w)
    u = two_body_rows.reshape(R, B, N)
    wx = np.einsum("rb,rbp,rbq->pq", coef, u, u)
    wx = np.tril(wx) + np.tril(wx, -1).T
    return H1_THC - 0.5 * vin.ref["electrons"] * vin.S + vin.beta_1 * np.eye(N) - wx


def price(vin, rows, brot):
    """T and Q for our own loaders (one lookup per batch), as vqcc/dfthcsos_costs.py prices them."""
    R, B, C = vin.w.shape
    h = vf.heuristic_costs(vin.num_orbitals, R, B, C, brot)
    sel = math.ceil(math.log2(rows))
    J = (vf.QUBIT_CAP - sel - (sel - 1)) // brot
    K = math.ceil(75 / J)
    T = 2 * K * (rows - 2) + h["toffoli"]
    Q = h["persistent_qubits"] + J * brot + max(h["temporary_qubits"], sel - 1)
    return J, K, T, Q


def judge(fact, two_body_words, brot, label, stem, one_body=None):
    """The verifier's metrics: our one-body words (or `one_body`), then these two-body words."""
    vin = vf.load_inputs({k: np.asarray(v, dtype=np.float64) for k, v in fact.items()})
    if one_body is None:
        rows2 = words_mod.decode(two_body_words, TREE, brot)
        h1p = h1_prime(vin, rows2)
        W1, hist = words_mod.optimize_one_body(h1p, TREE, brot, sweeps=600)
    else:
        W1, hist, h1p = np.asarray(one_body, dtype=np.int64), [None], None
    table = np.concatenate([W1, two_body_words]).astype(np.int64)
    m = vf.evaluate_words(vin, table, TREE, brot)
    rows = int(table.shape[0])
    J, K, T, Q = price(vin, rows, brot)
    ok = bool(vf.passes_accuracy(m))
    usable = ok and float(m["error_2"]) <= USABLE_ERROR_2
    score = float(m["lambda_eff"]) * T * Q
    rec = {"label": label, "brot": brot, "R_B_C": list(vin.w.shape), "rows": rows, "J": J, "K": K, "T": T, "Q": Q,
           "metrics": {k: plain(v) for k, v in m.items()}, "passes": ok, "usable": usable,
           "score_estimate": score, "ratio_estimate": REFERENCE_SCORE / score,
           "one_body_sweeps": len(hist) - 1}
    if h1p is not None:
        rec["h1p_fro"] = float(np.linalg.norm(h1p))
        rec["one_body_check"] = abs(words_mod.error_1(W1, h1p, TREE, brot) - float(m["error_1"]))
    np.savez(OUT / f"{stem}.npz", **{k: np.asarray(v) for k, v in fact.items()})
    np.save(OUT / f"{stem}_words.npy", table)
    rec["files"] = [f"{stem}.npz", f"{stem}_words.npy"]
    say(label, "usable" if usable else ("passes" if ok else "fails"),
        {k: rec["metrics"].get(k) for k in ("error_1", "error_2", "Lambda", "E_gap", "lambda_eff")},
        f"T={T} Q={Q} ratio~{rec['ratio_estimate']:.4f}")
    return rec


def cost(full):
    return df_thc_sga.Compute_qaggle_df_thc_cost_function({**full, **SHIFT}, REF, 1e-4, "DF-THC-SOS",
                                                          epsilon_dfthc=EPS, **FLOORS)["cost"]


def refit(fact, rows, epochs):
    """The weights refit with the rows frozen (the hosts' trainer)."""
    frozen = {**SHIFT, "U": jnp.asarray(rows, dtype=DT)}
    start = {**{k: jnp.asarray(fact[k], dtype=DT) for k in ("W", "H2_I")}, **frozen}
    sol = Train(generating_set="Qaggle", method="DF-THC-SOS", epochs=epochs, learning_rate=1e-3, rho=1e-4,
                params=start, ref=REF, print_interval=max(1000, epochs // 10), epsilon_dfthc=EPS,
                frozen_params=frozen, **FLOORS)
    p = sol["params_best"]
    out = {k: np.asarray(p[k], dtype=np.float64) for k in KEYS}
    out["U"] = np.asarray(rows, dtype=np.float64)
    return out


def arm(name, fn):
    rec = {"name": name, "started_s": round(time.time() - T0)}
    try:
        rec.update(fn())
    except Exception:
        rec["error"] = traceback.format_exc()
        say(name, "failed", rec["error"])
    rec["ended_s"] = round(time.time() - T0)
    LOG["arms"].append(rec)
    save()
    return rec


R, B, C = FACT["W"].shape
LOG["R_B_C"] = [R, B, C]

# 0. The sample as it is, and with our one-body words: our pipeline must give its known figures.
arm("sample", lambda: {"as_is": judge(FACT, SAMPLE_WORDS[N:], 12, "sample as is", "r2_sample", one_body=SAMPLE_WORDS[:N]),
                       "our_one_body": judge(FACT, SAMPLE_WORDS[N:], 12, "sample, our one-body words", "r2_sample1")})

# time per epoch of the cost at the reference's shape, to size the arms
u_exact = FACT["U"].reshape(-1, N)
t11 = words_mod.angles(u_exact, TREE) * (1 << (11 - 1))
try:
    g = jax.jit(jax.grad(lambda tt: cost({"W": jnp.asarray(FACT["W"], DT), "H2_I": jnp.asarray(FACT["H2_I"], DT),
                                          "U": qat.decode(tt, TREE, 11)})))
    tt0 = jnp.asarray(t11.reshape(R, B, N - 1), dtype=DT)
    g(tt0).block_until_ready()
    t = time.time()
    for _ in range(5):
        g(tt0).block_until_ready()
    PER_EPOCH = (time.time() - t) / 5
    del g, tt0
except Exception:
    # the training arms need this gradient; without it only the refits run
    LOG["notes"].append("timing the cost's gradient failed; training arms skipped:\n" + traceback.format_exc())
    say("timing failed", LOG["notes"][-1])
    PER_EPOCH, ARMS_11 = 0.5, []
LOG["seconds_per_epoch"] = PER_EPOCH
# four judges per training arm and two per refit arm, about 6 minutes each
left = BUDGET - (time.time() - T0) - 10 * 360 - 15 * 60
REFIT_S = max(300.0, left * 0.12)
TRAIN_S = max(600.0, (left - (2 + len(ARMS_11)) * REFIT_S) / max(1, len(ARMS_11)))
say(f"{PER_EPOCH:.4f} s per epoch; refits {REFIT_S:.0f} s, training arms {TRAIN_S:.0f} s")
save()


def epochs_for(seconds):
    return int(min(200_000, max(1000, seconds / PER_EPOCH)) // 10 * 10)


# 1. r12: the sample's 12-bit words kept, the weights refit.
def r12():
    w2 = SAMPLE_WORDS[N:]
    rows = words_mod.decode(w2, TREE, 12).reshape(R, B, N)
    fr = refit(FACT, rows, epochs_for(REFIT_S))
    return {"refit": judge(fr, w2, 12, "r12 refit", "r2_r12")}


arm("r12", r12)


# 2. n11: nearest 11-bit words, then refit.
W_NEAR11 = qat.words(t11, 11)


def n11():
    rows = words_mod.decode(W_NEAR11, TREE, 11).reshape(R, B, N)
    f = {**FACT, "U": rows}
    out = {"nearest": judge(f, W_NEAR11, 11, "n11 nearest", "r2_n11")}
    fr = refit(f, rows, epochs_for(REFIT_S))
    out["refit"] = judge(fr, W_NEAR11, 11, "n11 refit", "r2_n11_refit")
    return out


arm("n11", n11)


# 3. trained towards the 11-bit grid, then rounded and refit.
def trained(mode, mu):
    name = f"soft{mu}" if mode == "soft" else "ste"
    kwargs = {"mu_max": mu, "lr_t": 3e-3} if mode == "soft" else {"lr_t": 5e-3}
    tq_, others, best = qat.train(cost, t11.reshape(R, B, N - 1).astype(np.float32),
                                  {"W": FACT["W"].astype(np.float32), "H2_I": FACT["H2_I"].astype(np.float32)},
                                  TREE, 11, epochs=epochs_for(TRAIN_S), mode=mode, seconds=TRAIN_S,
                                  log=lambda s: say(f"{name}:", s), **kwargs)
    w2 = qat.words(tq_.reshape(-1, N - 1), 11)
    rows = words_mod.decode(w2, TREE, 11).reshape(R, B, N)
    out = {"mode": mode, "mu_max": mu, "best_rounded_cost": best,
           "words_moved": int(np.sum(w2 != W_NEAR11)), "words_total": int(w2.size)}
    fq = {**FACT, "W": others["W"].astype(np.float64), "H2_I": others["H2_I"].astype(np.float64), "U": rows}
    out["trained"] = judge(fq, w2, 11, f"{name} at 11 bits, trained", f"r2_{name}_b11")
    fr = refit(fq, rows, epochs_for(REFIT_S))
    out["refit"] = judge(fr, w2, 11, f"{name} at 11 bits, refit", f"r2_{name}_b11_refit")
    return out


for mode, mu in ARMS_11:
    if BUDGET - (time.time() - T0) < 0.5 * TRAIN_S:
        LOG["notes"].append(f"{mode} {mu}: skipped, out of time")
        continue
    arm(f"{mode}{'' if mu is None else mu}-11", lambda mode=mode, mu=mu: trained(mode, mu))

# the cheapest usable table, if any
best = None
for a in LOG["arms"]:
    for k, rec in a.items():
        if isinstance(rec, dict) and rec.get("usable") and (best is None or rec["score_estimate"] < best["score_estimate"]):
            best = rec
LOG["best_usable"] = best
say("done; best usable:", best and {k: best[k] for k in ("label", "T", "Q", "ratio_estimate")})
save()
