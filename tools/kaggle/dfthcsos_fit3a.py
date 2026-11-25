"""Involute dfthcsos fit 3a (written by Claude). Read only; nothing is submitted.

Our own track's `dfthcsos` at the public chain's shape, (8, 143, 44), from
the competition's data only: the hosts' trainer (starter kit, Part 1) from
random starts, the symmetry shift frozen, with the time our earlier fits
lacked. Fit 1 had 45 minutes a shape; this run has about five hours on each
GPU. One random start on each:

GPU 0: seed 0, Adam with rate 1e-3 decaying to 1e-5 (240 minutes), then
       L-BFGS (60 minutes);
GPU 1: seed 1, Adam with rate 3e-3 decaying to 1e-5 (240 minutes), then
       L-BFGS (60 minutes).

Each arm is judged by the competition's verifier at 12, 8 and 7 bits with
the hosts' encoder. Fit 3b (planned) adds penalties on the slack the
lambda_eff floor names (positive eigenvalues of h1', sign mixing); this run
measures what the plain trainer reaches at that shape first. The worker
(tools/kaggle/dfthcsos_fit3a_worker.py, fit 1b's with its outputs renamed and
8 bits added) is embedded below and checked by its SHA-256.

Results: /kaggle/working/fit3a.json, the workers' logs and JSON, and one .npz
per arm (competition-derived; kept out of the repository).
"""
import hashlib, json, os, pathlib, subprocess, sys, time

OUT = pathlib.Path("/kaggle/working")
T0 = time.time()
WORKER_SRC = r'''@@SRC:tools/kaggle/dfthcsos_fit3a_worker.py@@'''
WORKER_SHA = "@@SHA256:tools/kaggle/dfthcsos_fit3a_worker.py@@"
assert hashlib.sha256(WORKER_SRC.encode()).hexdigest() == WORKER_SHA, "embedded worker changed"
WORKER = OUT / "fit3a_worker.py"
WORKER.write_text(WORKER_SRC)

ADAM, LBFGS = "adam", "lbfgs"
ARMS = [
    [{"name": "s0", "shape": [8, 143, 44], "start": {"seed": 0},
      "phases": [[ADAM, 1e-3, 1e-5, 240], [LBFGS, None, None, 60]]}],
    [{"name": "s1", "shape": [8, 143, 44], "start": {"seed": 1},
      "phases": [[ADAM, 3e-3, 1e-5, 240], [LBFGS, None, None, 60]]}],
]
LOG = {"arms": ARMS, "worker_sha256": WORKER_SHA, "notes": []}


def say(*a):
    print(f"[{time.time() - T0:7.0f}s]", *a, flush=True)


def save():
    (OUT / "fit3a.json").write_text(json.dumps(LOG, indent=1))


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
    log = open(OUT / f"fit3a_w{i}.log", "w")
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": str(device)}
    return subprocess.Popen([sys.executable, str(WORKER), str(i), json.dumps(ARMS[i]), str(scale)],
                            env=env, stdout=log, stderr=subprocess.STDOUT)


def last_line(i):
    try:
        lines = (OUT / f"fit3a_w{i}.log").read_text(errors="replace").strip().splitlines()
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
        LOG[f"w{i}"] = json.loads((OUT / f"fit3a_w{i}.json").read_text())
    except (OSError, ValueError) as e:
        LOG[f"w{i}"] = {"error": repr(e)}
    for line in (OUT / f"fit3a_w{i}.log").read_text(errors="replace").splitlines():
        if " b=" in line or "FAILED" in line or "after " in line:
            say(f"w{i}:", line[:400])
save()
say("done", codes)
