"""Involute stage 4: the portfolio's dqi decoder traced at function entry and exit (written by Claude).

Read only; nothing is submitted. A measurement for the course's stage 4
(docs/course/stages/stage-04.md), whose predictions were committed first.

Stage 3 tagged the decoder at the generator's stage lines. This run builds
the decoder again in the same way (the generator's build.py, stack100
profile: emit.py --variant v2) under a wrapper of ours that also tags the
generator's kickmix CircuitBuilder when a generator function starts and
when it returns. Tags are added only inside the generator's full emit
(emit(builder, syndromes, masks, P, Key, stage)): every call of a generator
function at depth 4 or less below it, and calls of a few named functions
(the key equation's pieces) down to depth 8, at most 25,000 tagged calls
of any one function. Python's sys.monitoring is used where it exists, and
sys.setprofile otherwise. The stage lines are tagged as in stage 3, and the
segments between them are counted as in stage 3.

An INFO_TAG changes nothing the circuit computes. As in stage 3 that is
checked, not assumed: the instruction count with the tags removed, plus
the Fredkin lowering applied afterwards, must equal the published file's,
and the Toffoli-like count must equal the generator's own (359,597).

Each tagged call's cost is the count between its two tags: Toffoli-like
gates (CCX, CCZ, CSWAP), conditioned ones, measurements (HMR) and other
instructions. For each qubit from 840 up, the first and last instruction
that touch it are kept.

The generator is not ours and is not copied into the repository; it runs
here, on Kaggle, as the rules require.
"""
import glob, gzip, hashlib, json, os, pathlib, shutil, subprocess, sys, time, zipfile

OUT = pathlib.Path("/kaggle/working")
WORK = pathlib.Path("/tmp/stage4")
LOG = {"started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "python": sys.version}
T0 = time.time()


def say(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def save():
    (OUT / "stage4.json").write_text(json.dumps(LOG, indent=1))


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

# 3. Our wrapper: tag the builder at function entry and exit, and at each stage line.
WRAP = WORK / "call_tags.py"
WRAP.write_text(r'''"""Run a generator script and tag its kickmix builder at function entry and exit (written by Claude).

Usage: python -SB call_tags.py <script> <script args...>

Environment: STAGE_EVENTS (jsonl of stage lines), CALL_EVENTS (jsonl of
tagged calls), TRACE_ROOTS (JSON list of directory prefixes whose code is
the generator's), TRACE_DEPTH, TRACE_DEEP_NAMES, TRACE_DEEP_DEPTH, TRACE_CAP
(all tags), TRACE_PER_CODE (tagged calls of any one function).

Tags are added only while the generator's full emit runs (the function
emit(builder, syndromes, masks, P, Key, stage)), which is depth 0. Each call
of a generator function at depth <= TRACE_DEPTH, or named in
TRACE_DEEP_NAMES at depth <= TRACE_DEEP_DEPTH, gets INFO_TAG "@e:<n>" when
it starts and "@x:<n>" when it returns or unwinds. Stage lines printed by
the generator get "@stage:<k>:<name>", as in stage 3. An INFO_TAG changes
nothing the circuit computes.
"""
import atexit, json, os, runpy, sys

script = sys.argv[1]
sys.argv = [script] + sys.argv[2:]
SELF = os.path.abspath(__file__)
STAGE_EVENTS = os.environ["STAGE_EVENTS"]
CALL_EVENTS = os.environ["CALL_EVENTS"]
ROOTS = tuple(json.loads(os.environ["TRACE_ROOTS"]))
MAXD = int(os.environ.get("TRACE_DEPTH", "4"))
DEEP = frozenset(json.loads(os.environ.get("TRACE_DEEP_NAMES", "[]")))
DEEPD = int(os.environ.get("TRACE_DEEP_DEPTH", "8"))
CAP = int(os.environ.get("TRACE_CAP", "2000000"))
PER_CODE = int(os.environ.get("TRACE_PER_CODE", "25000"))
FULL_ARGS = ("builder", "syndromes", "masks", "P", "Key", "stage")
NOT_PLAIN = 0x20 | 0x80 | 0x100 | 0x200        # generators and coroutines are not followed
LOOP_NAMES = ("group", "slot", "node", "old", "index", "position", "pos", "i", "j", "k")

S = dict(builder=None, base=None, seq=0, tags=0, capped=0, full=None, mismatch=0, errors=[], mode=None,
         unwinds=0, done=False)
stack = []          # [code, seq]; seq -1 when the call is not tagged
calls, exits = [], {}
per_code, code_capped = {}, {}
_tree = {}


def is_tree(code):
    r = _tree.get(code)
    if r is None:
        fn = code.co_filename
        r = (fn != SELF and not fn.startswith("<frozen") and (fn.startswith(ROOTS) or not fn.startswith("/"))
             and not (code.co_flags & NOT_PLAIN))
        _tree[code] = r
    return r


def small(v):
    if isinstance(v, bool) or (isinstance(v, int) and -2**31 < v < 2**31):
        return True, v
    if isinstance(v, str) and len(v) <= 80:
        return True, v
    if isinstance(v, dict) and "stage" in v:
        return True, {str(k): w for k, w in v.items() if small(w)[0] and not isinstance(w, dict)}
    return False, None


def args_of(f, code):
    out = {}
    loc = f.f_locals
    for name in code.co_varnames[:code.co_argcount + code.co_kwonlyargcount]:
        ok, v = small(loc.get(name))
        if ok:
            out[name] = v
    return out


def loop_of(f):
    out = {}
    if f is None:
        return out
    loc = f.f_locals
    for name in LOOP_NAMES:
        if name in loc:
            ok, v = small(loc[name])
            if ok and not isinstance(v, (str, dict)):
                out[name] = v
    return out


def live():
    n = S["builder"].num_allocated_qubits
    return n() if callable(n) else n


def tag_enter(f, code, d):
    if S["tags"] >= CAP:
        S["capped"] += 1
        return -1
    k = per_code.get(code, 0)
    if k >= PER_CODE:
        key = "%s@%s:%d" % (getattr(code, "co_qualname", code.co_name), os.path.basename(code.co_filename),
                            code.co_firstlineno)
        code_capped[key] = code_capped.get(key, 0) + 1
        return -1
    per_code[code] = k + 1
    s = S["seq"]
    S["seq"] += 1
    try:
        q = live()
        S["builder"].info_tag("@e:%d" % s)
    except Exception as e:      # noqa: BLE001
        if len(S["errors"]) < 20:
            S["errors"].append("enter %s: %s: %s" % (code.co_name, type(e).__name__, e))
        return -1
    S["tags"] += 1
    parent = next((e[1] for e in reversed(stack) if e[1] >= 0), -1)
    calls.append(dict(s=s, d=d, n=getattr(code, "co_qualname", code.co_name), f=os.path.basename(code.co_filename),
                      l=code.co_firstlineno, p=parent, q=q, a=args_of(f, code), c=loop_of(f.f_back)))
    return s


def tag_exit(s):
    try:
        q = live()
        S["builder"].info_tag("@x:%d" % s)
        S["tags"] += 1
        exits[s] = q
    except Exception as e:      # noqa: BLE001
        if len(S["errors"]) < 20:
            S["errors"].append("exit %d: %s: %s" % (s, type(e).__name__, e))


def start(f, code):
    entry = [code, -1]
    if S["base"] is None:
        if not S["done"] and code.co_name == "emit" and code.co_varnames[:6] == FULL_ARGS:
            b = f.f_locals.get("builder")
            if type(b).__name__ == "CircuitBuilder":
                S["builder"], S["base"] = b, len(stack)
                entry[1] = S["full"] = tag_enter(f, code, 0)
    else:
        d = len(stack) - S["base"]
        if d <= MAXD or (d <= DEEPD and code.co_name in DEEP):
            entry[1] = tag_enter(f, code, d)
    stack.append(entry)


def finish(code):
    if stack and stack[-1][0] is code:
        e = stack.pop()
    else:
        k = next((i for i in range(len(stack) - 1, -1, -1) if stack[i][0] is code), None)
        if k is None:
            S["mismatch"] += 1
            return
        S["mismatch"] += len(stack) - 1 - k
        for e in stack[k + 1:]:
            if e[1] >= 0:
                tag_exit(e[1])
        e = stack[k]
        del stack[k:]
    if e[1] >= 0:
        tag_exit(e[1])
    if S["base"] is not None and len(stack) <= S["base"]:
        S["base"], S["done"] = None, True
        write()


def write():
    with open(CALL_EVENTS, "w") as out:
        out.write(json.dumps(dict(meta=dict(mode=S["mode"], tags=S["tags"], calls=len(calls), capped=S["capped"],
                                            mismatch=S["mismatch"], unwinds=S["unwinds"], errors=S["errors"],
                                            maxd=MAXD, deepd=DEEPD, deep=sorted(DEEP), done=S["done"],
                                            per_code=PER_CODE, code_capped=code_capped))) + "\n")
        for c in calls:
            c["qx"] = exits.get(c["s"])
            out.write(json.dumps(c) + "\n")


atexit.register(write)

if hasattr(sys, "monitoring"):
    M = sys.monitoring
    TOOL = M.PROFILER_ID
    M.use_tool_id(TOOL, "involute-calls")
    DISABLE = M.DISABLE
    S["mode"] = "sys.monitoring"

    def on_start(code, offset):
        if not is_tree(code):
            return DISABLE
        f = sys._getframe(1)
        if f.f_code is not code:
            S["mismatch"] += 1
        start(f, code)

    def on_return(code, offset, value):
        if not is_tree(code):
            return DISABLE
        finish(code)

    def on_unwind(code, offset, exc):
        if is_tree(code) and any(e[0] is code for e in stack):
            S["unwinds"] += 1
            finish(code)

    E = M.events
    M.register_callback(TOOL, E.PY_START, on_start)
    M.register_callback(TOOL, E.PY_RETURN, on_return)
    M.register_callback(TOOL, E.PY_UNWIND, on_unwind)
    M.set_events(TOOL, E.PY_START | E.PY_RETURN | E.PY_UNWIND)
else:
    S["mode"] = "setprofile"

    def prof(frame, event, arg):
        if event == "call":
            code = frame.f_code
            if is_tree(code):
                start(frame, code)
        elif event == "return":
            code = frame.f_code
            if is_tree(code):
                finish(code)

    sys.setprofile(prof)


def find_builder(frame):
    if S["builder"] is not None:
        return S["builder"], "full_emit:builder"
    frames = []
    while frame is not None and len(frames) < 80:
        frames.append(frame)
        frame = frame.f_back
    for f in frames:
        for name, v in list(f.f_locals.items()):
            if type(v).__name__ == "CircuitBuilder":
                return v, f"{f.f_code.co_name}:{name}"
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
                except Exception as e:      # noqa: BLE001
                    rec["error"] = "%s: %s" % (type(e).__name__, e)
                self.n += 1
                with open(STAGE_EVENTS, "a") as f:
                    f.write(json.dumps(rec) + "\n")
        return out

    def flush(self):
        self.raw.flush()

    def __getattr__(self, k):
        return getattr(self.raw, k)


sys.stdout = Tap(sys.stdout)
runpy.run_path(script, run_name="__main__")
''')

env = {**os.environ, "TMPDIR": str(WORK), "PYTHONDONTWRITEBYTECODE": "1",
       "PYTHONPATH": str(COMP / "kickmix"), "VQCC_COMPETITION_DIR": str(COMP),
       "STAGE_EVENTS": str(OUT / "stage_events.jsonl"), "CALL_EVENTS": str(OUT / "calls.jsonl"),
       "TRACE_ROOTS": json.dumps([str(g) + "/", str(tree) + "/"]), "TRACE_DEPTH": "4", "TRACE_DEEP_DEPTH": "8",
       "TRACE_PER_CODE": "25000", "TRACE_CAP": "2000000",
       "TRACE_DEEP_NAMES": json.dumps(["stage", "pair_query", "connect_pair", "node_view", "input_prefix",
                                       "divide_pair_prefix", "inverse_deferred", "inverse_closed",
                                       "repay_source_masks", "first3_prefix", "first3_closing", "extraction_prefix",
                                       "extraction_closing", "synthesis_prefix", "synthesis_closing", "prefix",
                                       "closing", "emit_prefix", "emit_closing", "emit_scan", "open_gauge",
                                       "close_gauge", "axis_prefix", "local_prefix", "axis_closing",
                                       "local_closing"])}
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
if (OUT / "calls.jsonl").exists():
    with open(OUT / "calls.jsonl") as f:
        LOG["calls_meta"] = json.loads(f.readline())["meta"]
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
NQ, NS, LOW = 1024, 4096, 840
by_stage = np.zeros((NS, len(COLS)), dtype=np.int64)
touch_stage = np.zeros((NS, NQ), dtype=np.int64)
ttouch_stage = np.zeros((NS, NQ), dtype=np.int64)
first = np.full(NQ, -1, dtype=np.int64); last = np.full(NQ, -1, dtype=np.int64)
first_line, last_line = {}, {}
stage = 0; idx = 0; nif = 0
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
                if q >= LOW:
                    first_line[q] = line.strip()[:120]
            last[q] = idx
            if q >= LOW:
                last_line[q] = line
            touch_stage[stage, q] += 1
        if op in TOFF:
            toff.append((idx, qs[0], qs[1], qs[2], (2 if op == "CSWAP" else 0) + (1 if cond else 0)))
            nif += cond
            for q in qs:
                ttouch_stage[stage, q] += 1
        elif op == "HMR":
            meas.append(idx)
        elif op == "INFO_TAG":
            text = line.split('"')[1] if '"' in line else line.strip()
            tags.append((idx, text, len(toff), nif, len(meas)))
            if text.startswith("@stage:"):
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
json.dump({"W": W, "columns": COLS, "instructions": idx, "segments": S,
           "registers": {reg_name.get(r, r): qs for r, qs in reg_q.items()},
           "first_line": {str(q): v for q, v in sorted(first_line.items())},
           "last_line": {str(q): v.strip()[:120] for q, v in sorted(last_line.items())},
           "tags": tags}, open(out + ".json", "w"))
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

# 6. The stage table (segments between stage lines, as in stage 3) and the call table.
import numpy as np  # noqa: E402
P = np.load(OUT / "profile.npz")
J = json.load(open(OUT / "profile.json"))
names = ["(before the first stage line)"] + [t[1] for t in J["tags"] if t[1].startswith("@stage:")]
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
enter, leave, dup = {}, {}, 0
for pos, (idx, text, nt, ni, nh) in enumerate(J["tags"]):
    if text.startswith("@e:") or text.startswith("@x:"):
        side = enter if text[1] == "e" else leave
        s = int(text[3:])
        if s in side:
            dup += 1
        else:
            side[s] = (pos, idx, nt, ni, nh)
measured, missing, meta = 0, 0, None
with open(OUT / "calls.jsonl") as f, open(OUT / "calls_measured.jsonl", "w") as out:
    for line in f:
        c = json.loads(line)
        if "meta" in c:
            meta = c["meta"]
            continue
        e, x = enter.get(c["s"]), leave.get(c["s"])
        if e is None or x is None or x[0] < e[0]:
            missing += 1
        else:
            c.update(at=e[1], toff=x[2] - e[2], toff_if=x[3] - e[3], hmr=x[4] - e[4],
                     instr=(x[1] - e[1]) - (x[0] - e[0]))
            measured += 1
        out.write(json.dumps(c) + "\n")
total_toff = int(P["toff"].shape[0])
LOG["calls"] = {"measured": measured, "missing_tags": missing, "duplicate_tags": dup, "meta": meta,
                "toffoli_like_total": total_toff}
top = [json.loads(x) for x in open(OUT / "calls_measured.jsonl")]
full = [c for c in top if c["d"] == 0]
kids = [c for c in top if c["d"] == 1]
LOG["full_emit"] = [{k: c.get(k) for k in ("s", "n", "f", "toff", "toff_if", "hmr", "instr", "q", "qx")} for c in full]
LOG["full_emit_children"] = [{k: c.get(k) for k in ("s", "n", "f", "l", "a", "toff", "toff_if", "hmr", "instr", "q", "qx")}
                             for c in kids]
LOG["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
save()
say("done; segments:", len(table), "toffoli total:", sum(r["toffoli_like"] for r in table),
    "calls measured:", measured, "missing:", missing, "duplicates:", dup)
