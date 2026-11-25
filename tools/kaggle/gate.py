"""Involute submission gate (written by Claude). Runs as a Kaggle notebook
with the competition's data attached (docs/RULES.md, "Our submissions").

Packs a candidate into submission.zip in the competition's layout, re-reads
the zip with the same file checks the published Kaggle metric makes, and
runs the three official verifiers on it under two salts, or eight for a
final submission (EXTRA_SALTS below; the private board reruns every verifier
with a salt nobody knows, and one failed task scores the whole submission
zero). It writes gate_report.json; the zip is submitted only if every check
passed.

CANDIDATE is a folder in the competition's layout. Files it lacks are taken
from the competition's own sample submission, so a candidate may replace
one task only. None means the sample itself (the first run, 2026-11-23,
the pipeline's test)."""
import glob, hashlib, json, math, os, pathlib, shutil, stat, sys, time, traceback, zipfile
import numpy as np

OUT = pathlib.Path("/kaggle/working")
# The competition's own folder: the one with kickmix and the sample (an attached dataset may carry a copy of a verifier).
roots = {pathlib.Path(p).parents[2] for p in glob.glob("/kaggle/input/**/verify_submission_invsqrt.py", recursive=True)}
roots = [r for r in roots if (r / "kickmix").is_dir() and (r / "sample_submission").is_dir()]
assert len(roots) == 1, f"expected one competition folder, found {roots}"
ROOT = roots[0]
sys.path[:0] = [str(ROOT / "kickmix"), str(ROOT / "verifiers")]
import kickmix as km
from invsqrt import verify_submission_invsqrt as vi
from dqi import verify_submission_dqi as vd
from dfthcsos import verify as vf
from dfthcsos.scoreinfra.reference import FACTORIZATION_KEYS, ORBITALS

report = {"started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "checks": [], "verifications": []}
def note(kind, name, ok, detail=""):
    report[kind].append({"name": name, "ok": bool(ok), "detail": str(detail)[:4000]})
    print(("PASS " if ok else "FAIL ") + name, str(detail)[:300], flush=True)
    json.dump(report, open(OUT / "gate_report.json", "w"), indent=1)

CANDIDATE = None
SALTS = ["", "involute-gate-2026-11-23-second-salt"]
EXTRA_SALTS = 0   # 6 for a final submission's gate: eight salts in all
SALTS += [f"involute-gate-extra-{i}" for i in range(1, EXTRA_SALTS + 1)]
report["salts"] = SALTS

# 1. The candidate, in the competition's layout, over the sample.
SRC = ROOT / "sample_submission"
CAND = OUT / "candidate"
shutil.copytree(SRC, CAND)
if CANDIDATE is not None:
    for p in sorted(pathlib.Path(CANDIDATE).rglob("*")):
        rel = p.relative_to(CANDIDATE)
        if p.is_file():
            if rel.parts[0] == "dfthcsos" and (CAND / "dfthcsos").exists() and not report.get("replaced_dfthcsos"):
                shutil.rmtree(CAND / "dfthcsos")  # the loaders come as a whole
                report["replaced_dfthcsos"] = True
            for old in CAND.glob(rel.with_suffix(".km*").as_posix()) if rel.suffix in (".kmx", ".kmb") else []:
                old.unlink()  # one invsqrt or dqi file, in either format
            (CAND / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, CAND / rel)
            report.setdefault("replaced", []).append(rel.as_posix())
zpath = OUT / "submission.zip"
with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(CAND.rglob("*")):
        if p.is_file():
            z.write(p, p.relative_to(CAND).as_posix())
report["zip_sha256"] = hashlib.sha256(zpath.read_bytes()).hexdigest()
report["zip_members"] = zipfile.ZipFile(zpath).namelist()
print("zip", report["zip_sha256"], report["zip_members"], flush=True)

# 2. The metric's file checks, on a fresh unpacking of the zip (our own code).
U = OUT / "unpacked"
zipfile.ZipFile(zpath).extractall(U)
ALLOWED = {'X', 'CX', 'CCX', 'Z', 'CZ', 'CCZ', 'Z_POW', 'NEG', 'SWAP', 'CSWAP', 'R', 'HMR', 'BIT_INVERT',
           'BIT_STORE0', 'BIT_STORE1', 'PUSH_CONDITION', 'POP_CONDITION', 'INFO_TAG', 'DEBUG_PRINT'}
MAX_ID = 2**30 // 1536
def one(name, is_dir=False):
    hits = [p for p in U.rglob(name) if p.is_dir() == is_dir and "__MACOSX" not in p.relative_to(U).parts]
    note("checks", f"exactly one {name}", len(hits) == 1, [str(h.relative_to(U)) for h in hits])
    return hits[0]
def regular(path):
    st = path.lstat()
    ok = stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and path.resolve().is_relative_to(U.resolve())
    note("checks", f"{path.name} is a regular file", ok)
def circuit(path, max_regs):
    regular(path)
    c = km.Circuit.from_file(str(path), format=path.suffix[1:])
    bad = set(c.operation_statistics()) - ALLOWED
    note("checks", f"{path.name}: only allowed instructions", not bad, sorted(bad))
    largest = max(c.num_qubits, c.num_bits) - 1
    note("checks", f"{path.name}: largest id {largest} < {MAX_ID}", largest < MAX_ID)
    note("checks", f"{path.name}: {c.num_registers} registers <= {max_regs}", c.num_registers <= max_regs)
    note("checks", f"{path.name}: every register named", all(isinstance(n, str) for n in c.register_data))
    return c
batches = max(1, vd.DEFAULT_NUM_SHOTS // vd.DEFAULT_BATCH_SIZE)
dqi_spec = vd.ProblemSpecDQI.benchmark_instance(num_shots=batches * vd.DEFAULT_BATCH_SIZE)
inv = circuit(one("invsqrt.km[xb]"), 1)
dqi = circuit(one("dqi.km[xb]"), dqi_spec.n + dqi_spec.m)
fd = one("dfthcsos", is_dir=True)
angle_files = list(fd.glob("angle_k_*.km[xb]"))
stems = [f"angle_k_{k}" for k in range(len(angle_files))]
note("checks", "angle_k_0 .. angle_k_<n-1>, each once", stems and sorted(p.stem for p in angle_files) == sorted(stems), len(angle_files))
paths = {p.stem: p for p in angle_files}
angles = [circuit(paths[s], vf.QUBIT_CAP) for s in stems]
npz_path = one("submission.npz")
regular(npz_path)
# The metric's npz_spec: kinds and shapes, the named sizes agreeing across arrays.
N = ORBITALS
spec = {'U': ('f', ('R', 'B', N)), 'W': ('f', ('R', 'B', 'C')), 'H2_I': ('f', ('R', 'C')), 'H1_I': ('f', ()),
        'Hsym_lower': ('f', (N * (N + 1) // 2,)), 'tree_edges': ('iu', (N - 1, 2))}
note("checks", "npz keys are the verifier's", set(spec) == {*FACTORIZATION_KEYS, 'tree_edges'})
total, dims = 0, {}
with zipfile.ZipFile(npz_path) as a:
    members = {name.removesuffix(".npy"): name for name in a.namelist()}
    note("checks", "npz holds every array", all(k in members for k in spec), sorted(members))
    for key, (kinds, want) in spec.items():
        if key not in members:
            continue
        with a.open(members[key]) as m:
            ver = np.lib.format.read_magic(m)
            shape, _, dt = np.lib.format.read_array_header_1_0(m)
        ok = ver == (1, 0) and dt.kind in kinds and dt.names is None and dt.subdtype is None and dt.byteorder != '>'
        ok_shape = len(shape) == len(want) and all(
            size > 0 and size == (dims.setdefault(e, size) if isinstance(e, str) else e) for size, e in zip(shape, want))
        note("checks", f"npz {key}: format 1.0, kind {dt.kind}, little-endian, shape {shape} as {want}", ok and ok_shape)
        total += math.prod(shape) * dt.itemsize
note("checks", f"npz arrays total {total} bytes <= {2**26}", total <= 2**26)
with np.load(npz_path, allow_pickle=False) as z:
    npz = {k: np.array(z[k]) for k in spec}
tree = npz.pop("tree_edges")

# 3. The official verifiers, the metric's own calls, under every salt in SALTS.
runs = {
    "invsqrt": lambda s: vi.verify(inv, vi.ProblemSpecInvSqrt.for_n_p(10), salt=s),
    "dfthcsos": lambda s: vf.verify(angles, npz, tree, salt=s, shots_per_address=vf.SHOTS_PER_ADDRESS),
    "dqi": lambda s: vd.verify(dqi, dqi_spec, salt=s),
}
for bench, f in runs.items():
    for s in SALTS:
        t = time.time()
        try:
            r = f(s)
            keep = {k: r.get(k) for k in ("status", "score", "num_qubits", "toffoli_count", "t_count", "rotation_count",
                                         "lambda_eff", "repetition_factor", "value_errors", "phase_errors", "verified_shots")}
            ok = r.get("status") == "PASS" and float(r["score"]) > 0
            note("verifications", f"{bench} salt={s!r}", ok, json.dumps(keep) + f" ({time.time() - t:.0f} s)")
        except Exception as e:
            note("verifications", f"{bench} salt={s!r}", False, f"{type(e).__name__}: {e} ({time.time() - t:.0f} s)\n" + traceback.format_exc()[-1500:])
report["all_passed"] = all(x["ok"] for x in report["checks"] + report["verifications"])
report["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
json.dump(report, open(OUT / "gate_report.json", "w"), indent=1)
shutil.rmtree(U); shutil.rmtree(CAND)
print("ALL PASSED" if report["all_passed"] else "GATE FAILED", flush=True)
