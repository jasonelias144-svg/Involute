"""Involute: the portfolio's dqi pair query, read and cut out (written by Claude).

Read only; nothing is submitted. The pair query is the key equation's most
repeated piece: 420 calls (210 forward, 210 undone), 173 Toffolis with a
zero constant h and 183 with a nonzero one, 74,760 in all, 20.8% of the
decoder (stage 4, tools/kaggle/stage4_trace.py). Stage 4 did not tag inside
it. Before anyone (we, a collaborator, or Qwen2.5-Coder in a verified loop)
tries to make it cheaper, this run records what it is:

1. The generator's sources, extracted and checked as stage 4 does.
2. The emit run again under a wrapper of ours that tags the kickmix builder
   (INFO_TAG) at the entry and exit of every pair_query call and of every
   generator call made inside one, at any depth. The wrapper also records
   each pair_query's argument names and types, its caller, and the small
   values among its arguments. As in stage 4, the tags must change nothing:
   the instruction count without them plus the Fredkin lowering must equal
   the published file's, and the Toffoli-like count must equal 359,597.
3. For every tagged call: Toffoli-like gates, instructions and kinds
   between its two tags, so the 173 and 183 are broken down by callee.
4. The instruction text of four pair queries, cut out of the tagged
   circuit: the first forward call with h = 0, the first forward call with
   h != 0, and the undoing of each (reverse = True, same source, target and
   h), with every touched qubit's role (control, target, swapped).
5. Text: the source of pair_query, of every generator function it calls,
   and of its callers, cut out of the source files by Python's ast, with
   each file's SHA-256 and line range.

Outputs stay with the run (/kaggle/working); the repository keeps only what
we conclude from them. The generator is not ours and is not copied into the
repository; it runs here, on Kaggle, as the rules require.
"""
import ast, glob, gzip, hashlib, json, os, pathlib, shutil, subprocess, sys, time, zipfile

OUT = pathlib.Path("/kaggle/working")
WORK = pathlib.Path("/tmp/pairq")
LOG = {"started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "python": sys.version}
T0 = time.time()
TARGET = ("pair_query", "reopen_partial_repeated_key.py")


def say(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def save():
    (OUT / "pairq_read.json").write_text(json.dumps(LOG, indent=1, default=str))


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


# 0. The competition's folder and the dataset (as in stage 4).
roots = {pathlib.Path(p).parents[2] for p in glob.glob("/kaggle/input/**/verify_submission_invsqrt.py", recursive=True)}
roots = [r for r in roots if (r / "kickmix").is_dir() and (r / "sample_submission").is_dir()]
assert len(roots) == 1, roots
COMP = roots[0]
DS = next(pathlib.Path(p).parent for p in glob.glob("/kaggle/input/**/SOURCES.sha256", recursive=True)
          if (pathlib.Path(p).parent / "SHA256SUMS").exists())
sys.path[:0] = [str(COMP / "kickmix")]
import kickmix as km  # noqa: E402

pub = DS / "dqi.kmb"
c = km.Circuit.from_file(str(pub))
st = c.operation_statistics()
LOG["published"] = {"sha256": sha(pub), "num_instructions": st.num_instructions,
                    "num_toffoli_like": st.num_toffoli_like}
del c
WORK.mkdir(parents=True, exist_ok=True)
save()

# 1. The generator's sources, extracted and checked as its build.py does (as in stage 4).
src = next(p for p in (DS / "dqi_generator" / "dqi_generator", DS / "dqi_generator") if (p / "LICENSE").exists())
g = WORK / "dqi_generator"
shutil.copytree(src, g, copy_function=shutil.copyfile)
manifest = json.loads((g / "manifest.json").read_text())
archive = g / "vendor" / "d70-source.zip"
if not archive.exists():   # Kaggle unpacks archives inside a dataset; pack it again (members checked below)
    count, _ = pack(g / "vendor" / "d70-source", archive)
    LOG["archive_repacked"] = count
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

# 2. Our wrapper: tag every pair_query call and every generator call inside one.
WRAP = WORK / "pairq_tags.py"
WRAP.write_text(r'''"""Run a generator script; tag its builder around pair_query and everything inside it (written by Claude).

Usage: python -SB pairq_tags.py <script> <script args...>
Environment: CALL_EVENTS (jsonl out), TRACE_ROOTS (JSON list of directory
prefixes whose code is the generator's), TARGET_NAME, TARGET_FILE.
An INFO_TAG changes nothing the circuit computes.
"""
import atexit, json, os, runpy, sys

script = sys.argv[1]
sys.argv = [script] + sys.argv[2:]
SELF = os.path.abspath(__file__)
CALL_EVENTS = os.environ["CALL_EVENTS"]
ROOTS = tuple(json.loads(os.environ["TRACE_ROOTS"]))
TNAME, TFILE = os.environ["TARGET_NAME"], os.environ["TARGET_FILE"]
FULL_ARGS = ("builder", "syndromes", "masks", "P", "Key", "stage")
NOT_PLAIN = 0x20 | 0x80 | 0x100 | 0x200        # generators and coroutines are not followed
S = dict(builder=None, base=None, seq=0, inside=0, errors=[], mismatch=0, unwinds=0, done=False, mode=None)
stack = []          # [code, seq, is_target]
calls = []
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
    if isinstance(v, (list, tuple)) and len(v) <= 64 and all(isinstance(w, int) and not isinstance(w, bool) for w in v):
        return True, list(v)
    return False, None


def describe(v):
    t = type(v).__name__
    try:
        n = len(v)
    except Exception:       # noqa: BLE001
        n = None
    return t if n is None else "%s[%d]" % (t, n)


def args_of(f, code, full):
    out, sig = {}, {}
    loc = f.f_locals
    for name in code.co_varnames[:code.co_argcount + code.co_kwonlyargcount]:
        v = loc.get(name)
        ok, w = small(v)
        if ok:
            out[name] = w
        if full:
            sig[name] = describe(v)
    return out, sig


def tag(text):
    try:
        S["builder"].info_tag(text)
        return True
    except Exception as e:      # noqa: BLE001
        if len(S["errors"]) < 20:
            S["errors"].append("%s: %s: %s" % (text, type(e).__name__, e))
        return False


def start(f, code):
    entry = [code, -1, False]
    if S["base"] is None:
        if not S["done"] and code.co_name == "emit" and code.co_varnames[:6] == FULL_ARGS:
            b = f.f_locals.get("builder")
            if type(b).__name__ == "CircuitBuilder":
                S["builder"], S["base"] = b, len(stack)
    else:
        target = code.co_name == TNAME and os.path.basename(code.co_filename) == TFILE
        if target or S["inside"] > 0:
            s = S["seq"]
            if tag("@e:%d" % s):
                S["seq"] += 1
                parent = next((e[1] for e in reversed(stack) if e[1] >= 0), -1)
                a, sig = args_of(f, code, target)
                rec = dict(s=s, n=getattr(code, "co_qualname", code.co_name), f=code.co_filename,
                           l=code.co_firstlineno, p=parent, a=a, t=target, k=S["inside"])
                if target:
                    cf = f.f_back
                    rec["sig"] = sig
                    if cf is not None:
                        cc = cf.f_code
                        rec["caller"] = [getattr(cc, "co_qualname", cc.co_name), cc.co_filename, cc.co_firstlineno]
                calls.append(rec)
                entry[1] = s
            if target:
                entry[2] = True
                S["inside"] += 1
    stack.append(entry)


def close(e):
    if e[1] >= 0:
        tag("@x:%d" % e[1])
    if e[2]:
        S["inside"] -= 1


def finish(code):
    if stack and stack[-1][0] is code:
        close(stack.pop())
    else:
        k = next((i for i in range(len(stack) - 1, -1, -1) if stack[i][0] is code), None)
        if k is None:
            S["mismatch"] += 1
            return
        S["mismatch"] += len(stack) - 1 - k
        for e in reversed(stack[k:]):
            close(e)
        del stack[k:]
    if S["base"] is not None and len(stack) <= S["base"]:
        S["base"], S["done"] = None, True
        write()


def write():
    with open(CALL_EVENTS, "w") as out:
        out.write(json.dumps(dict(meta=dict(mode=S["mode"], calls=len(calls), mismatch=S["mismatch"],
                                            unwinds=S["unwinds"], errors=S["errors"], done=S["done"]))) + "\n")
        for c in calls:
            out.write(json.dumps(c) + "\n")


atexit.register(write)

if hasattr(sys, "monitoring"):
    M = sys.monitoring
    TOOL = M.PROFILER_ID
    M.use_tool_id(TOOL, "involute-pairq")
    DISABLE = M.DISABLE
    S["mode"] = "sys.monitoring"

    def on_start(code, offset):
        if not is_tree(code):
            return DISABLE
        start(sys._getframe(1), code)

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
        code = frame.f_code
        if event == "call" and is_tree(code):
            start(frame, code)
        elif event == "return" and is_tree(code):
            finish(code)

    sys.setprofile(prof)

runpy.run_path(script, run_name="__main__")
''')

env = {**os.environ, "TMPDIR": str(WORK), "PYTHONDONTWRITEBYTECODE": "1",
       "PYTHONPATH": str(COMP / "kickmix"), "VQCC_COMPETITION_DIR": str(COMP),
       "CALL_EVENTS": str(OUT / "calls.jsonl"), "TRACE_ROOTS": json.dumps([str(g) + "/", str(tree) + "/"]),
       "TARGET_NAME": TARGET[0], "TARGET_FILE": TARGET[1]}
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
calls = []
with open(OUT / "calls.jsonl") as f:
    LOG["calls_meta"] = json.loads(f.readline())["meta"]
    for line in f:
        calls.append(json.loads(line))
save()
assert code == 0, "emit failed; see emit.log"

# 3. The tagged circuit as text; the identity checks.
raw = WORK / "raw.kmb"
with gzip.open(raw_gz, "rb") as s, open(raw, "wb") as d:
    shutil.copyfileobj(s, d, 1 << 20)
raw_gz.unlink()
c = km.Circuit.from_file(str(raw))
st = c.operation_statistics()
kinds = {k: int(v) for k, v in st.items()}
kmx = WORK / "raw.kmx"
c.to_file(str(kmx), format="kmx")
del c
raw.unlink()
fred, ntags = kinds.get("CSWAP", 0), kinds.get("INFO_TAG", 0)
LOG["identity"] = {"tags": ntags, "calls_tagged": len(calls),
                   "instructions_without_tags_plus_lowering": st.num_instructions - ntags + 2 * fred,
                   "published_instructions": LOG["published"]["num_instructions"],
                   "toffoli_like_raw": st.num_toffoli_like, "generator_raw_static_T": 359597}
LOG["identity"]["holds"] = (LOG["identity"]["instructions_without_tags_plus_lowering"] ==
                            LOG["identity"]["published_instructions"] and st.num_toffoli_like == 359597
                            and ntags == 2 * len(calls))
say("identity:", LOG["identity"])
save()

# 4. Choose the four calls to cut out.
pq = [x for x in calls if x["t"]]
LOG["pair_query_calls"] = len(pq)
first0 = next(x for x in pq if not x["a"].get("reverse") and x["a"].get("h") == 0)
firsth = next(x for x in pq if not x["a"].get("reverse") and x["a"].get("h"))


def undo_of(x):
    for keys in (("source", "target", "h"), ("source", "target")):
        key = {k: x["a"].get(k) for k in keys}
        y = next((y for y in pq if y["a"].get("reverse") and {k: y["a"].get(k) for k in keys} == key), None)
        if y is not None:
            return y
    raise AssertionError("no undoing found for %r" % x["a"])


CUT = {first0["s"]: "fwd_h0", firsth["s"]: "fwd_h", undo_of(first0)["s"]: "rev_h0", undo_of(firsth)["s"]: "rev_h"}
LOG["cut"] = {v: {"seq": k, "args": next(x for x in pq if x["s"] == k)["a"]} for k, v in CUT.items()}

# 5. One pass over the text: per-call counts, and the four cut-outs.
TOFF = {"CCX", "CCZ", "CSWAP"}
cum = {}            # kind -> running count
at_enter = {}
per_call = {}
open_cut = {}       # seq -> file handle
roles = {}          # label -> {qubit: {role: count}}
lines_n = 0
with open(kmx) as f:
    for line in f:
        p = line.split()
        if not p:
            continue
        op = p[0]
        if op == "INFO_TAG":
            text = line.split('"')[1] if '"' in line else p[-1]
            if text.startswith("@e:") or text.startswith("@x:"):
                s = int(text[3:])
                if text[1] == "e":
                    at_enter[s] = dict(cum)
                    if s in CUT:
                        open_cut[s] = open(OUT / f"cut_{CUT[s]}.kmx", "w")
                        roles[CUT[s]] = {}
                else:
                    e = at_enter.pop(s, None)
                    if e is not None:
                        per_call[s] = {k: v - e.get(k, 0) for k, v in cum.items() if v - e.get(k, 0)}
                    h = open_cut.pop(s, None)
                    if h is not None:
                        h.close()
            for h in open_cut.values():
                h.write(line)
            continue
        if op in ("APPEND_TO_REGISTER", "REGISTER"):
            continue
        lines_n += 1
        kind = op + ("_if" if len(p) >= 3 and p[-2] == "if" else "")
        cum[kind] = cum.get(kind, 0) + 1
        if op in TOFF:
            cum["toffoli_like"] = cum.get("toffoli_like", 0) + 1
        if open_cut:
            qs = [t for t in p[1:] if t[0] == "q"]
            if op in ("CCX", "CCZ"):
                rl = ["c", "c", "t" if op == "CCX" else "z"]
            elif op == "CSWAP":
                rl = ["c", "s", "s"]
            elif op in ("CX",):
                rl = ["c", "t"]
            elif op in ("SWAP",):
                rl = ["s", "s"]
            elif op in ("CZ",):
                rl = ["z", "z"]
            else:
                rl = [op] * len(qs)
            for s, h in open_cut.items():
                h.write(line)
                r = roles[CUT[s]]
                for q, role in zip(qs, rl):
                    d = r.setdefault(q, {})
                    d[role] = d.get(role, 0) + 1
kmx.unlink()
for c in calls:
    c["cost"] = per_call.get(c["s"])
LOG["cut_roles"] = roles
LOG["instructions_seen"] = lines_n


# 6. The cost of each callee inside a pair query, summed over the first two cut calls' trees.
def subtree(root):
    kids = {}
    for c in calls:
        kids.setdefault(c["p"], []).append(c)
    out, todo = [], [root]
    while todo:
        s = todo.pop()
        for c in kids.get(s, []):
            out.append(c)
            todo.append(c["s"])
    return out


breakdown = {}
for label in ("fwd_h0", "fwd_h"):
    seq = LOG["cut"][label]["seq"]
    root = next(c for c in calls if c["s"] == seq)
    rows = [{"n": c["n"], "f": os.path.basename(c["f"]), "l": c["l"], "p": c["p"], "a": c["a"],
             "cost": c["cost"]} for c in subtree(seq)]
    breakdown[label] = {"root": {"cost": root["cost"], "sig": root.get("sig"), "caller": root.get("caller"),
                                 "args": root["a"]}, "calls": rows}
LOG["breakdown"] = breakdown
with open(OUT / "calls_costed.jsonl", "w") as f:
    for c in calls:
        f.write(json.dumps(c) + "\n")
save()

# 7. Source text: pair_query, every function called inside it, its callers; cut out by the ast.
wanted = {}
for c in calls:
    wanted[(c["f"], c["l"])] = c["n"]
    if c.get("caller"):
        wanted[(c["caller"][1], c["caller"][2])] = c["caller"][0]
excerpts, misses = [], []
for (fn, line), name in sorted(wanted.items()):
    path = pathlib.Path(fn)
    if not path.is_absolute():
        path = WORK / fn
    if not path.exists():
        misses.append([fn, line, name, "no file"])
        continue
    text = path.read_text()
    node = None
    for n in ast.walk(ast.parse(text)):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            first = min([n.lineno] + [d.lineno for d in n.decorator_list])
            if first == line or n.lineno == line:
                node = n
                break
    if node is None:
        misses.append([fn, line, name, "no def"])
        continue
    lines = text.split("\n")
    start = min([node.lineno] + [d.lineno for d in node.decorator_list])
    body = "\n".join(lines[start - 1:node.end_lineno])
    rel = str(path.relative_to(WORK)) if str(path).startswith(str(WORK)) else str(path)
    excerpts.append((rel, start, node.end_lineno, name, sha(path), body))
# the imports and top-level names of each file excerpted
heads = {}
for rel, *_ in excerpts:
    path = WORK / rel if not rel.startswith("/") else pathlib.Path(rel)
    mod = ast.parse(path.read_text())
    lines = path.read_text().split("\n")
    keep = [n for n in mod.body if isinstance(n, (ast.Import, ast.ImportFrom, ast.Assign, ast.AnnAssign))]
    head = "\n".join("\n".join(lines[n.lineno - 1:n.end_lineno]) for n in keep).split("\n")
    heads[rel] = "\n".join(head[:200]) + ("\n# ... (%d more lines)" % (len(head) - 200) if len(head) > 200 else "")
with open(OUT / "pairq_source.txt", "w") as f:
    f.write("# Excerpts of the public generator's source (dataset \"VQCC Own-Circuit Portfolio\", Apache 2.0),\n"
            "# cut out by Involute's pairq_read.py: the functions a traced pair_query call runs, and its callers.\n\n")
    for rel in sorted(heads):
        f.write(f"#### {rel}: imports and top-level assignments\n{heads[rel]}\n\n")
    for rel, a, b, name, digest, body in excerpts:
        f.write(f"#### {rel}:{a}-{b}  {name}  (file sha256 {digest})\n{body}\n\n")
LOG["source"] = {"excerpts": [[r, a, b, n, d] for r, a, b, n, d, _ in excerpts], "misses": misses}
LOG["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
save()
say("done:", len(pq), "pair queries;", len(excerpts), "excerpts;", "identity", LOG["identity"]["holds"])
