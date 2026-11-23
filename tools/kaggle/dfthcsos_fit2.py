"""Involute dfthcsos fit 2 (written by Claude). Read only; nothing is submitted.

From fit 1's trained factorizations (attached as input, fit1_R_B_C.npz), at
7 bits:

1. nearest: the two-body rows rounded to their nearest words, the one-body
   words chosen by our optimizer (vqcc/dfthcsos_words.py), judged;
2. fit 1's refit (fit1_R_B_C_refit7.npz, if present), judged the same way;
3. for a few penalty strengths, the rows trained towards the word grid
   with vqcc/dfthcsos_qat.py ("soft", the hosts' DF-THC cost as the fit
   term), rounded, the weights refit with those rows frozen (the hosts'
   trainer), the one-body words chosen by our optimizer, judged.

Both our modules are embedded below and checked by their SHA-256. Every
table is judged by the competition's verifier (evaluate_words), with T and
Q priced for our own loaders as in fit 1. Results: /kaggle/working/fit2.json,
and per candidate the factorization (.npz) and its word table (.npy), which
are competition-derived and stay out of the repository.
"""
import glob, hashlib, json, math, pathlib, subprocess, sys, time, traceback, types

import numpy as np

OUT = pathlib.Path("/kaggle/working")
T0 = time.time()
LOG = {"runs": [], "notes": []}
BROT = 7
N = 76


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
    if hasattr(o, "item") and np.ndim(o) == 0:
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


def save():
    (OUT / "fit2.json").write_text(json.dumps(LOG, indent=1, default=plain))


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
# the arms: soft training at a few penalty strengths, and straight-through
ARMS = ([("soft", 0.003), ("soft", 0.01), ("soft", 0.03), ("soft", 0.1), ("ste", None)] if ON_GPU
        else [("soft", 0.01), ("soft", 0.03), ("ste", None)])
LOG["setup"] = {"jax": jax.__version__, "devices": [str(d) for d in jax.devices()], "on_gpu": ON_GPU,
                "budget_s": BUDGET, "arms": ARMS, "brot": BROT}
say(LOG["setup"])

KEYS = ("U", "W", "H2_I", "H1_I", "Hsym_lower")
sample = next(ROOT.glob("sample_submission/**/submission.npz"))
with np.load(sample, allow_pickle=False) as z:
    TREE = np.asarray(z["tree_edges"], dtype=np.int64)
REFERENCE_SCORE = 3355599588.3
GAP_FLOOR = 3.914898
REF = Initialize(tq.PACKAGED_FCIDUMP, -22140.27335)
SHIFT = tq.frozen_symmetry_params(REF)
FLOORS = {"lambda_floor": 49.0, "sos_gap_floor": GAP_FLOOR + 0.015}
EPS = 0.017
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


def judge(fact, two_body_words, label, stem):
    """The verifier's metrics for the table: our one-body words, then these two-body words."""
    vin = vf.load_inputs({k: np.asarray(v, dtype=np.float64) for k, v in fact.items()})
    rows2 = words_mod.decode(two_body_words, TREE, BROT)
    h1p = h1_prime(vin, rows2)
    W1, hist = words_mod.optimize_one_body(h1p, TREE, BROT, sweeps=600)  # within 0.5% of converged at 7 bits
    table = np.concatenate([W1, two_body_words]).astype(np.int64)
    m = vf.evaluate_words(vin, table, TREE, BROT)
    R, B, C = vin.w.shape
    h = vf.heuristic_costs(vin.num_orbitals, R, B, C, BROT)
    rows = int(table.shape[0])
    sel = math.ceil(math.log2(rows))
    J = (vf.QUBIT_CAP - sel - (sel - 1)) // BROT
    K = math.ceil(75 / J)
    T = 2 * K * (rows - 2) + h["toffoli"]
    Q = h["persistent_qubits"] + J * BROT + max(h["temporary_qubits"], sel - 1)  # as vqcc/dfthcsos_costs.py prices our lookup
    ok = bool(vf.passes_accuracy(m))
    score = float(m["lambda_eff"]) * T * Q if ok else None
    rec = {"label": label, "R_B_C": [R, B, C], "rows": rows, "J": J, "T": T, "Q": Q,
           "metrics": {k: plain(v) for k, v in m.items()}, "passes": ok, "score_estimate": score,
           "ratio_estimate": REFERENCE_SCORE / score if score else None,
           "h1p_fro": float(np.linalg.norm(h1p)), "one_body_check": abs(words_mod.error_1(W1, h1p, TREE, BROT) - m["error_1"]),
           "one_body_sweeps": len(hist) - 1}
    np.savez(OUT / f"{stem}.npz", **{k: np.asarray(v) for k, v in fact.items()})
    np.save(OUT / f"{stem}_words.npy", table)
    say(label, "passes" if ok else "fails",
        {k: rec["metrics"].get(k) for k in ("error_1", "error_2", "Lambda", "E_gap", "lambda_eff")},
        f"T={T} Q={Q} ratio~{rec['ratio_estimate']}")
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


def run_one(path, budget):
    """Everything for one input, within `budget` seconds."""
    t_start = time.time()
    stem = pathlib.Path(path).stem
    with np.load(path, allow_pickle=False) as z:
        fact = {k: np.asarray(z[k], dtype=np.float64) for k in KEYS}
    R, B, C = fact["W"].shape
    rec = {"input": stem, "R_B_C": [R, B, C], "arms": []}
    u = fact["U"].reshape(-1, N)
    t_exact = words_mod.angles(u, TREE) * (1 << (BROT - 1))
    w_near = qat.words(t_exact, BROT)
    rec["nearest"] = judge(fact, w_near, f"{stem} nearest", f"fit2_{stem}_nearest")
    save()
    refit1 = pathlib.Path(path).with_name(f"{stem}_refit7.npz")
    if refit1.exists():
        with np.load(refit1, allow_pickle=False) as z:
            f1 = {k: np.asarray(z[k], dtype=np.float64) for k in KEYS}
        rec["fit1_refit"] = judge(f1, words_mod.encode(f1["U"].reshape(-1, N), TREE, BROT),
                                  f"{stem} fit 1 refit", f"fit2_{stem}_fit1refit")
        save()
    # time per epoch of the cost, to size the arms
    g = jax.jit(jax.grad(lambda tt: cost({"W": jnp.asarray(fact["W"], DT), "H2_I": jnp.asarray(fact["H2_I"], DT),
                                          "U": qat.decode(tt, TREE, BROT)})))
    tt0 = jnp.asarray(t_exact.reshape(R, B, N - 1), dtype=DT)
    g(tt0).block_until_ready()
    t = time.time()
    for _ in range(5):
        g(tt0).block_until_ready()
    per_epoch = (time.time() - t) / 5
    rec["seconds_per_epoch"] = per_epoch
    # each arm judges twice (about 6 minutes each); the rest is training and refit
    left = budget - (time.time() - t_start) - 2 * len(ARMS) * 360
    arm_seconds = max(300.0, left / len(ARMS) * 0.8)
    refit_seconds = max(120.0, left / len(ARMS) * 0.2)
    say(f"{stem}: {per_epoch:.4f} s per epoch; {arm_seconds:.0f} s per arm, {refit_seconds:.0f} s per refit")
    for mode, mu in ARMS:
        name = f"soft{mu}" if mode == "soft" else "ste"
        arm = {"mode": mode, "mu_max": mu}
        try:
            epochs = int(min(200_000, arm_seconds / per_epoch) // 10 * 10)
            kwargs = {"mu_max": mu, "lr_t": 3e-3} if mode == "soft" else {"lr_t": 5e-3}
            tq_, others, best = qat.train(cost, t_exact.reshape(R, B, N - 1).astype(np.float32),
                                          {"W": fact["W"].astype(np.float32), "H2_I": fact["H2_I"].astype(np.float32)},
                                          TREE, BROT, epochs=epochs, mode=mode, seconds=arm_seconds,
                                          log=lambda s: say(f"{name}:", s), **kwargs)
            w2 = qat.words(tq_.reshape(-1, N - 1), BROT)
            rows = words_mod.decode(w2, TREE, BROT).reshape(R, B, N)
            arm.update(epochs=epochs, best_rounded_cost=best,
                       words_moved=int(np.sum(w2 != w_near)), words_total=int(w2.size))
            fq = {**fact, "W": others["W"].astype(np.float64), "H2_I": others["H2_I"].astype(np.float64),
                  "U": rows}
            arm["trained"] = judge(fq, w2, f"{stem} {name}", f"fit2_{stem}_{name}")
            fr = refit(fq, rows, int(min(30_000, max(1000, refit_seconds / per_epoch)) // 10 * 10))
            arm["refit"] = judge(fr, w2, f"{stem} {name} refit", f"fit2_{stem}_{name}_refit")
        except Exception:
            arm["error"] = traceback.format_exc()
            say("arm failed", arm["error"])
        rec["arms"].append(arm)
        save()
    return rec


# one input per file name (two attached runs may carry the same shape; the first wins)
found = {}
for p in sorted(glob.glob("/kaggle/input/**/fit1_*.npz", recursive=True)):
    if "_refit" not in p:
        found.setdefault(pathlib.Path(p).name, p)
inputs = list(found.values())
# Each input costs at least two judges plus, per arm, a 300 s training floor,
# a 120 s refit floor and two judges: about 1.6 h for five arms. Two inputs
# fit a GPU's 5-hour budget, one a CPU's 10.5 hours with its longer arms.
if len(inputs) > (2 if ON_GPU else 1):
    LOG["notes"].append(f"{len(inputs)} inputs attached; judging the first {2 if ON_GPU else 1}")
inputs = inputs[:2] if ON_GPU else inputs[:1]
LOG["inputs"] = inputs
if not inputs:
    LOG["notes"].append("no fit1_*.npz attached; nothing to do")
for k, p in enumerate(inputs):
    try:
        share = (BUDGET - (time.time() - T0) - 10 * 60) / (len(inputs) - k)
        LOG["runs"].append(run_one(p, share))
    except Exception:
        LOG["notes"].append(traceback.format_exc())
        say("FAILED", traceback.format_exc())
    save()
say("done")
save()
