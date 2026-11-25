"""Involute dqi compare (written by Claude). Read only; nothing is submitted.

Engineering item 2 of docs/analysis/engineering-1-public-best.md: where does
the public 900-qubit decoder save its ~41,000 Toffolis against the
portfolio's 890-qubit one? This run reads three decoders as data:
- "portfolio": our rebuild of the public portfolio's decoder (v17, Apache
  2.0), from the output of our run "Involute portfolio rebuild 2";
- "public_4b57": the public 900-qubit decoder 4b572141, from the output of
  the public notebook "Quantum AI 32.85306 Ready";
- "public_6f78": the same decoder with ten gate rewrites (6f78ecdd...),
  from the output of "QCC | V17 Loaders and Our Refit | LB 33.21180".
Each is found by its SHA-256 among the attached outputs (inside zips too,
read into memory, never extracted by its own names), loaded with the
competition's kickmix, written out as kmx text and profiled with our
tools/dqi_profile.py (embedded below and checked by its SHA-256); then the
official verifier runs on it at the default salt. The public files are
read here as data only: nothing of them is copied into a submission or
into our repository.

Settings for a rerun (one place each, so a launch can change them):
VERIFY (False skips the verifier), HEAT_BINS (200 adds Toffoli-like gates and
measurements per register group, bin by bin: dqi_profile.heat) and LABELS
(the decoders to read).

Output: /kaggle/working/compare.json.
"""
import glob, hashlib, io, json, os, pathlib, sys, time, zipfile

OUT = pathlib.Path("/kaggle/working")
WORK = pathlib.Path("/tmp/dqi_compare")
WORK.mkdir(parents=True, exist_ok=True)
T0 = time.time()
REPORT = {"started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "python": sys.version, "decoders": {}}

PROFILE_SRC = r'''@@SRC:tools/dqi_profile.py@@'''
PROFILE_SHA = "@@SHA256:tools/dqi_profile.py@@"
assert hashlib.sha256(PROFILE_SRC.encode()).hexdigest() == PROFILE_SHA, "embedded profile changed"
prof = {"__name__": "dqi_profile"}
exec(compile(PROFILE_SRC, "dqi_profile.py", "exec"), prof)

VERIFY = True
HEAT_BINS = 0
LABELS = None   # None: all of WANT
WANT = {  # label: SHA-256 (a prefix where only that is published)
    "portfolio": "a31716fa3d8966fa3f44a852cabd7b4cc112cd7991ed5b6c4e9ff1df8b5f9fe2",
    "public_4b57": "4b5721411adc239f61fc11c773a2358b75dfe7cb15586efae4f0459c77d77e52",
    "public_6f78": "6f78ecdd",
}


def say(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def save():
    json.dump(REPORT, open(OUT / "compare.json", "w"))


roots = {pathlib.Path(p).parents[2] for p in glob.glob("/kaggle/input/**/verify_submission_invsqrt.py", recursive=True)}
roots = [r for r in roots if (r / "kickmix").is_dir() and (r / "sample_submission").is_dir()]
assert len(roots) == 1, f"expected one competition folder, found {roots}"
ROOT = roots[0]
sys.path[:0] = [str(ROOT / "kickmix"), str(ROOT / "verifiers")]
import kickmix as km                                   # noqa: E402
from dqi import verify_submission_dqi as vd            # noqa: E402


def short(path):
    """The last two parts of a path: no account names in the report."""
    return "/".join(pathlib.Path(path).parts[-2:])


# 1. Find the decoders by hash.
found = {}
for p in glob.glob("/kaggle/input/**/*", recursive=True):
    path = pathlib.Path(p)
    if not path.is_file() or path.is_symlink() or str(ROOT) in p:
        continue
    blobs = []
    if path.suffix in (".kmb", ".kmx") and "dqi" in path.name:
        blobs.append((short(p), path.suffix[1:], path.read_bytes()))
    elif path.suffix == ".zip" and path.stat().st_size < 2_000_000_000:
        try:
            with zipfile.ZipFile(path) as z:
                for m in z.infolist():
                    name = m.filename.rsplit("/", 1)[-1]
                    if name.startswith("dqi.") and name.endswith((".kmb", ".kmx")) and m.file_size < 1_000_000_000:
                        blobs.append((short(p) + "!" + m.filename, name.rsplit(".", 1)[1], z.read(m)))
        except zipfile.BadZipFile:
            pass
    for where, fmt, data in blobs:
        sha = hashlib.sha256(data).hexdigest()
        for label, want in WANT.items():
            if sha.startswith(want) and label not in found:
                found[label] = (where, fmt, data, sha)
REPORT["found"] = {k: {"where": v[0], "format": v[1], "sha256": v[3], "bytes": len(v[2])} for k, v in found.items()}
REPORT["missing"] = sorted(set(WANT) - set(found))
save()
say("found:", {k: v[0] for k, v in found.items()}, "missing:", REPORT["missing"])

# 2. Profile each, then the official verifier at the default salt.
batches = max(1, vd.DEFAULT_NUM_SHOTS // vd.DEFAULT_BATCH_SIZE)
spec = vd.ProblemSpecDQI.benchmark_instance(num_shots=batches * vd.DEFAULT_BATCH_SIZE)
for label in (LABELS or list(WANT)):
    if label not in found:
        continue
    where, fmt, data, sha = found[label]
    src = WORK / f"{label}.{fmt}"
    src.write_bytes(data)
    c = km.Circuit.from_file(str(src), format=fmt)
    kmx = WORK / f"{label}.kmx"
    c.to_file(str(kmx), format="kmx")
    with open(kmx) as f:
        p = prof["profile"](f, 1000)
    heat = None
    if HEAT_BINS:
        with open(kmx) as f:
            heat = prof["heat"](f, p["instructions"], HEAT_BINS)
    entry = {"heat": heat, "num_qubits": c.num_qubits, "operation_statistics": {str(k): int(v) for k, v in c.operation_statistics().items()},
             "profile": p}
    REPORT["decoders"][label] = entry
    save()
    say(label, "profiled:", p["instructions"], "instructions,", p["toffoli_static"], "+", p["toffoli_conditioned_static"],
        "conditioned Toffoli-like; peak live", p["peak_live"])
    t = time.time()
    try:
        if not VERIFY:
            raise RuntimeError("verifier skipped (VERIFY = False)")
        r = vd.verify(c, spec, salt="")
        entry["verifier"] = {k: r.get(k) for k in ("status", "score", "num_qubits", "toffoli_count", "repetition_factor",
                                                 "value_errors", "phase_errors", "verified_shots")}
    except Exception as e:  # recorded, not hidden
        entry["verifier"] = {"error": f"{type(e).__name__}: {e}"}
    entry["verifier_seconds"] = round(time.time() - t)
    save()
    say(label, "verifier:", entry["verifier"])
    kmx.unlink()
    src.unlink()

REPORT["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
save()
say("done")
