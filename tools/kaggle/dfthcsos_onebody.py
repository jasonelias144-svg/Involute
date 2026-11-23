"""Involute dfthcsos one-body run 1 (written by Claude). Read only; nothing is submitted.

CPU only. On the reference factorization (the sample submission), at 12
down to 7 bits:

1. the hosts' encoder (starter kit, Part 2) makes the words, and the
   competition's verifier judges them;
2. h1' is built from the decoded two-body rows, as the verifier builds it,
   and our own error_1 of the hosts' one-body words must equal the
   verifier's (the check that our h1' is the verifier's);
3. our optimizer (vqcc/dfthcsos_words.py, embedded below and checked by its
   SHA-256) chooses the 76 one-body words, and the verifier judges the
   table again, with the two-body words unchanged.

It answers how far error_1 falls on the real h1', and what ||h1'||_F the
7-bit route needs. Factorizations from an earlier run attached as input
(fit1_*.npz) are judged the same way at 10 down to 7 bits. Results:
/kaggle/working/onebody1.json (metrics only).
"""
import glob, hashlib, json, pathlib, sys, time, types

import numpy as np

OUT = pathlib.Path("/kaggle/working")
T0 = time.time()
LOG = {"rows": [], "notes": []}

MODULE_SHA256 = "@@MODULE_SHA256@@"
MODULE_SRC = r'''@@MODULE_SRC@@'''
assert hashlib.sha256(MODULE_SRC.encode()).hexdigest() == MODULE_SHA256, "embedded module changed"
words_mod = types.ModuleType("dfthcsos_words")
exec(compile(MODULE_SRC, "vqcc/dfthcsos_words.py", "exec"), words_mod.__dict__)
LOG["module_sha256"] = MODULE_SHA256


def say(*a):
    print(f"[{time.time() - T0:7.0f}s]", *a, flush=True)


def plain(o):
    if isinstance(o, np.ndarray):
        return o.tolist()
    if hasattr(o, "item"):
        return o.item()
    return str(o)


def save():
    (OUT / "onebody1.json").write_text(json.dumps(LOG, indent=1, default=plain))


comp = glob.glob("/kaggle/input/**/verify_submission_invsqrt.py", recursive=True)
ROOT = pathlib.Path(comp[0]).parents[2]
KIT = pathlib.Path(glob.glob("/kaggle/input/**/starter_kit/pyproject.toml", recursive=True)[0]).parent
sys.path[:0] = [str(KIT), str(ROOT / "kickmix"), str(ROOT / "verifiers")]
from dfthcsos import verify as vf  # noqa: E402  the judge
from verifier.score import load_inputs as kit_load_inputs  # noqa: E402
from starter.task2_angles.encode import encode_inputs  # noqa: E402

SYSTEM = "FeMoCo76o113e"
N = 76
KEYS = ("U", "W", "H2_I", "H1_I", "Hsym_lower")
sample = next(ROOT.glob("sample_submission/**/submission.npz"))
with np.load(sample, allow_pickle=False) as z:
    ref_arrays = {k: np.array(z[k]) for k in z.files}
TREE = np.asarray(ref_arrays["tree_edges"], dtype=np.int64)
FACT = {k: np.asarray(ref_arrays[k], dtype=np.float64) for k in KEYS}
LOG["tree_is_log_depth_tree"] = bool(np.array_equal(TREE, words_mod.log_depth_tree(N)))
REFERENCE_BROTS = (12, 11, 10, 9, 8, 7)


def h1_prime(vin, h1_thc, coef, words, b):
    """h1' from the decoded two-body rows: H1_THC - (eta/2) S + beta_1 I - sum W X."""
    R, B, _ = vin.w.shape
    u = words_mod.decode(words[N:], TREE, b).reshape(R, B, N)
    wx = np.einsum("rb,rbp,rbq->pq", coef, u, u)
    wx = np.tril(wx) + np.tril(wx, -1).T
    return h1_thc - 0.5 * vin.ref["electrons"] * vin.S + vin.beta_1 * np.eye(N) - wx


KEEP = ("error_1", "error_2", "Lambda", "E_gap", "lambda_eff", "gap_in_domain")
H1_THC = None


def run(name, fact, brots):
    global H1_THC
    vin = vf.load_inputs(fact)
    kin = kit_load_inputs(SYSTEM, fact)
    if H1_THC is None:  # the reference integrals are the same for every factorization
        tei = np.asarray(vin.ref["tei"], dtype=np.float64)
        H1_THC = np.asarray(vin.ref["oei"], dtype=np.float64) - 0.5 * np.einsum("prrq->pq", tei)
        del tei
    coef = np.einsum("rc,rbc->rb", vin.W, vin.w)  # sum_c W^(rc) w_b^(rc)
    for b in brots:
        t = time.time()
        words = np.asarray(encode_inputs(kin, TREE, b), dtype=np.int64)
        m_kit = vf.evaluate_words(vin, words, TREE, b)
        h1p = h1_prime(vin, H1_THC, coef, words, b)
        lam = np.linalg.eigvalsh(h1p)
        ours_kit = words_mod.error_1(words[:N], h1p, TREE, b)
        W1, hist = words_mod.optimize_one_body(h1p, TREE, b, sweeps=2000)
        opt = words.copy()
        opt[:N] = W1
        m_opt = vf.evaluate_words(vin, opt, TREE, b)
        row = {
            "factorization": name,
            "R_B_C": list(vin.w.shape),
            "brot": b,
            "kit": {k: m_kit[k] for k in KEEP} | {"passes": vf.passes_accuracy(m_kit)},
            "our_error_1_of_kit_words": ours_kit,
            "h1p_check": abs(ours_kit - m_kit["error_1"]),
            "h1p_check_ok": bool(abs(ours_kit - m_kit["error_1"]) < 1e-9),  # our h1' is the verifier's
            "h1p_fro": float(np.linalg.norm(h1p)),
            "h1p_eigenvalues": {"min": float(lam.min()), "max": float(lam.max()),
                                "sum_abs": float(np.abs(lam).sum()), "fro": float(np.sqrt(np.sum(lam**2)))},
            "nearest_error_1": hist[0],
            "optimized": {k: m_opt[k] for k in KEEP} | {"passes": vf.passes_accuracy(m_opt)},
            "sweeps": len(hist) - 1,
            "history": [hist[i] for i in range(0, len(hist), max(1, len(hist) // 20))] + [hist[-1]],
            "one_body_words_changed": int(np.sum(W1 != words[:N])),
            "seconds": round(time.time() - t, 1),
        }
        LOG["rows"].append(row)
        say(f"{name} b={b} h1p_fro={row['h1p_fro']:.4f} check={row['h1p_check']:.2e}",
            f"error_1 kit={m_kit['error_1']:.5f} nearest={hist[0]:.5f} optimized={m_opt['error_1']:.5f}",
            f"error_2={m_kit['error_2']:.5f} sweeps={row['sweeps']}")
        save()


run("reference", FACT, REFERENCE_BROTS)
# Factorizations from an earlier run attached as input (fit 1's outputs), if any
for path in sorted(glob.glob("/kaggle/input/**/fit1_*.npz", recursive=True)):
    with np.load(path, allow_pickle=False) as z:
        fact = {k: np.asarray(z[k], dtype=np.float64) for k in KEYS if k in z.files}
    if len(fact) == len(KEYS):
        # a refit's rows are already 7-bit vectors: judge them only at 7
        run(pathlib.Path(path).stem, fact, (7,) if "_refit" in path else (10, 9, 8, 7))
    else:
        LOG["notes"].append(f"{path}: missing arrays, skipped")
say("done")
save()
