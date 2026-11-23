"""Involute dfthcsos scan 1 (written by Claude): the baseline factorization's
12-bit angle words re-rounded to fewer bits, scored by the official metric
functions; the costs of an ordinary QROM family at the widest batch that fits
the 128-qubit cap. Read only; nothing is submitted."""
import glob, json, math, pathlib, sys, time
import numpy as np
found = glob.glob("/kaggle/input/**/verify_submission_invsqrt.py", recursive=True)
ROOT = pathlib.Path(found[0]).parents[2]
sys.path[:0] = [str(ROOT / "kickmix"), str(ROOT / "verifiers")]
from dfthcsos import verify as vf
OUT = pathlib.Path("/kaggle/working")
npz_path = next(ROOT.glob("sample_submission/**/submission.npz"))
with np.load(npz_path, allow_pickle=False) as z:
    arrays = {k: np.array(z[k]) for k in z.files}
print("npz keys", {k: v.shape for k, v in arrays.items()}, flush=True)
words12 = arrays["angle_words"].astype(np.int64)
tree = arrays["tree_edges"]
fact = {k: arrays[k] for k in ("U", "W", "H2_I", "H1_I", "Hsym_lower")}
inputs = vf.load_inputs(fact)
R, B, C = inputs.w.shape
rows = words12.shape[0]
sel = math.ceil(math.log2(rows))
results = []
for b in range(12, 5, -1):
    t = time.time()
    if b == 12:
        words = words12
    else:
        shift = 12 - b
        words = ((words12 + (1 << (shift - 1))) >> shift) % (1 << b)
    m = vf.evaluate_words(inputs, words, tree, b)
    h = vf.heuristic_costs(inputs.num_orbitals, R, B, C, b)
    temp_qrom = 11  # the sample's QROM workspace (119 - 12 - 96)
    J = (vf.QUBIT_CAP - sel - temp_qrom) // b
    K = math.ceil(75 / J)
    angle_t = 2 * K * (rows - 1)
    T = angle_t + h["toffoli"]
    Q = h["persistent_qubits"] + J * b + max(h["temporary_qubits"], temp_qrom)
    ok = vf.passes_accuracy(m)
    score = float(m["lambda_eff"]) * T * Q if ok else None
    rec = {"brot": b, "J": J, "K": K, "angle_toffoli": angle_t, "heuristic": h, "T": T, "Q": Q,
           "metrics": {k: (float(v) if not isinstance(v, bool) else v) for k, v in m.items()},
           "passes": ok, "score_estimate": score, "seconds": round(time.time() - t, 1)}
    results.append(rec)
    print(json.dumps({k: rec[k] for k in ("brot", "J", "K", "T", "Q", "passes", "score_estimate")}),
          {k: rec["metrics"].get(k) for k in ("error_1", "error_2", "Lambda", "E_gap", "lambda_eff")}, flush=True)
json.dump({"rows": rows, "selection": sel, "R_B_C": [R, B, C], "results": results}, open(OUT / "scan.json", "w"), indent=1)
print("done", flush=True)
