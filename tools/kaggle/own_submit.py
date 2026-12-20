"""Involute own-track submission (written by Claude). Runs as a Kaggle notebook
with the competition's data attached. Every circuit is built here, in the run,
by this repository's code (docs/RULES.md, "Two tracks", our own track). The one
input that is not ours is the chemistry table: the hosts' baseline
factorization, the competition sample's submission.npz, which is the
competition's own material. Then the gate (tools/kaggle/gate.py) runs on the
result, unchanged but for CANDIDATE, and the zip is submitted only if every
check passed.

Round 1 (2026-11-29, commit 6460a67), the founder: "a unique solution", all
three tasks ours: invsqrt v1.1, dqi A1.1 with Involute #87 and #88, and our
loaders on the sample's table at 12 bits.

Round 2 (commit 99f0cb8): invsqrt #94; dqi "tower3"; the gauged hosts' table.

Round 3 (commit 5f8b00f): invsqrt #95; dqi "tower15"; the gauged hosts' table.

Round 4 (commit fedf9ec): as round 3, with the dqi in "tower42": every
GF(2^12) product in 42 ANDs (gf_circuits.crt42_formula, our CRT over GF(4)),
797,646 Toffolis on 1,828 qubits.

Round 5 (commit e482dca): as round 4, with the dqi in "tower66": each tower
inverse of the key equation in 66 Toffolis instead of 78 (gf_tower.inverse66:
the fifteen-product K-products and the three-product GF(8) inverse inside it),
795,102 Toffolis on 1,828 qubits.

Round 6 (commit 793ed30): as round 5, with two changes to the decoder's
stages, 633,654 Toffolis on 1,828 qubits, its kmx SHA-256 checked:
- Codex's measurement cleanup of each reverse round's discrepancy
  (gf_circuits.unmul_sum, from their Block-Schur experiment of 2026-11-26):
  the 1,394 products that cleared it are gone, -58,548 Toffolis;
- omega written over only the 35 words the scan reads (dqi_a0.build):
  595 products each way instead of 1,820, -102,900 Toffolis.

Round 7 (commit 82aeb64): as round 6, with the decoder's peak lowered from
1,828 to 1,816 qubits (the scan's), 634,932 Toffolis, its kmx SHA-256
checked: in the forward rounds Delta is pushed and measured out before the
inverse opens; in the reverse rounds the tower inverse is lean (the middle
of its chain erased once N^-1 is made, remade on closing, 9 Toffolis) and
owns its output, allocated after that erasure and released before the
remaking; Delta is allocated after the first inverse opens. +1,278
Toffolis.

Round 8 (this version): as round 7, with the decoder built at early_degree=4
(Involute #97, Codex's opt-in guard: the first four locator rounds kept whole,
the discrepancy reading only the words the previous round wrote, and the zero
top product of the guarded rounds left out), 633,294 Toffolis on 1,816 qubits,
its kmx SHA-256 checked. It repairs the November relay word (first nonzero
syndrome at position 4); a guard of degree g covers such a delay only up to g
(Claude's review on #97). -1,638 Toffolis.

Round 3's parts, kept in round 4:
- invsqrt: #94 with the low square-root remainder lent to the divider
  (#95, vqcc/invsqrt_root_workspace.py, the arithmetic version at width 17):
  98 qubits, its SHA-256 checked against the one reviewed on #95.
- dqi: A1.1 with #87 and #88 (vqcc/dqi_a1.py), the scan's GF(8) inverse in
  three products and its K-products in fifteen (method "tower15"):
  816,654 Toffolis on 1,828 qubits, its kmx SHA-256 checked.
- dfthcsos: our loaders (vqcc/dfthcsos_v1.py, one lookup by unary iteration
  per batch) on the best usable table of our run "Involute dfthcsos round 2"
  (tools/kaggle/dfthcsos_round2.py), attached as input: its factorization
  and its words, at its own width. If the output of "Involute dfthcsos gauge"
  (tools/kaggle/dfthcsos_gauge_run.py) is attached, its chem_best.json is
  used instead. If neither is attached, the sample's table at 12 bits, as in
  round 1.

Fill the markers from the repository's root with tools/kaggle/embed.py,
giving it this file, then every module path that MODULES and GATE name.
"""
import glob, hashlib, json, pathlib, shutil, sys, time

OUT = pathlib.Path("/kaggle/working")
SRC = OUT / "src"
LOG = {"started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "modules": {}, "steps": []}


def log(step, **kw):
    kw["step"], kw["at"] = step, time.strftime("%H:%M:%S", time.gmtime())
    LOG["steps"].append(kw)
    print(json.dumps(kw)[:600], flush=True)
    json.dump(LOG, open(OUT / "build_log.json", "w"), indent=1)


MODULES = {
    "vqcc/__init__.py": (r'''@@SRC:vqcc/__init__.py@@''', "@@SHA256:vqcc/__init__.py@@"),
    "vqcc/build.py": (r'''@@SRC:vqcc/build.py@@''', "@@SHA256:vqcc/build.py@@"),
    "vqcc/invsqrt_v1.py": (r'''@@SRC:vqcc/invsqrt_v1.py@@''', "@@SHA256:vqcc/invsqrt_v1.py@@"),
    "vqcc/invsqrt_comparator.py": (r'''@@SRC:vqcc/invsqrt_comparator.py@@''', "@@SHA256:vqcc/invsqrt_comparator.py@@"),
    "vqcc/invsqrt_carry.py": (r'''@@SRC:vqcc/invsqrt_carry.py@@''', "@@SHA256:vqcc/invsqrt_carry.py@@"),
    "vqcc/invsqrt_fixed_controls.py": (r'''@@SRC:vqcc/invsqrt_fixed_controls.py@@''', "@@SHA256:vqcc/invsqrt_fixed_controls.py@@"),
    "vqcc/invsqrt_root_workspace.py": (r'''@@SRC:vqcc/invsqrt_root_workspace.py@@''', "@@SHA256:vqcc/invsqrt_root_workspace.py@@"),
    "vqcc/loader_anf.py": (r'''@@SRC:vqcc/loader_anf.py@@''', "@@SHA256:vqcc/loader_anf.py@@"),
    "vqcc/kmx.py": (r'''@@SRC:vqcc/kmx.py@@''', "@@SHA256:vqcc/kmx.py@@"),
    "vqcc/dfthcsos_v1.py": (r'''@@SRC:vqcc/dfthcsos_v1.py@@''', "@@SHA256:vqcc/dfthcsos_v1.py@@"),
    "vqcc/dqi_a0.py": (r'''@@SRC:vqcc/dqi_a0.py@@''', "@@SHA256:vqcc/dqi_a0.py@@"),
    "vqcc/dqi_a1.py": (r'''@@SRC:vqcc/dqi_a1.py@@''', "@@SHA256:vqcc/dqi_a1.py@@"),
    "vqcc/dqi_bm_circuit.py": (r'''@@SRC:vqcc/dqi_bm_circuit.py@@''', "@@SHA256:vqcc/dqi_bm_circuit.py@@"),
    "vqcc/dqi_model.py": (r'''@@SRC:vqcc/dqi_model.py@@''', "@@SHA256:vqcc/dqi_model.py@@"),
    "vqcc/dqi_scan.py": (r'''@@SRC:vqcc/dqi_scan.py@@''', "@@SHA256:vqcc/dqi_scan.py@@"),
    "vqcc/dqi_stages.py": (r'''@@SRC:vqcc/dqi_stages.py@@''', "@@SHA256:vqcc/dqi_stages.py@@"),
    "vqcc/gf_bilinear.py": (r'''@@SRC:vqcc/gf_bilinear.py@@''', "@@SHA256:vqcc/gf_bilinear.py@@"),
    "vqcc/gf_circuits.py": (r'''@@SRC:vqcc/gf_circuits.py@@''', "@@SHA256:vqcc/gf_circuits.py@@"),
    "vqcc/gf_tower.py": (r'''@@SRC:vqcc/gf_tower.py@@''', "@@SHA256:vqcc/gf_tower.py@@"),
}
GATE = (r'''@@SRC:tools/kaggle/gate.py@@''', "@@SHA256:tools/kaggle/gate.py@@")

for path, (text, sha) in list(MODULES.items()) + [("tools/kaggle/gate.py", GATE)]:
    got = hashlib.sha256(text.encode()).hexdigest()
    assert got == sha, f"{path}: embedded text {got} is not {sha}"
    LOG["modules"][path] = sha
    if path.startswith("vqcc/"):
        (SRC / path).parent.mkdir(parents=True, exist_ok=True)
        (SRC / path).write_text(text)
sys.path.insert(0, str(SRC))
log("modules", count=len(LOG["modules"]))

# The competition's folder, found as the gate finds it.
roots = {pathlib.Path(p).parents[2] for p in glob.glob("/kaggle/input/**/verify_submission_invsqrt.py", recursive=True)}
roots = [r for r in roots if (r / "kickmix").is_dir() and (r / "sample_submission").is_dir()]
assert len(roots) == 1, roots
ROOT = roots[0]
sys.path[:0] = [str(ROOT / "kickmix")]
import kickmix as km
import numpy as np

CAND = OUT / "own"
CAND.mkdir()


def toffolis(path):
    n = 0
    with open(path) as f:
        for line in f:
            if line.startswith(("CCX", "CCZ", "CSWAP")):
                n += 1
    return n


# 1. invsqrt: #95 (on #94, #93 and #90), checked against the SHA-256 reviewed on #95.
INVSQRT_SHA256 = "0070ead0e38498e0a139e5a7691e71b2be762211313388630c47456d85e63a0f"
from vqcc import invsqrt_root_workspace
t = time.time()
b = invsqrt_root_workspace.build(17, "square")
text = b.to_kmx()
digest = hashlib.sha256(text.encode("ascii")).hexdigest()
assert digest == INVSQRT_SHA256, f"invsqrt {digest} is not the reviewed {INVSQRT_SHA256}"
(CAND / "invsqrt.kmx").write_text(text)
log("invsqrt", design="14/34, borrows only, fixed controls folded, root remainder lent (#95)", qubits=b.num_qubits, instructions=len(b.lines),
    toffolis=toffolis(CAND / "invsqrt.kmx"), sha256=digest, seconds=round(time.time() - t, 1))
del b, text

# 2. dqi: A1.1 with #87 and #88; in the scan, the three-product GF(8) inverse and fifteen-product K-products.
DQI_METHOD, DQI_EARLY_DEGREE = "tower66", 4
DQI_KMX_SHA256 = "160c6a373e96bfc95cc239b8d73203d4473bf97243e2c0d2156ce1be4eee8641"
from vqcc import dqi_a1
t = time.time()
b = dqi_a1.build(method=DQI_METHOD, early_degree=DQI_EARLY_DEGREE)
kmx = OUT / "dqi.kmx"
b.write_kmx(str(kmx))
info = dict(qubits=b.num_qubits, bits=b.num_bits, instructions=len(b.lines))
del b
info["toffolis"] = toffolis(kmx)
info["kmx_sha256"] = hashlib.sha256(kmx.read_bytes()).hexdigest()
assert info["kmx_sha256"] == DQI_KMX_SHA256, f"dqi {info['kmx_sha256']} is not the tested {DQI_KMX_SHA256}"
info["method"] = DQI_METHOD
info["early_degree"] = DQI_EARLY_DEGREE
info["seconds"] = round(time.time() - t, 1)
log("dqi built", **info)

# kickmix reads both formats; the binary one is about a third the size. Try the
# writers kickmix may have, check the result by reading it back, else keep kmx.
c = km.Circuit.from_file(str(kmx), format="kmx")
stats = dict(c.operation_statistics())
writers = [n for n in dir(c) if any(w in n.lower() for w in ("write", "save", "to_file", "dump", "kmb"))]
log("kickmix writers", names=writers, num_qubits=c.num_qubits)
kmb, done = CAND / "dqi.kmb", None
for name in ("to_file", "write", "save", "write_file", "save_file", "dump"):
    f = getattr(c, name, None)
    if not callable(f):
        continue
    for args in ((str(kmb),), ):
        try:
            f(*args, format="kmb")
        except Exception as e:
            log("kmb try", name=name, error=repr(e)[:300])
            continue
        if kmb.exists():
            back = km.Circuit.from_file(str(kmb), format="kmb")
            if dict(back.operation_statistics()) == stats and back.num_qubits == c.num_qubits:
                done = name
                break
            kmb.unlink()
    if done:
        break
del c
if done:
    log("dqi kmb", writer=done, bytes=kmb.stat().st_size, sha256=hashlib.sha256(kmb.read_bytes()).hexdigest())
    kmx.unlink()
else:
    shutil.move(str(kmx), CAND / "dqi.kmx")
    log("dqi kmx kept", bytes=(CAND / "dqi.kmx").stat().st_size)

# 3. dfthcsos: our loaders, on round 2's best usable table if attached, else the sample's.
from vqcc import dfthcsos_v1
sample_npz = next(ROOT.glob("sample_submission/**/submission.npz"))
sample_dir = sample_npz.parent
fd = CAND / "dfthcsos"
fd.mkdir()
# the gauge run's choice (tools/kaggle/dfthcsos_gauge_run.py) first, else round 2's own
found = [pathlib.Path(p) for p in glob.glob("/kaggle/input/**/chem_best.json", recursive=True)]
found = found or [pathlib.Path(p) for p in glob.glob("/kaggle/input/**/round2.json", recursive=True)]
best = json.loads(found[0].read_text()).get("best_usable") if len(found) == 1 else None
if best:
    here = found[0].parent
    npz_file, words_file = (here / f for f in best["files"])
    table = np.load(words_file, allow_pickle=False)
    brot, J = int(best["brot"]), int(best["J"])
    with np.load(sample_npz, allow_pickle=False) as z, np.load(npz_file, allow_pickle=False) as f:
        arrays = {k: np.array(z[k]) for k in z.files}
        for k in ("U", "W", "H2_I", "H1_I", "Hsym_lower"):
            arrays[k] = np.asarray(f[k], dtype=z[k].dtype)  # the arm's factorization, in the sample's dtypes
    arrays["angle_words"] = table.astype(arrays["angle_words"].dtype)  # for the record; the verifier reads the loaders
    np.savez(fd / "submission.npz", **arrays)
    source = {"table": best["label"], "chem_json": str(found[0]), "brot": brot, "J": J,
              "words_sha256": hashlib.sha256(words_file.read_bytes()).hexdigest(),
              "factorization_sha256": hashlib.sha256(npz_file.read_bytes()).hexdigest(),
              "round2_metrics": best["metrics"], "round2_T": best["T"], "round2_Q": best["Q"]}
    words = table.tolist()
else:
    with np.load(sample_npz, allow_pickle=False) as z:
        words = z["angle_words"].tolist()
    brot, J = 12, 8
    shutil.copyfile(sample_npz, fd / "submission.npz")
    source = {"table": "the sample's, at 12 bits", "round2_json_found": len(found)}
fam = dfthcsos_v1.family(dfthcsos_v1.requantize(words, brot, brot), brot, J)
for k, b in enumerate(fam):
    (fd / f"angle_k_{k}.kmx").write_text(b.to_kmx())
ours = sum(toffolis(fd / f"angle_k_{k}.kmx") for k in range(len(fam)))
theirs = {}
for p in sorted(sample_dir.glob("angle_k_*.km[xb]")):
    s = dict(km.Circuit.from_file(str(p), format=p.suffix[1:]).operation_statistics())
    theirs[p.name] = sum(v for k, v in s.items() if k in ("CCX", "CCZ", "CSWAP"))
log("dfthcsos", **source, rows=len(words), loaders=len(fam), our_toffolis=ours, sample_loaders=len(theirs),
    sample_toffolis=sum(theirs.values()), npz_sha256=hashlib.sha256((fd / "submission.npz").read_bytes()).hexdigest())

# 4. The gate, unchanged but for CANDIDATE.
gate = GATE[0]
assert gate.count("CANDIDATE = None") == 1
gate = gate.replace("CANDIDATE = None", f"CANDIDATE = {str(CAND)!r}")
log("gate start")
try:
    exec(compile(gate, "gate.py", "exec"), {"__name__": "__main__", "__file__": "gate.py"})
finally:
    for d in ("candidate", "unpacked", "own", "src"):
        shutil.rmtree(OUT / d, ignore_errors=True)
    LOG["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    log("done")
