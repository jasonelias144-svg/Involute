"""Involute stage 3: the portfolio's dqi decoder traced by stage (written by Claude).

Read only; nothing is submitted. A measurement for the course's stage 3
(docs/course/stages/stage-03.md), whose predictions were committed first.

The portfolio's dqi generator (public dataset "VQCC Own-Circuit Portfolio",
Apache 2.0) logs a JSON line at each stage of the build, with the stage's
name and the number of live qubits. Its circuit carries no INFO_TAG, so the
file alone does not say where one stage ends. This run builds the decoder
again, as the generator's build.py does (the stack100 profile: emit.py
--variant v2), with one difference: emit.py runs under a small wrapper of
ours that watches the process's standard output. At each stage line the
wrapper finds the generator's kickmix CircuitBuilder on the call stack and
appends INFO_TAG "@stage:<name>" to it. An INFO_TAG has no effect on what
the circuit computes and costs nothing, so the tagged circuit is the
published one with markers added. That is checked below, not assumed: the
instruction count with the tags removed, plus the Fredkin lowering the
build applies afterwards, must equal the published file's count, and the
Toffoli-like count must equal the generator's own (359,597).

Then the tagged circuit is written as .kmx text and profiled with our own
counter (profile_kmx, embedded below): Toffoli-like gates (CCX, CCZ, CSWAP,
conditioned or not), the other kinds, and the qubits each touches, per
window and per stage. The published dqi.kmb itself is read for its
registers and statistics.

The generator is not ours and is not copied into the repository; it runs
here, on Kaggle, as the rules require.
"""
import glob, gzip, hashlib, json, os, pathlib, shutil, subprocess, sys, time, zipfile

OUT = pathlib.Path("/kaggle/working")
WORK = pathlib.Path("/tmp/stage3")
LOG = {"started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
T0 = time.time()


def say(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def save():
    (OUT / "stage3.json").write_text(json.dumps(LOG, indent=1))


def sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def pack(folder, archive):
    names = sorted(p for p in folder.rglob("*") if p.is_file())
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for p in names:
            info = zipfile.ZipInfo(p.relative_to(folder).as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, p.read_bytes())
    return len(names), sha(archive)


# 0. The competition's folder and the dataset.
roots = {pathlib.Path(p).parents[2] for p in glob.glob("/kaggle/input/**/verify_submission_invsqrt.py", recursive=True)}
roots = [r for r in roots if (r / "kickmix").is_dir() and (r / "sample_submission").is_dir()]
assert len(roots) == 1, roots
COMP = roots[0]
DS = next(pathlib.Path(p).parent for p in glob.glob("/kaggle/input/**/SOURCES.sha256", recursive=True)
          if (pathlib.Path(p).parent / "SHA256SUMS").exists())
sys.path[:0] = [str(COMP / "kickmix")]
import kickmix as km  # noqa: E402

PUBLISHED = {}
for line in (DS / "SHA256SUMS").read_text().split("\n"):
    if line.strip():
        digest, fname = line.split()
        PUBLISHED[fname.replace("__", "/")] = digest
WORK.mkdir(parents=True, exist_ok=True)

# 1. The published circuit: registers and statistics.
pub = DS / "dqi.kmb"
LOG["published"] = {"path_tail": pub.relative_to(DS).as_posix(), "sha256": sha(pub),
                    "sha256_listed": PUBLISHED.get("dqi.kmb")}
c = km.Circuit.from_file(str(pub))
st = c.operation_statistics()
LOG["published"].update(num_qubits=c.num_qubits, num_bits=c.num_bits, num_registers=c.num_registers,
                        num_instructions=st.num_instructions, num_toffoli_like=st.num_toffoli_like,
                        kinds={k: int(v) for k, v in st.items()},
                        registers={k: [int(str(q)[1:]) for q in v] for k, v in dict(c.register_data).items()})
del c
say("published:", {k: v for k, v in LOG["published"].items() if k not in ("registers", "kinds")})
save()

# 2. The generator's sources, extracted and checked as its build.py does.
src = next(p for p in (DS / "dqi_generator" / "dqi_generator", DS / "dqi_generator") if (p / "LICENSE").exists())
g = WORK / "dqi_generator"
shutil.copytree(src, g, copy_function=shutil.copyfile)
manifest = json.loads((g / "manifest.json").read_text())
archive = g / "vendor" / "d70-source.zip"
if not archive.exists():   # Kaggle unpacks archives inside a dataset; pack it again (members checked below)
    folder = g / "vendor" / "d70-source"
    count, digest = pack(folder, archive)
    LOG["archive"] = {"repacked": True, "members": count}
tree = WORK / "source"
with zipfile.ZipFile(archive) as data:
    assert set(data.namelist()) == set(manifest["files"]), "unexpected archive member list"
    for name in data.namelist():
        rel = pathlib.Path(name)
        assert not rel.is_absolute() and ".." not in rel.parts and rel.suffix.lower() not in {".kmb", ".kmx", ".so"}
        out = pathlib.Path(data.extract(name, tree))
        assert sha(out) == manifest["files"][name], f"source checksum mismatch: {name}"
for name, host in manifest["competition_files"].items():
    dest = tree / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(COMP / host, dest)
LOG["sources_checked"] = len(manifest["files"])
say("sources extracted and checked:", len(manifest["files"]))
save()

# 3. Our wrapper: watch standard output; tag the builder at each stage line.
WRAP = WORK / "stage_tags.py"
WRAP.write_text(r'''
import json, os, runpy, sys
emit = sys.argv[1]
sys.argv = [emit] + sys.argv[2:]
EVENTS = os.environ["STAGE_EVENTS"]

def find_builder(frame):
    frames = []
    while frame is not None and len(frames) < 80:
        frames.append(frame)
        frame = frame.f_back
    for f in frames:
        for name, v in list(f.f_locals.items()):
            if type(v).__name__ == "CircuitBuilder":
                return v, f"{f.f_code.co_name}:{name}"
    for f in frames:
        for name, v in list(f.f_locals.items()):
            d = getattr(v, "__dict__", None)
            if isinstance(d, dict):
                for a, w in list(d.items()):
                    if type(w).__name__ == "CircuitBuilder":
                        return w, f"{f.f_code.co_name}:{name}.{a}"
    for f in frames:
        for name, v in list(f.f_globals.items()):
            if type(v).__name__ == "CircuitBuilder":
                return v, f"globals:{name}"
    return None, None

class Tap:
    def __init__(self, raw):
        self.raw = raw
        self.n = 0
    def write(self, text):
        out = self.raw.write(text)
        if '"stage"' in text:
            for line in text.splitlines():
                line = line.strip()
                if not line.startswith("{") or '"stage"' not in line:
                    continue
                rec = {"line": line[:500], "k": self.n}
                try:
                    stage = json.loads(line).get("stage")
                    b, where = find_builder(sys._getframe(1))
                    rec["where"] = where
                    if b is not None and stage is not None:
                        n = b.num_allocated_qubits
                        rec["builder_live_Q"] = n() if callable(n) else n
                        b.info_tag("@stage:%d:%s" % (self.n, stage))
                        rec["tagged"] = True
                except Exception as e:
                    rec["error"] = "%s: %s" % (type(e).__name__, e)
                self.n += 1
                with open(EVENTS, "a") as f:
                    f.write(json.dumps(rec) + "\n")
        return out
    def flush(self):
        self.raw.flush()
    def __getattr__(self, k):
        return getattr(self.raw, k)

sys.stdout = Tap(sys.stdout)
runpy.run_path(emit, run_name="__main__")
''')

env = {**os.environ, "TMPDIR": str(WORK), "PYTHONDONTWRITEBYTECODE": "1",
       "PYTHONPATH": str(COMP / "kickmix"), "VQCC_COMPETITION_DIR": str(COMP),
       "STAGE_EVENTS": str(OUT / "stage_events.jsonl")}
env["DQI_HOST_PATHS"] = json.dumps([str(pathlib.Path(p).resolve()) for p in sys.path if p])
for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    env[key] = "1"
raw_gz, receipt = WORK / "raw.kmb.gz", WORK / "raw.json"
cmd = [sys.executable, "-SB", str(WRAP), str(g / "emit.py"), "--tree", str(tree), "--raw", str(raw_gz),
       "--receipt", str(receipt), "--variant", "v2"]
say("emit start")
t = time.time()
with open(OUT / "emit.log", "w") as f:
    code = subprocess.run(cmd, cwd=WORK, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=4 * 3600).returncode
LOG["emit"] = {"code": code, "seconds": round(time.time() - t, 1)}
say("emit exit", code)
events = [json.loads(x) for x in open(OUT / "stage_events.jsonl")] if (OUT / "stage_events.jsonl").exists() else []
LOG["events"] = {"count": len(events), "tagged": sum(1 for e in events if e.get("tagged")),
                 "live_Q_agree": sum(1 for e in events if e.get("tagged") and
                                     json.loads(e["line"]).get("live_Q") == e.get("builder_live_Q")),
                 "where": sorted({str(e.get("where")) for e in events}),
                 "errors": [e for e in events if "error" in e][:20]}
if receipt.exists():
    r = json.loads(receipt.read_text())
    LOG["receipt"] = {k: r.get(k) for k in ("status", "raw_static_T", "Q", "parts")}
save()
assert code == 0, "emit failed; see emit.log"

# 4. The tagged circuit as text, and the identity checks.
raw = WORK / "raw.kmb"
with gzip.open(raw_gz, "rb") as s, open(raw, "wb") as d:
    shutil.copyfileobj(s, d, 1 << 20)
raw_gz.unlink()
c = km.Circuit.from_file(str(raw))
st = c.operation_statistics()
kinds = {k: int(v) for k, v in st.items()}
LOG["tagged_raw"] = {"num_qubits": c.num_qubits, "num_instructions": st.num_instructions,
                     "num_toffoli_like": st.num_toffoli_like, "kinds": kinds,
                     "registers_equal_published": {k: [int(str(q)[1:]) for q in v] for k, v in
                                                   dict(c.register_data).items()} == LOG["published"]["registers"]}
kmx = WORK / "raw.kmx"
c.to_file(str(kmx), format="kmx")
del c
raw.unlink()
fred = kinds.get("CSWAP", 0)
tags = kinds.get("INFO_TAG", 0)
LOG["identity"] = {
    "tags": tags, "cswap_in_raw": fred,
    "instructions_without_tags_plus_lowering": st.num_instructions - tags + 2 * fred,
    "published_instructions": LOG["published"]["num_instructions"],
    "toffoli_like_raw": st.num_toffoli_like, "generator_raw_static_T": 359597,
    "published_toffoli_like": LOG["published"]["num_toffoli_like"]}
LOG["identity"]["holds"] = (LOG["identity"]["instructions_without_tags_plus_lowering"] ==
                            LOG["identity"]["published_instructions"])
say("identity:", LOG["identity"])
save()

# 5. Our profile of the text (profile_kmx, as in the repository's tools when added).
PROFILE = r'''
import json, sys
import numpy as np
W = 1000
TOFF = {"CCX", "CCZ", "CSWAP"}
src, out = sys.argv[1], sys.argv[2]
reg_q, reg_name, tags = {}, {}, []
COLS = ["toff", "toff_if", "cx", "cz", "swap", "hmr", "r", "x", "z", "neg", "push", "pop", "bit", "tag", "other"]
col = {k: i for i, k in enumerate(COLS)}
KMAP = {"CX": "cx", "CZ": "cz", "SWAP": "swap", "HMR": "hmr", "R": "r", "X": "x", "Z": "z", "NEG": "neg",
        "PUSH_CONDITION": "push", "POP_CONDITION": "pop", "INFO_TAG": "tag"}
rows, cur = [], [0] * len(COLS)
toff, meas = [], []
NQ, NS = 1024, 4096
by_stage = np.zeros((NS, len(COLS)), dtype=np.int64)
touch_stage = np.zeros((NS, NQ), dtype=np.int64)
ttouch_stage = np.zeros((NS, NQ), dtype=np.int64)
first = np.full(NQ, -1, dtype=np.int64); last = np.full(NQ, -1, dtype=np.int64)
stage = 0; idx = 0
with open(src) as f:
    for line in f:
        p = line.split()
        if not p:
            continue
        op = p[0]
        if op == "APPEND_TO_REGISTER":
            reg_q.setdefault(p[2], []).append(int(p[1][1:])); continue
        if op == "REGISTER":
            reg_name[p[1]] = line.split('"')[1]; continue
        cond = len(p) >= 3 and p[-2] == "if"
        if op in TOFF:
            k = "toff_if" if cond else "toff"
        elif op.startswith("BIT_"):
            k = "bit"
        else:
            k = KMAP.get(op, "other")
        cur[col[k]] += 1
        by_stage[stage, col[k]] += 1
        qs = [int(t[1:]) for t in p[1:] if t[0] == "q"]
        for q in qs:
            if first[q] < 0:
                first[q] = idx
            last[q] = idx
            touch_stage[stage, q] += 1
        if op in TOFF:
            toff.append((idx, qs[0], qs[1], qs[2], (2 if op == "CSWAP" else 0) + (1 if cond else 0)))
            for q in qs:
                ttouch_stage[stage, q] += 1
        elif op == "HMR":
            meas.append(idx)
        elif op == "INFO_TAG":
            tags.append((idx, line.split('"')[1] if '"' in line else line.strip()))
            stage += 1
        idx += 1
        if idx % W == 0:
            rows.append(cur); cur = [0] * len(COLS)
if any(cur):
    rows.append(cur)
S = stage + 1
np.savez_compressed(out + ".npz", windows=np.array(rows, dtype=np.int32),
                    toff=np.array(toff, dtype=np.int32).reshape(-1, 5), meas=np.array(meas, dtype=np.int64),
                    by_stage=by_stage[:S], touch_stage=touch_stage[:S], ttouch_stage=ttouch_stage[:S],
                    first=first, last=last)
json.dump({"W": W, "columns": COLS, "instructions": idx, "tags": tags, "segments": S,
           "registers": {reg_name.get(r, r): qs for r, qs in reg_q.items()}}, open(out + ".json", "w"))
print("instructions", idx, "toffoli-like", len(toff), "tags", len(tags), flush=True)
'''
(WORK / "profile_kmx.py").write_text(PROFILE)
say("profile start")
t = time.time()
r = subprocess.run([sys.executable, "-I", str(WORK / "profile_kmx.py"), str(kmx), str(OUT / "profile")],
                   capture_output=True, text=True, timeout=4 * 3600)
LOG["profile"] = {"code": r.returncode, "seconds": round(time.time() - t, 1),
                  "stdout": r.stdout[-2000:], "stderr": r.stderr[-3000:]}
say("profile exit", r.returncode, r.stdout[-300:], r.stderr[-500:])
save()
kmx.unlink()

# 6. The stage table: Toffoli-like gates between consecutive tags.
import numpy as np  # noqa: E402
P = np.load(OUT / "profile.npz")
J = json.load(open(OUT / "profile.json"))
names = ["(before the first stage line)"] + [t[1] for t in J["tags"]]
bs = P["by_stage"]
cols = J["columns"]
table = []
for i in range(bs.shape[0]):
    row = {"segment": i, "ends_at_tag": names[i + 1] if i + 1 < len(names) else "(after the last stage line)",
           "toffoli_like": int(bs[i, cols.index("toff")] + bs[i, cols.index("toff_if")]),
           "conditioned": int(bs[i, cols.index("toff_if")]),
           "instructions": int(bs[i].sum()), "hmr": int(bs[i, cols.index("hmr")])}
    table.append(row)
LOG["stages"] = table
LOG["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
save()
say("done; segments:", len(table), "toffoli total:", sum(r["toffoli_like"] for r in table))
