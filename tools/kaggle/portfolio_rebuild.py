"""Involute portfolio rebuild 1 (written by Claude). Read only; nothing is submitted.

Rebuilds the three circuits of the public dataset "VQCC Own-Circuit
Portfolio" (version 17, Apache 2.0) from the generators it ships, with the
rebuild commands its README gives, and checks every output against the
dataset's own SHA256SUMS. Then it runs our gate (tools/kaggle/gate.py,
embedded below and checked by its SHA-256) on the rebuilt files: the
metric's file checks and the three official verifiers under two salts. The
gate writes /kaggle/working/submission.zip; whether to submit it is decided
afterwards, from gate_report.json.

Kaggle unpacks the archives inside a dataset, and two of the generators
expect theirs: the inverse square root's syed_source.zip and the decoder's
vendor/d70-source.zip. Where an archive is missing it is packed again from
the unpacked folder, and the archive digest the generator pins is replaced
by the new one (the decoder's pin is in its manifest, the inverse square
root's in build.py). The real checks stay: the decoder's generator checks
every member against its manifest, and every final output must equal the
published SHA-256. The chemistry generator needs no change.

The generators are not ours and are not copied into this repository. Their
LICENSE and NOTICE are copied next to the outputs in /kaggle/working/rebuild.
"""
import glob, hashlib, json, os, pathlib, re, shutil, subprocess, sys, time, zipfile

INPUT = os.environ.get("REBUILD_INPUT", "/kaggle/input")      # the variables are for the dry run only
OUT = pathlib.Path(os.environ.get("REBUILD_OUT", "/kaggle/working"))
WORK = pathlib.Path(os.environ.get("REBUILD_WORK", "/tmp/rebuild"))
KEEP = OUT / "rebuild"
CAND = OUT / "cand"   # the gate reads this folder (CANDIDATE below)
T0 = time.time()
LOG = {"started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "tasks": {}}
GATE_SRC = r'''@@SRC:tools/kaggle/gate.py@@'''
GATE_SHA = "@@SHA256:tools/kaggle/gate.py@@"
assert hashlib.sha256(GATE_SRC.encode()).hexdigest() == GATE_SHA, "embedded gate changed"
assert GATE_SRC.count("CANDIDATE = None") == 1, "the gate no longer sets its candidate in one place"


def say(*a):
    print(f"[{time.time() - T0:7.0f}s]", *a, flush=True)


def save():
    (KEEP / "rebuild.json").write_text(json.dumps(LOG, indent=1))


def sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def pack(folder, archive):
    """Pack an unpacked archive again: members relative to the folder, sorted, fixed dates."""
    names = sorted(p for p in folder.rglob("*") if p.is_file())
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for p in names:
            info = zipfile.ZipInfo(p.relative_to(folder).as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, p.read_bytes())
    return len(names), sha(archive)


def run(name, cmd, cwd, env, timeout):
    say(name, "start:", " ".join(map(str, cmd)))
    fp = KEEP / f"{name}.log"
    t = time.time()
    with open(fp, "w") as f:
        try:
            code = subprocess.run(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT, timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            code = "timeout"
    say(name, "exit", code, f"after {time.time() - t:.0f} s")
    return code, round(time.time() - t, 1), fp.read_text(errors="replace")[-3000:]


# The competition's files, the dataset, and an environment where kickmix imports.
found = glob.glob(f"{INPUT}/**/verify_submission_invsqrt.py", recursive=True)
COMP = pathlib.Path(found[0]).parents[2]
DS = next(pathlib.Path(p).parent for p in glob.glob(f"{INPUT}/**/SOURCES.sha256", recursive=True)
          if (pathlib.Path(p).parent / "SHA256SUMS").exists())
for d in (WORK, KEEP, CAND):
    d.mkdir(parents=True, exist_ok=True)
for name in ("LICENSE", "NOTICE", "README.md", "SHA256SUMS", "SOURCES.sha256"):
    shutil.copyfile(DS / name, KEEP / name)
PUBLISHED = {}
for line in (DS / "SHA256SUMS").read_text().split("\n"):
    if line.strip():
        digest, fname = line.split()
        PUBLISHED[fname.replace("__", "/")] = digest
LOG.update(competition=str(COMP), dataset=str(DS), python=sys.version, published=PUBLISHED)
ENV = {**os.environ, "PYTHONPATH": os.pathsep.join([str(COMP / "kickmix"), str(COMP / "verifiers")]),
       "VQCC_COMPETITION_DIR": str(COMP), "PYTHONDONTWRITEBYTECODE": "1"}
say("competition", COMP, "dataset", DS, "python", sys.version.split()[0])
save()


def generator(name):
    """The generator's folder (Kaggle nests an unpacked archive in a folder of its name), copied to WORK."""
    src = next(p for p in (DS / name / name, DS / name) if (p / "LICENSE").exists())
    dst = WORK / name
    shutil.copytree(src, dst, copy_function=shutil.copyfile)   # writable copies
    return dst


def check(task, rel_paths, made):
    rec = LOG["tasks"][task]
    rec["outputs"] = {}
    for rel, path in zip(rel_paths, made):
        got = sha(path) if path.exists() else None
        rec["outputs"][rel] = {"sha256": got, "published": PUBLISHED.get(rel), "identical": got == PUBLISHED.get(rel)}
    rec["identical"] = all(o["identical"] for o in rec["outputs"].values())
    say(task, "identical to the published files" if rec["identical"] else "DIFFERS", rec["outputs"])
    save()
    return rec["identical"]


# 1. The inverse square root: python -B build.py --out <empty directory>
def invsqrt():
    rec = LOG["tasks"].setdefault("invsqrt", {})
    g = generator("invsqrt_generator")
    archive = g / "syed_source.zip"
    if archive.exists():
        rec["archive"] = {"kept": True, "sha256": sha(archive)}
    else:
        count, digest = pack(g / "syed_source", archive)
        build = (g / "build.py").read_text()
        pin = re.search(r"digest\(HERE/'syed_source\.zip'\)=='([0-9a-f]{64})'", build)
        assert pin, "build.py no longer pins its archive as expected"
        (g / "build.py").write_text(build.replace(pin.group(1), digest, 1))
        rec["archive"] = {"kept": False, "members": count, "sha256": digest, "pin_replaced": pin.group(1)}
    out = WORK / "invsqrt_out"
    rec["code"], rec["seconds"], rec["tail"] = run("invsqrt_build", [sys.executable, "-B", "build.py", "--out", str(out)],
                                                   g, ENV, 3 * 3600)
    save()
    if check("invsqrt", ["invsqrt.kmb"], [out / "invsqrt.kmb"]):
        shutil.copyfile(out / "invsqrt.kmb", CAND / "invsqrt.kmb")
    for extra in ("build_receipt.json",):
        if (out / extra).exists():
            shutil.copyfile(out / extra, KEEP / f"invsqrt_{extra}")


# 2. The decoder: python build.py --profile stack100 --out <empty directory>
def dqi():
    rec = LOG["tasks"].setdefault("dqi", {})
    g = generator("dqi_generator")
    archive = g / "vendor" / "d70-source.zip"
    manifest = json.loads((g / "manifest.json").read_text())
    if archive.exists():
        rec["archive"] = {"kept": True, "sha256": sha(archive)}
    else:
        folder = g / "vendor" / "d70-source"
        have = {p.relative_to(folder).as_posix(): sha(p) for p in folder.rglob("*") if p.is_file()}
        rec["unpacked_matches_manifest"] = have == manifest["files"]
        count, digest = pack(folder, archive)
        rec["archive"] = {"kept": False, "members": count, "sha256": digest, "pin_replaced": manifest["archive_sha256"]}
        manifest["archive_sha256"] = digest
        (g / "manifest.json").write_text(json.dumps(manifest, indent=1))
    out = WORK / "dqi_out"
    rec["code"], rec["seconds"], rec["tail"] = run("dqi_build", [sys.executable, "build.py", "--profile", "stack100",
                                                                 "--out", str(out)], g, ENV, 4 * 3600)
    save()
    if check("dqi", ["dqi.kmb"], [out / "dqi.kmb"]):
        shutil.move(str(out / "dqi.kmb"), CAND / "dqi.kmb")
    if (out / "build.json").exists():
        shutil.copyfile(out / "build.json", KEEP / "dqi_build.json")


# 3. The chemistry loaders: python rebuild.py --submission submission.npz
def dfthcsos():
    rec = LOG["tasks"].setdefault("dfthcsos", {})
    g = generator("dfthcsos_generator")
    out, sources = WORK / "dfthcsos_out", WORK / "dfthcsos_sources"
    table = g / "submission.npz"
    rec["table"] = {"sha256": sha(table), "published": PUBLISHED.get("dfthcsos/submission.npz")}
    rec["code"], rec["seconds"], rec["tail"] = run(
        "dfthcsos_build", [sys.executable, "rebuild.py", "--submission", str(table), "--output", str(out),
                           "--source-output", str(sources)], g, ENV, 3600)
    save()
    names = [f"dfthcsos/angle_k_{k}.kmb" for k in range(15)]
    if check("dfthcsos", names + ["dfthcsos/submission.npz"],
             [out / f"angle_k_{k}.kmb" for k in range(15)] + [table]):
        (CAND / "dfthcsos").mkdir(exist_ok=True)
        for k in range(15):
            shutil.copyfile(out / f"angle_k_{k}.kmb", CAND / "dfthcsos" / f"angle_k_{k}.kmb")
        shutil.copyfile(table, CAND / "dfthcsos" / "submission.npz")


for task in (invsqrt, dfthcsos, dqi):
    try:
        task()
    except Exception as e:
        LOG["tasks"].setdefault(task.__name__, {})["error"] = f"{type(e).__name__}: {e}"
        say(task.__name__, "FAILED", type(e).__name__, e)
    save()
LOG["in_candidate"] = sorted(p.relative_to(CAND).as_posix() for p in CAND.rglob("*") if p.is_file())
LOG["rebuilt_seconds"] = round(time.time() - T0)
save()
shutil.rmtree(WORK, ignore_errors=True)
say("candidate:", LOG["in_candidate"])

# 4. The gate, on whatever was rebuilt identically (anything missing comes from the sample).
if os.environ.get("REBUILD_SKIP_GATE") != "1":
    exec(compile(GATE_SRC.replace("CANDIDATE = None", f"CANDIDATE = {str(CAND)!r}", 1), "gate.py", "exec"),
         {"__name__": "__main__"})
