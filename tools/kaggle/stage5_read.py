"""Involute stage 5 read: where the dfthcsos λ_eff floor comes from (written by Claude).

Read only; nothing is submitted. Outputs stay with the run; no competition
code or data goes into our repository, only what we conclude from them.

1. Excerpts of the official dfthcsos verifier's source around λ_eff, Λ and
   E_gap (text only).
2. The passages of the public dataset "VQCC Own-Circuit Portfolio" that
   give 46.786 (text only).
3. The verifier's loaded inputs for the reference factorization (the sample
   submission): attribute names, shapes and scalar values; and its
   metrics at 12 bits with the starter kit's encoder.
"""
import glob, inspect, json, pathlib, re, sys, time

import numpy as np

OUT = pathlib.Path("/kaggle/working")
LOG = {"started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
KEYS_RE = re.compile(r"lambda_eff|Lambda|E_gap|E_SOS|E_upper|49\.0|3\.9148|schatten|nuclear|1-norm|one_norm", re.I)


def save():
    (OUT / "stage5_read.json").write_text(json.dumps(LOG, indent=1, default=str))


comp = glob.glob("/kaggle/input/**/verify_submission_invsqrt.py", recursive=True)
ROOT = pathlib.Path(comp[0]).parents[2]
kits = glob.glob("/kaggle/input/**/starter_kit/pyproject.toml", recursive=True)
KIT = pathlib.Path(kits[0]).parent if kits else None
LOG["starter_kit_found"] = KIT is not None
cands = sorted(set(glob.glob("/kaggle/input/**/*dfthcsos*", recursive=True)))
LOG["dfthcsos_paths"] = cands[:80]
VER = sorted(set(p for c in cands for p in ([c] if c.endswith(".py") else glob.glob(c + "/**/*.py", recursive=True))))
LOG["verifier_py_files"] = VER[:80]
vf = None
for d in sorted({str(pathlib.Path(p).parent.parent) for p in VER if pathlib.Path(p).name == "verify.py"}):
    sys.path[:0] = [d] + ([str(KIT)] if KIT else []) + [str(ROOT / "kickmix")]
    try:
        from dfthcsos import verify as vf  # noqa: E402
        LOG["verifier_import_root"] = d
        break
    except Exception as e:  # noqa: BLE001
        LOG.setdefault("import_errors", []).append("%s: %s" % (type(e).__name__, e))
save()

# 1. The verifier's source, excerpted around the keywords.
with open(OUT / "verifier_excerpt.txt", "w") as out:
    for p in VER:
        lines = open(p, errors="replace").read().split("\n")
        keep = set()
        for i, ln in enumerate(lines):
            if KEYS_RE.search(ln):
                keep.update(range(max(0, i - 6), min(len(lines), i + 7)))
        if keep:
            out.write("=== %s\n" % p)
            last = -2
            for i in sorted(keep):
                if i != last + 1:
                    out.write("  ...\n")
                out.write("%5d  %s\n" % (i + 1, lines[i]))
                last = i
save()

# 2. The public notes that give 46.786.
DS = next(pathlib.Path(p).parent for p in glob.glob("/kaggle/input/**/SOURCES.sha256", recursive=True)
          if (pathlib.Path(p).parent / "SHA256SUMS").exists())
hits = []
with open(OUT / "notes_excerpt.txt", "w") as out:
    for p in sorted(DS.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in {".md", ".txt", ".json", ".py", ".rst", ".csv"} or p.stat().st_size > 5_000_000:
            continue
        try:
            text = p.read_text(errors="replace")
        except Exception:
            continue
        if "46.78" not in text:
            continue
        lines = text.split("\n")
        idx = [i for i, ln in enumerate(lines) if "46.78" in ln]
        hits.append({"file": str(p.relative_to(DS)), "lines": [i + 1 for i in idx][:50]})
        out.write("=== %s\n" % p.relative_to(DS))
        keep = set()
        for i in idx[:12]:
            keep.update(range(max(0, i - 25), min(len(lines), i + 26)))
        last = -2
        for i in sorted(keep):
            if i != last + 1:
                out.write("  ...\n")
            out.write("%5d  %s\n" % (i + 1, lines[i][:400]))
            last = i
LOG["notes_hits"] = hits
save()

# 3. The verifier's inputs and metrics (only if it imported).
if vf is not None:
    sample = next(ROOT.glob("sample_submission/**/submission.npz"))
    with np.load(sample, allow_pickle=False) as z:
        ref = {k: np.array(z[k]) for k in z.files}
    LOG["sample_keys"] = {k: list(v.shape) for k, v in ref.items()}
    fact = {k: np.asarray(ref[k], dtype=np.float64) for k in ("U", "W", "H2_I", "H1_I", "Hsym_lower")}
    vin = vf.load_inputs(fact)
    attrs = {}
    for name in dir(vin):
        if name.startswith("__"):
            continue
        v = getattr(vin, name)
        if callable(v):
            continue
        if isinstance(v, np.ndarray):
            attrs[name] = {"shape": list(v.shape), "dtype": str(v.dtype)} | ({"value": v.item()} if v.size == 1 else {})
        elif isinstance(v, (int, float, str, bool)):
            attrs[name] = v
        elif isinstance(v, dict):
            attrs[name] = {k: (w if isinstance(w, (int, float, str, bool)) else type(w).__name__) for k, w in v.items()}
        else:
            attrs[name] = type(v).__name__
    LOG["verifier_inputs_reference"] = attrs
    LOG["verifier_functions"] = sorted(n for n, f in inspect.getmembers(vf, inspect.isfunction))
    if KIT is not None:
        from verifier.score import load_inputs as kit_load_inputs  # noqa: E402
        from starter.task2_angles.encode import encode_inputs  # noqa: E402
        TREE = np.asarray(ref["tree_edges"], dtype=np.int64)
        kin = kit_load_inputs("FeMoCo76o113e", fact)
        words = np.asarray(encode_inputs(kin, TREE, 12), dtype=np.int64)
        m = vf.evaluate_words(vin, words, TREE, 12)
        LOG["reference_metrics_b12"] = {k: (v if isinstance(v, (int, float, str, bool)) else str(v)) for k, v in m.items()}

LOG["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
save()
print("done", json.dumps(LOG.get("reference_metrics_b12"))[:600], flush=True)
