"""Involute: the portfolio dqi decoder's converter routing, read as text (written by Claude).

Read only; nothing is run of the generator and nothing is submitted. Census
version 8 (docs/analysis/dqi-census.md, section 5) found 3,362 Toffolis a
shot that act on a qubit just before a swap which, on every one of 256
drawn shots, does not move that qubit's content: 1,712 in the converter's
forward and 1,650 in its undo, in the window products (emit_wth_70b6,
emit_wfr_70b6) and the routing (swap_low, rotate, route, and the Step
methods). Whether they can be saved depends on what those functions do with
the qubits after the swap. This run records the functions' source:

1. The generator's sources, extracted and checked as stage 4 does.
2. Text: every source file those calls are defined in, whole, with its
   SHA-256, and where each named function is defined.

Outputs stay with the run (/kaggle/working); the repository keeps only what
we conclude from them. The generator is not ours and is not copied into the
repository.
"""
import glob, hashlib, json, pathlib, re, shutil, sys, time, zipfile

OUT = pathlib.Path("/kaggle/working")
WORK = pathlib.Path("/tmp/converter")
LOG = {"started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "python": sys.version}
T0 = time.time()

# The files census 2's call record names for those calls (evidence/runs/census2-converter-calls.jsonl).
FILES = ["d70_laneB_upgrades.py", "transpose14_core.py", "transpose14_window.py",
         "design56_key_padding_window_upgrade.py", "design67_converter_phase63_unscaled_a2_upgrade.py"]
NAMES = ["make_wth_70b6", "emit_wth_70b6", "make_wfr_70b6", "emit_wfr_70b6", "swap_low", "rotate", "route",
         "undo_source", "header", "source", "local", "exchange", "frame_d56e", "frame_d67b",
         "make_d56ef_transpose14_core", "make_d67a_local", "local_d67a", "make_d67b_frame"]


def say(*a):
    print(f"[{time.time() - T0:7.1f}s]", *a, flush=True)


def save():
    (OUT / "converter_read.json").write_text(json.dumps(LOG, indent=1, default=str))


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


# 2. The converter's source files, whole, and where each name is defined.
dest = OUT / "converter_source"
dest.mkdir(parents=True, exist_ok=True)
found = {}
for name in FILES:
    hits = sorted(p for p in WORK.rglob(name) if p.is_file())
    found[name] = []
    for p in hits:
        rel = p.relative_to(WORK)
        text = p.read_text()
        out = dest / str(rel).replace("/", "__")
        out.write_text("# Public generator source (dataset \"VQCC Own-Circuit Portfolio\", Apache 2.0), "
                       f"read as text by Involute's converter_read.py: {rel}\n" + text)
        found[name].append({"path": str(rel), "sha256": sha(p), "lines": text.count("\n") + 1})
LOG["files"] = found
defs = {n: [] for n in NAMES}
pattern = re.compile(r"^\s*(?:async\s+)?def\s+(" + "|".join(map(re.escape, NAMES)) + r")\s*\(")
for p in sorted(WORK.rglob("*.py")):
    try:
        lines = p.read_text().split("\n")
    except UnicodeDecodeError:
        continue
    for i, line in enumerate(lines, 1):
        m = pattern.match(line)
        if m:
            defs[m.group(1)].append([str(p.relative_to(WORK)), i])
LOG["definitions"] = defs
LOG["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
save()
say("done:", sum(len(v) for v in found.values()), "files;", {n: len(v) for n, v in defs.items()})
