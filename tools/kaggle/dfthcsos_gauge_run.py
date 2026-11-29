"""Involute dfthcsos gauge (written by Claude). Read only; nothing is submitted.

Applies vqcc/dfthcsos_gauge.py (an orthogonal rotation of each group's weights,
from Gemini's Theorem 1) to chemistry tables, and has the competition's verifier
judge each before and after, with the same words (so the same loaders):
- the sample's own table (the competition's reference factorization) at 12 bits;
- every usable table of "Involute dfthcsos round 2", if its output is attached.

For each, it checks that error_1, error_2 and E_gap are unchanged and that
Lambda falls by what the module predicts (its l1 term), then records lambda_eff.
It writes chem_best.json: the cheapest usable table, gauged or not, in the
format tools/kaggle/own_submit.py reads (its "files", "brot", "J", "label",
"metrics", "T", "Q"). The tables are competition-derived and stay out of the
repository.
"""
import glob, hashlib, json, math, pathlib, sys, time, traceback, types

import numpy as np

OUT = pathlib.Path("/kaggle/working")
T0 = time.time()
LOG = {"tables": [], "notes": []}
N = 76
USABLE_ERROR_2 = 0.0195


def load_module(name, src, sha):
    assert hashlib.sha256(src.encode()).hexdigest() == sha, f"embedded {name} changed"
    mod = types.ModuleType(name)
    sys.modules[name] = mod
    exec(compile(src, name, "exec"), mod.__dict__)
    LOG.setdefault("modules", {})[name] = sha
    return mod


gauge_mod = load_module("vqcc.dfthcsos_gauge", r'''@@SRC:vqcc/dfthcsos_gauge.py@@''', "@@SHA256:vqcc/dfthcsos_gauge.py@@")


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
    (OUT / "gauge.json").write_text(json.dumps(LOG, indent=1, default=plain))


comp = glob.glob("/kaggle/input/**/verify_submission_invsqrt.py", recursive=True)
roots = {pathlib.Path(p).parents[2] for p in comp}
roots = [r for r in roots if (r / "kickmix").is_dir() and (r / "sample_submission").is_dir()]
assert len(roots) == 1, roots
ROOT = roots[0]
sys.path[:0] = [str(ROOT / "kickmix"), str(ROOT / "verifiers")]
from dfthcsos import verify as vf  # noqa: E402  the judge

KEYS = ("U", "W", "H2_I", "H1_I", "Hsym_lower")
REFERENCE_SCORE = 3355599588.3
sample = next(ROOT.glob("sample_submission/**/submission.npz"))
with np.load(sample, allow_pickle=False) as z:
    TREE = np.asarray(z["tree_edges"], dtype=np.int64)
    SAMPLE_WORDS = np.asarray(z["angle_words"], dtype=np.int64)
    SAMPLE = {k: np.asarray(z[k], dtype=np.float64) for k in KEYS}


def price(vin, rows, brot):
    R, B, C = vin.w.shape
    h = vf.heuristic_costs(vin.num_orbitals, R, B, C, brot)
    sel = math.ceil(math.log2(rows))
    J = (vf.QUBIT_CAP - sel - (sel - 1)) // brot
    K = math.ceil(75 / J)
    return J, 2 * K * (rows - 2) + h["toffoli"], h["persistent_qubits"] + J * brot + max(h["temporary_qubits"], sel - 1)


def judge(fact, words, brot):
    vin = vf.load_inputs({k: np.asarray(v, dtype=np.float64) for k, v in fact.items()})
    m = {k: plain(v) for k, v in vf.evaluate_words(vin, words, TREE, brot).items()}
    J, T, Q = price(vin, int(words.shape[0]), brot)
    ok = bool(vf.passes_accuracy(m))
    return {"metrics": m, "passes": ok, "usable": ok and m["error_2"] <= USABLE_ERROR_2,
            "J": J, "T": T, "Q": Q, "brot": brot, "score_estimate": m["lambda_eff"] * T * Q,
            "ratio_estimate": REFERENCE_SCORE / (m["lambda_eff"] * T * Q)}


def one(label, fact, words, brot, stem):
    rec = {"label": label, "brot": brot}
    try:
        rec["before"] = judge(fact, words, brot)
        t = time.time()
        W2, om2, hist = gauge_mod.gauge(fact["W"], fact["H2_I"], sweeps=30, log=lambda s: say(label, s))
        rec["gauge"] = {"seconds": round(time.time() - t, 1), "sweeps": len(hist) - 1, "l1_before": hist[0],
                        "l1_after": hist[-1], "history": hist}
        g = {**fact, "W": W2, "H2_I": om2}
        rec["after"] = judge(g, words, brot)
        b, a = rec["before"]["metrics"], rec["after"]["metrics"]
        rec["checks"] = {
            "error_1_delta": a["error_1"] - b["error_1"], "error_2_delta": a["error_2"] - b["error_2"],
            "E_gap_delta": a["E_gap"] - b["E_gap"],
            "Lambda_delta_verifier": a["Lambda"] - b["Lambda"], "Lambda_delta_predicted": hist[-1] - hist[0],
        }
        c = rec["checks"]
        rec["checks"]["unchanged"] = all(abs(c[k]) < 1e-9 for k in ("error_1_delta", "error_2_delta", "E_gap_delta"))
        rec["checks"]["lambda_as_predicted"] = abs(c["Lambda_delta_verifier"] - c["Lambda_delta_predicted"]) < 1e-6
        np.savez(OUT / f"{stem}.npz", **{k: np.asarray(v) for k, v in g.items()})
        np.save(OUT / f"{stem}_words.npy", words)
        rec["files"] = [f"{stem}.npz", f"{stem}_words.npy"]
        say(label, "lambda_eff", b["lambda_eff"], "->", a["lambda_eff"], rec["checks"])
    except Exception:
        rec["error"] = traceback.format_exc()
        say(label, "failed", rec["error"])
    LOG["tables"].append(rec)
    save()
    return rec


one("sample, 12 bits", SAMPLE, SAMPLE_WORDS, 12, "g_sample12")

found = [pathlib.Path(p) for p in glob.glob("/kaggle/input/**/round2.json", recursive=True)]
LOG["round2_json"] = [str(p) for p in found]
if len(found) == 1:
    r2 = json.loads(found[0].read_text())
    seen = set()
    for arm in r2.get("arms", []):
        for rec in arm.values():
            if isinstance(rec, dict) and rec.get("usable") and rec.get("files") and rec["label"] not in seen:
                seen.add(rec["label"])
                npz_file, words_file = (found[0].parent / f for f in rec["files"])
                if not (npz_file.exists() and words_file.exists()):
                    LOG["notes"].append(f"{rec['label']}: its files are not attached; skipped")
                    continue
                with np.load(npz_file, allow_pickle=False) as z:
                    fact = {k: np.asarray(z[k], dtype=np.float64) for k in KEYS}
                words = np.load(words_file, allow_pickle=False).astype(np.int64)
                stem = "g_" + "".join(ch if ch.isalnum() else "_" for ch in rec["label"])
                one(rec["label"], fact, words, int(rec["brot"]), stem)

# the cheapest usable table, gauged only if the gauge passed its checks
best = None
for rec in LOG["tables"]:
    if "after" not in rec or not rec.get("checks", {}).get("unchanged") or not rec["checks"].get("lambda_as_predicted"):
        continue
    a = rec["after"]
    if a["usable"] and (best is None or a["score_estimate"] < best["score_estimate"]):
        best = {"label": rec["label"] + ", gauged", "files": rec["files"], "brot": rec["brot"], "J": a["J"],
                "T": a["T"], "Q": a["Q"], "metrics": a["metrics"], "score_estimate": a["score_estimate"],
                "ratio_estimate": a["ratio_estimate"]}
(OUT / "chem_best.json").write_text(json.dumps({"best_usable": best}, indent=1, default=plain))
LOG["best_usable"] = best
say("done; best usable:", best and {k: best[k] for k in ("label", "T", "Q", "ratio_estimate")})
save()
