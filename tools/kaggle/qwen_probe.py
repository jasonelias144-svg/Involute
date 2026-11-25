"""Qwen2.5-Coder probe on Kaggle's GPUs (written by Claude).

Before Qwen2.5-Coder drives a search on our circuits, measure on Kaggle's two
T4s, for each size we might use:
- speed: tokens a second, sampling many candidates at once with vLLM
  (float16, both GPUs; T4s have no bfloat16);
- skill, on a task with a known answer: improve a bilinear algorithm for
  multiplication in GF(8) and GF(16), starting from schoolbook (9 and 16
  products). The fewest possible are 6 and 9 (mu_2(3) = 6, mu_2(4) = 9). Every
  candidate is checked exhaustively on all pairs; the count is its number of
  terms (ANDs). Two rounds: the best verified answer of round 1 seeds round 2,
  as in an evolutionary search, so the probe also shows whether feedback helps.

Each model runs in its own process group, killed whole when it is done, so its
GPU memory is freed before the next. (Run 1 measured the 7B: its process hung at
exit for 33 minutes and kept the GPUs, so the 14B and 32B failed to start. Run 2
measures those two, PROBE_SIZES selecting them.) Results go to /kaggle/working/probe.json; nothing here touches the
competition's data.
"""
import json
import os
import subprocess
import sys
import textwrap
import time

OUT = "/kaggle/working/probe.json"
START = time.time()
R = {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "models": {}}


def save():
    with open(OUT, "w") as f:
        json.dump(R, f, indent=1)


def sh(cmd, timeout=1800):
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout + p.stderr)[-2000:]


R["gpus"] = sh("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader")[1]
t = time.time()
rc, tail = sh("pip install -q vllm 2>&1 | tail -3", 1800)
R["vllm_install"] = {"rc": rc, "seconds": round(time.time() - t), "tail": tail}
rc, ver = sh("python -c 'import vllm, torch; print(vllm.__version__, torch.__version__)'")
R["versions"] = ver.strip()
save()

CHILD = textwrap.dedent(r'''
import json, os, re, sys, time, subprocess
repo, label = sys.argv[1], sys.argv[2]
from huggingface_hub import snapshot_download
t0 = time.time()
path = snapshot_download(repo, cache_dir="/tmp/hf", allow_patterns=["*.json", "*.safetensors", "*.txt", "*.model", "*.py", "merges.txt", "vocab.json"])
dl = time.time() - t0
from vllm import LLM, SamplingParams
t0 = time.time()
llm = LLM(model=path, dtype="half", tensor_parallel_size=2, enforce_eager=True,
          disable_custom_all_reduce=True, gpu_memory_utilization=0.90, max_model_len=4096)
load = time.time() - t0
tok = llm.get_tokenizer()

MODS = {3: 0b1011, 4: 0b10011}

def fmul(x, y, n):
    r = 0
    for i in range(n):
        if y >> i & 1:
            r ^= x << i
    for i in range(2 * n - 2, n - 1, -1):
        if r >> i & 1:
            r ^= MODS[n] << (i - n)
    return r

def schoolbook(n):
    return [(1 << i, 1 << j, fmul(1 << i, 1 << j, n)) for i in range(n) for j in range(n)]

CHECK = r"""
import json, sys
n = int(sys.argv[1]); MOD = {3: 0b1011, 4: 0b10011}[n]
def fmul(x, y):
    r = 0
    for i in range(n):
        if y >> i & 1: r ^= x << i
    for i in range(2 * n - 2, n - 1, -1):
        if r >> i & 1: r ^= MOD << (i - n)
    return r
ns = {}
exec(open(sys.argv[2]).read(), ns)
terms = ns["terms"]()
par = lambda v: bin(v).count("1") & 1
ok = all(isinstance(t, (tuple, list)) and len(t) == 3 for t in terms) and all(
    fmul(a, b) == __import__("functools").reduce(lambda u, t: u ^ (t[2] if par(a & t[0]) and par(b & t[1]) else 0), terms, 0)
    for a in range(1 << n) for b in range(1 << n))
print(json.dumps({"ok": bool(ok), "terms": len(terms)}))
"""
open("/tmp/check.py", "w").write(CHECK)

def verify(code, n):
    open("/tmp/cand.py", "w").write(code)
    try:
        p = subprocess.run([sys.executable, "/tmp/check.py", str(n), "/tmp/cand.py"], capture_output=True, text=True, timeout=20)
        return json.loads(p.stdout.strip().splitlines()[-1])
    except Exception as e:
        return {"ok": False, "terms": None, "error": type(e).__name__}

def prompt(n, terms):
    field = {3: "GF(8) = GF(2)[x]/(x^3 + x + 1)", 4: "GF(16) = GF(2)[x]/(x^4 + x + 1)"}[n]
    body = "def terms():\n    return [\n" + "".join(f"        ({a:#b}, {b:#b}, {w:#b}),\n" for a, b, w in terms) + "    ]\n"
    return (f"A bilinear algorithm multiplies a and b in {field}. Field elements are {n}-bit integers "
            f"(bit i is the coefficient of x^i). The algorithm is a list of terms (alpha, beta, w): "
            f"the product is the XOR of w over the terms where parity(a & alpha) and parity(b & beta) are both 1. "
            f"Each term costs one AND gate. This algorithm is correct and uses {len(terms)} terms:\n\n"
            f"```python\n{body}```\n\n"
            f"Write a correct algorithm with FEWER terms. Use ideas such as Karatsuba: products of sums "
            f"like (a0+a1)(b0+b1) share work. Reply with one Python code block defining terms() only.")

def extract(text):
    m = re.findall(r"```(?:python)?\n(.*?)```", text, re.S)
    return m[-1] if m else text

res = {"repo": repo, "download_s": round(dl), "load_s": round(load), "rounds": []}
sp = SamplingParams(n=32, temperature=0.8, top_p=0.95, max_tokens=1500)
total_tok, total_s = 0, 0.0
for n in (3, 4):
    best = schoolbook(n)
    for rnd in (1, 2):
        msgs = [{"role": "user", "content": prompt(n, best)}]
        text = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        t0 = time.time()
        out = llm.generate([text], sp)[0]
        dt = time.time() - t0
        toks = sum(len(o.token_ids) for o in out.outputs)
        total_tok += toks; total_s += dt
        scores = []
        for o in out.outputs:
            v = verify(extract(o.text), n)
            scores.append(v)
            if v.get("ok") and v["terms"] < len(best):
                ns = {}
                try:
                    exec(extract(o.text), ns); best = [tuple(t) for t in ns["terms"]()]
                except Exception:
                    pass
        okc = [s["terms"] for s in scores if s.get("ok")]
        res["rounds"].append({"n": n, "round": rnd, "samples": len(scores), "valid": len(okc),
                              "valid_counts": sorted(okc), "best_after": len(best),
                              "tokens": toks, "seconds": round(dt, 1), "tok_per_s": round(toks / dt, 1)})
        print(label, res["rounds"][-1], flush=True)
res["overall_tok_per_s"] = round(total_tok / total_s, 1)
json.dump(res, open(f"/kaggle/working/probe_{label}.json", "w"), indent=1)
sys.stdout.flush()
os._exit(0)          # vLLM can hang at interpreter exit; leave at once (run 1's 7B child hung 33 minutes)
''')
open("/kaggle/working/probe_child.py", "w").write(CHILD)

# Run 1 (2026-11-25) measured the 7B; its child hung at exit and held the GPUs, so the 14B and 32B
# never started. Run 2 measures those two only, each in its own process group, killed whole when done.
PLAN = [(m, l) for m, l in (("Qwen/Qwen2.5-Coder-7B-Instruct", "7b"),
                            ("Qwen/Qwen2.5-Coder-14B-Instruct-AWQ", "14b_awq"),
                            ("Qwen/Qwen2.5-Coder-32B-Instruct-AWQ", "32b_awq"))
        if l in os.environ.get("PROBE_SIZES", "14b_awq,32b_awq").split(",")]
import signal  # noqa: E402
for repo, label in PLAN:
    if time.time() - START > 70 * 60:
        R["models"][label] = {"skipped": "time"}
        continue
    t = time.time()
    log = open(f"/kaggle/working/probe_{label}.log", "w")
    p = subprocess.Popen([sys.executable, "/kaggle/working/probe_child.py", repo, label], stdout=log,
                         stderr=subprocess.STDOUT, start_new_session=True)
    try:
        p.wait(timeout=35 * 60)
    except subprocess.TimeoutExpired:
        pass
    try:
        os.killpg(p.pid, signal.SIGKILL)       # the child and every worker it started
    except ProcessLookupError:
        pass
    time.sleep(10)
    log.close()
    f = f"/kaggle/working/probe_{label}.json"
    R["models"][label] = json.load(open(f)) if os.path.exists(f) else {
        "failed": True, "tail": open(f"/kaggle/working/probe_{label}.log").read()[-6000:]}
    R["models"][label]["wall_s"] = round(time.time() - t)
    R["models"][label]["gpu_after"] = sh("nvidia-smi --query-gpu=memory.used --format=csv,noheader")[1]
    save()
R["total_s"] = round(time.time() - START)
save()
print(json.dumps(R, indent=1))
