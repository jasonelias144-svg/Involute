"""Involute portfolio rebuild (written by Claude). Read only; nothing is submitted.

Rebuilds the three circuits of the public dataset "VQCC Own-Circuit
Portfolio" (version 17, Apache 2.0) from the generators it ships, with the
rebuild commands its README gives, and checks every output against the
dataset's own SHA256SUMS. Then it runs our gate (tools/kaggle/gate.py,
embedded below and checked by its SHA-256) on the rebuilt files: the
metric's file checks and the three official verifiers under two salts, or
eight with GATE_EXTRA_SALTS = 6 (the gate's check for a final submission).
The gate writes /kaggle/working/submission.zip; whether to submit it is
decided afterwards, from gate_report.json.

Kaggle unpacks the archives inside a dataset, and two of the generators
expect theirs: the inverse square root's source archive (named in its
build.py) and the decoder's vendor/d70-source.zip. Where an archive is
missing it is packed again from the unpacked folder, the unpacked folder is
removed (so the build reads only the archive), and the archive digest the
generator pins is replaced by the new one (the decoder's pin is in its
manifest, the inverse square root's in build.py). What is still checked:
the decoder's generator checks every member against its manifest; the
inverse square root's checks only its intermediate stages' hashes and its
final output, so for it the sources are checked by their results alone;
and every final output must equal the published SHA-256. The chemistry
generator needs no change; it takes the published table (submission.npz)
as input, and the code that fitted that table is not run here.

Kaggle also decompresses the .gz files inside a dataset (run 1's inverse
square root stopped at a stage that wanted one). Before packing, each .gz
file the source names literally is given back from its decompressed copy;
if a stage still reports a missing .gz, that one is given back and the
build starts again from the beginning, at most eight times in all.

The decoder is built with the profile that reproduces the published file
(stack100), not the generator's default, which its README scores 0.085%
better; that one can follow once this base is in.

A task counts only if every output it produces equals the published file;
the rest of the candidate then comes from the competition's sample, and
rebuild.json's "complete" says whether all three tasks rebuilt.

The generators are not ours and are not copied into this repository. Their
LICENSE and NOTICE are copied next to the outputs in /kaggle/working/rebuild.
"""
import glob, gzip, hashlib, json, os, pathlib, re, shutil, subprocess, sys, time, zipfile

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
assert GATE_SRC.count("EXTRA_SALTS = 0 ") == 1, "the gate no longer sets its extra salts in one place"
GATE_EXTRA_SALTS = 0   # 6 to run the gate under eight salts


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


def restore_gz(tree):
    """Kaggle decompresses the .gz files inside a dataset. Give back each X.gz the source names
    literally, where X is there and X.gz is not (deterministic gzip, mtime 0); readers get the same bytes."""
    named = set()
    for p in tree.rglob("*"):
        if p.is_file() and p.suffix in (".py", ".json", ".sh", ".txt", ".md") and p.stat().st_size < 20_000_000:
            named.update(re.findall(r"([\w-][\w.-]*\.gz)\b", p.read_text(errors="ignore")))
    made = []
    for p in sorted(tree.rglob("*")):
        gz = p.with_name(p.name + ".gz")
        if p.is_file() and gz.name in named and not gz.exists():
            gz.write_bytes(gzip.compress(p.read_bytes(), mtime=0))
            made.append(gz.relative_to(tree).as_posix())
    return made


def run(name, cmd, cwd, env, timeout):
    say(name, "start:", " ".join(map(str, cmd)))
    fp = KEEP / f"{name}.log"
    t = time.time()
    with open(fp, "w") as f:
        proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            code = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, 9)   # the generator's own subprocesses too
            proc.wait()
            code = "timeout"
    say(name, "exit", code, f"after {time.time() - t:.0f} s")
    return code, round(time.time() - t, 1), fp.read_text(errors="replace")[-3000:]


# The competition's files, the dataset, and an environment where kickmix imports.
# The competition's own folder: the one with kickmix and the sample (the dataset carries a copy of a verifier).
roots = {pathlib.Path(p).parents[2] for p in glob.glob(f"{INPUT}/**/verify_submission_invsqrt.py", recursive=True)}
roots = [r for r in roots if (r / "kickmix").is_dir() and (r / "sample_submission").is_dir()]
assert len(roots) == 1, f"expected one competition folder, found {roots}"
COMP = roots[0]
DS = next(pathlib.Path(p).parent for p in glob.glob(f"{INPUT}/**/SOURCES.sha256", recursive=True)
          if (pathlib.Path(p).parent / "SHA256SUMS").exists())
for d in (WORK, KEEP, CAND):
    d.mkdir(parents=True, exist_ok=True)
for name in ("LICENSE", "NOTICE", "README.md", "SHA256SUMS", "SOURCES.sha256"):
    if (DS / name).exists():
        shutil.copyfile(DS / name, KEEP / name)
    else:
        LOG.setdefault("missing_in_dataset", []).append(name)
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
        got, want = (sha(path) if path.exists() else None), PUBLISHED.get(rel)
        rec["outputs"][rel] = {"sha256": got, "published": want, "identical": got is not None and got == want}
    rec["identical"] = all(o["identical"] for o in rec["outputs"].values())
    say(task, "identical to the published files" if rec["identical"] else "DIFFERS", rec["outputs"])
    save()
    return rec["identical"]


# 1. The inverse square root: python -B build.py --out <empty directory>
def invsqrt():
    rec = LOG["tasks"].setdefault("invsqrt", {})
    g = generator("invsqrt_generator")
    build = (g / "build.py").read_text()
    pin = re.search(r"digest\(HERE/'([\w.-]+)\.zip'\)=='([0-9a-f]{64})'", build)   # the archive build.py pins
    assert pin, "build.py no longer pins its archive as expected"
    archive = g / f"{pin.group(1)}.zip"
    out = WORK / "invsqrt_out"
    cmd = [sys.executable, "-B", "build.py", "--out", str(out)]
    if archive.exists():
        rec["archive"] = {"kept": True, "sha256": sha(archive)}
        rec["code"], rec["seconds"], rec["tail"] = run("invsqrt_build", cmd, g, ENV, 3 * 3600)
        save()
    else:
        # The unpacked folder is moved out of the generator's sight, so the build reads only the archive.
        tree = WORK / "invsqrt_unpacked"
        shutil.move(str(g / pin.group(1)), tree)
        rec["gz_restored"] = restore_gz(tree)
        for attempt in range(1, 9):
            count, digest = pack(tree, archive)
            (g / "build.py").write_text(build.replace(pin.group(2), digest, 1))
            rec["archive"] = {"kept": False, "members": count, "sha256": digest, "pin_replaced": pin.group(2)}
            shutil.rmtree(out, ignore_errors=True)
            rec["code"], rec["seconds"], rec["tail"] = run(f"invsqrt_build_{attempt}", cmd, g, ENV, 3 * 3600)
            rec["attempts"] = attempt
            save()
            missing = re.search(r"No such file or directory: '([^']+\.gz)'", rec["tail"])
            if rec["code"] == 0 or not missing:
                break
            # A stage wants a .gz file that Kaggle decompressed: give it back, then build again from the start.
            try:
                rel = pathlib.Path(missing.group(1)).relative_to(out / "stages")
            except ValueError:
                break
            plain = tree / rel.parent / rel.stem
            if not plain.is_file() or (tree / rel).exists():
                break
            (tree / rel).write_bytes(gzip.compress(plain.read_bytes(), mtime=0))
            rec["gz_restored"].append(rel.as_posix())
            say("invsqrt: gave back", rel.as_posix(), "and builds again")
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
        shutil.rmtree(folder)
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
LOG["complete"] = all(LOG["tasks"].get(t, {}).get("identical") for t in ("invsqrt", "dqi", "dfthcsos"))
save()
shutil.rmtree(WORK, ignore_errors=True)
say("candidate:", LOG["in_candidate"])
say("REBUILD COMPLETE: all three tasks identical" if LOG["complete"] else "REBUILD PARTIAL: the gate fills the rest from the sample")

# 4. The gate, on whatever was rebuilt identically (anything missing comes from the sample).
if os.environ.get("REBUILD_SKIP_GATE") != "1":
    gate = GATE_SRC.replace("CANDIDATE = None", f"CANDIDATE = {str(CAND)!r}", 1)
    gate = gate.replace("EXTRA_SALTS = 0 ", f"EXTRA_SALTS = {int(GATE_EXTRA_SALTS)} ", 1)
    exec(compile(gate, "gate.py", "exec"), {"__name__": "__main__"})
