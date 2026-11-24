"""Involute dfthcsos fit 1c (written by Claude). Read only; nothing is submitted.

Fit 1b showed that more ranks help: (12, 127, 46) reached a two-body error
of 35.8 mHa before rounding, against 44.0 to 57.9 for (9, 127, 46) however
it was trained, and L-BFGS made no progress from any point. The limit is
20 mHa, and at 12 bits the hosts' encoder adds about 12 mHa in quadrature.
This run asks whether the two larger shapes that would still score above
the reference if they passed, (15, 127, 46) and (18, 127, 46), get under
it with a longer Adam schedule, on the two GPUs at once:

GPU 0: e. (15, 127, 46), seed 0, Adam 1e-3 decaying to 1e-5, 150 minutes;
GPU 1: f. (18, 127, 46), seed 0, the same.

The worker is fit 1b's (tools/kaggle/dfthcsos_fit1b_worker.py), unchanged,
embedded below and checked by its SHA-256; it judges each arm with the
competition's verifier at 12 bits and at 7, with the hosts' encoder. With a
single GPU the two workers run one after the other, their time boxes halved.

Results: /kaggle/working/fit1c.json, the workers' logs and JSON (named
fit1b_w0 and fit1b_w1, as in fit 1b), and one .npz per arm
(competition-derived; kept out of the repository).
"""
import hashlib, json, os, pathlib, subprocess, sys, time

OUT = pathlib.Path("/kaggle/working")
T0 = time.time()
WORKER_SRC = r'''@@SRC:tools/kaggle/dfthcsos_fit1b_worker.py@@'''
WORKER_SHA = "@@SHA256:tools/kaggle/dfthcsos_fit1b_worker.py@@"
assert hashlib.sha256(WORKER_SRC.encode()).hexdigest() == WORKER_SHA, "embedded worker changed"
WORKER = OUT / "fit1b_worker.py"
WORKER.write_text(WORKER_SRC)

ADAM = "adam"
ARMS = [
    [{"name": "e", "shape": [15, 127, 46], "start": {"seed": 0}, "phases": [[ADAM, 1e-3, 1e-5, 150]]}],
    [{"name": "f", "shape": [18, 127, 46], "start": {"seed": 0}, "phases": [[ADAM, 1e-3, 1e-5, 150]]}],
]
LOG = {"arms": ARMS, "worker_sha256": WORKER_SHA, "notes": []}


def say(*a):
    print(f"[{time.time() - T0:7.0f}s]", *a, flush=True)


def save():
    (OUT / "fit1c.json").write_text(json.dumps(LOG, indent=1))


try:
    import optax  # noqa: F401
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "optax"], check=True)
try:
    gpus = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout.strip().splitlines()
except OSError:  # no nvidia-smi: no GPU
    gpus = []
LOG["gpus"] = gpus
say("GPUs:", gpus)
if not gpus:
    LOG["notes"].append("no GPU: nothing run")
    save()
    raise SystemExit("no GPU")


def launch(i, device, scale):
    log = open(OUT / f"fit1b_w{i}.log", "w")
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": str(device)}
    return subprocess.Popen([sys.executable, str(WORKER), str(i), json.dumps(ARMS[i]), str(scale)],
                            env=env, stdout=log, stderr=subprocess.STDOUT)


def last_line(i):
    try:
        lines = (OUT / f"fit1b_w{i}.log").read_text(errors="replace").strip().splitlines()
        return lines[-1][:300] if lines else ""
    except OSError:
        return ""


def wait(procs):
    while any(p.poll() is None for _, p in procs):
        time.sleep(300)
        for i, p in procs:
            say(f"w{i}:", last_line(i))
    return {i: p.returncode for i, p in procs}


if len(gpus) >= 2:
    codes = wait([(0, launch(0, 0, 1.0)), (1, launch(1, 1, 1.0))])
else:
    LOG["notes"].append("one GPU: the workers ran one after the other, time boxes halved")
    codes = {**wait([(0, launch(0, 0, 0.5))]), **wait([(1, launch(1, 0, 0.5))])}
LOG["return_codes"] = codes
for i in range(len(ARMS)):
    try:
        LOG[f"w{i}"] = json.loads((OUT / f"fit1b_w{i}.json").read_text())
    except (OSError, ValueError) as e:
        LOG[f"w{i}"] = {"error": repr(e)}
    for line in (OUT / f"fit1b_w{i}.log").read_text(errors="replace").splitlines():
        if " b=" in line or "FAILED" in line or "after " in line:
            say(f"w{i}:", line[:400])
save()
say("done", codes)
