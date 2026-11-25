"""A verified search with Qwen2.5-Coder on Kaggle's GPUs (written by Claude).

The model proposes; an exact checker decides. Nothing the model writes is
trusted: every candidate runs only in a separate process with a time
limit, on Kaggle's machine, and counts only if the checker passes it.

The loop, after published evolutionary searches with open coder models
(FunSearch's islands; CodeEvolve and ShinkaEvolve's mix of rewrite and
repair):
- a pool of islands, each keeping its best few verified programs;
- each step picks an island and a parent (better programs more often),
  shows the model the parent and its score, and asks for a better one;
- a candidate that fails its check goes back once, with the checker's
  message, for repair: repair is the model's strongest published skill;
- now and then an island's best moves to another island.

A task is a plugin: a starting program, a prompt describing the goal, and a
checker that returns {"ok": bool, "score": number (lower is better),
"message": str}. The first task is the probe's, bilinear multiplication in
a binary field (the score is the number of AND terms); the dqi pair query
is added once its harness exists (tools/kaggle/pairq_read.py).

    python qwen_search.py --task bilinear:4 --model Qwen/Qwen2.5-Coder-14B-Instruct-AWQ --minutes 60
    python qwen_search.py --task bilinear:3 --fake      # a local test, without a model

Results: /kaggle/working/search.json (every verified improvement, with its
program text and when it was found) and search_log.jsonl (one line a step).
"""
import argparse, json, os, random, re, subprocess, sys, tempfile, textwrap, time

OUT = os.environ.get("SEARCH_OUT", "/kaggle/working")


# ---------------------------------------------------------------- tasks
class Bilinear:
    """Bilinear multiplication in GF(2^n): terms (alpha, beta, w); score = number of terms."""
    MODS = {2: 0b111, 3: 0b1011, 4: 0b10011, 5: 0b100101, 6: 0b1000011}
    NAMES = {2: "x^2 + x + 1", 3: "x^3 + x + 1", 4: "x^4 + x + 1", 5: "x^5 + x^2 + 1", 6: "x^6 + x + 1"}

    def __init__(self, n):
        self.n, self.mod = n, self.MODS[n]
        self.name = f"bilinear:{n}"

    def fmul(self, x, y):
        n, r = self.n, 0
        for i in range(n):
            if y >> i & 1:
                r ^= x << i
        for i in range(2 * n - 2, n - 1, -1):
            if r >> i & 1:
                r ^= self.mod << (i - n)
        return r

    def start(self):
        n = self.n
        terms = [(1 << i, 1 << j, self.fmul(1 << i, 1 << j)) for i in range(n) for j in range(n)]
        return self.render(terms)

    @staticmethod
    def render(terms):
        return "def terms():\n    return [\n" + "".join(
            f"        ({a:#b}, {b:#b}, {w:#b}),\n" for a, b, w in terms) + "    ]\n"

    def describe(self):
        n = self.n
        return (f"A bilinear algorithm multiplies a and b in GF(2^{n}) = GF(2)[x]/({self.NAMES[n]}). Field "
                f"elements are {n}-bit integers (bit i is the coefficient of x^i). The algorithm is a list of "
                f"terms (alpha, beta, w): the product is the XOR of w over the terms where parity(a & alpha) "
                f"and parity(b & beta) are both 1. Each term costs one AND gate, so fewer terms is better.")

    def checker(self):
        return textwrap.dedent(f"""
            import json, sys
            n, MOD = {self.n}, {self.mod}
            def fmul(x, y):
                r = 0
                for i in range(n):
                    if y >> i & 1: r ^= x << i
                for i in range(2 * n - 2, n - 1, -1):
                    if r >> i & 1: r ^= MOD << (i - n)
                return r
            def out(ok, score, message, payload=None):
                print(json.dumps({{"ok": ok, "score": score, "message": message, "payload": payload}})); sys.exit(0)
            ns = {{}}
            try:
                exec(open(sys.argv[1]).read(), ns)
                terms = [tuple(int(v) for v in t) for t in ns["terms"]()]
            except Exception as e:
                out(False, None, "the program did not run: %s: %s" % (type(e).__name__, str(e)[:300]))
            if not terms or any(len(t) != 3 for t in terms):
                out(False, None, "terms() must return a non-empty list of (alpha, beta, w) triples")
            par = lambda v: bin(v).count("1") & 1
            for a in range(1 << n):
                for b in range(1 << n):
                    got = 0
                    for al, be, w in terms:
                        if par(a & al) and par(b & be):
                            got ^= w
                    if got != fmul(a, b):
                        out(False, len(terms), "wrong product for a=%d, b=%d: got %d, want %d (%d terms)"
                            % (a, b, got, fmul(a, b), len(terms)))
            out(True, len(terms), "correct, %d terms" % len(terms), terms)
            """)

    def canonical(self, payload):
        return self.render(payload)


TASKS = {"bilinear": Bilinear}


def make_task(spec):
    kind, _, arg = spec.partition(":")
    return TASKS[kind](int(arg)) if arg else TASKS[kind]()


# ---------------------------------------------------------------- checking
def check(task, program, timeout=20):
    with tempfile.TemporaryDirectory() as d:
        cand, chk = os.path.join(d, "cand.py"), os.path.join(d, "check.py")
        open(cand, "w").write(program)
        open(chk, "w").write(task.checker())
        try:
            p = subprocess.run([sys.executable, "-I", chk, cand], capture_output=True, text=True,
                               timeout=timeout, cwd=d)
            return json.loads(p.stdout.strip().splitlines()[-1])
        except subprocess.TimeoutExpired:
            return {"ok": False, "score": None, "message": "timed out after %d s" % timeout}
        except Exception as e:      # noqa: BLE001
            return {"ok": False, "score": None, "message": "no verdict: %s" % type(e).__name__}


def extract(text):
    m = re.findall(r"```(?:python)?\n(.*?)```", text, re.S)
    return m[-1] if m else text


# ---------------------------------------------------------------- prompts
def improve_prompt(task, parent, score, other=None):
    p = (f"{task.describe()}\n\nThis program is correct and scores {score} (lower is better):\n\n"
         f"```python\n{parent}```\n\n")
    if other is not None:
        p += f"Another correct program, scoring {other[1]}, for ideas:\n\n```python\n{other[0]}```\n\n"
    p += ("Write a correct program with a lower score. Think about structure the current one does not use "
          "(shared sums, Karatsuba-style products of sums, the field's reduction). "
          "Reply with one Python code block only.")
    return p


def repair_prompt(task, candidate, message):
    return (f"{task.describe()}\n\nThis attempt is wrong:\n\n```python\n{candidate}```\n\n"
            f"The checker says: {message}\n\nFix it so that it is correct, keeping its idea and its low score "
            f"where you can. Reply with one Python code block only.")


# ---------------------------------------------------------------- models
class Fake:
    """A stand-in for the model, for local tests: random edits of the parent's terms."""

    def __init__(self, task, seed=0):
        self.task, self.rng = task, random.Random(seed)

    def generate(self, prompts, n):
        outs = []
        for p in prompts:
            prog = p.split("```python\n", 1)[1].split("```", 1)[0] if "```python" in p else ""
            res = []
            for _ in range(n):
                ns = {}
                try:
                    exec(prog, ns)
                    terms = list(ns["terms"]())
                except Exception:       # noqa: BLE001
                    terms = []
                r = self.rng.random()
                if terms and r < 0.4:
                    terms.pop(self.rng.randrange(len(terms)))
                elif terms and r < 0.8:
                    i = self.rng.randrange(len(terms))
                    a, b, w = terms[i]
                    m = (1 << self.task.n) - 1
                    terms[i] = (a ^ self.rng.randint(0, m), b ^ self.rng.randint(0, m), w ^ self.rng.randint(0, m))
                text = "```python\n" + Bilinear.render(terms) + "```" if r < 0.95 else "no code here"
                res.append(text)
            outs.append(res)
        return outs, sum(len(t) for r in outs for t in r) // 4


class Qwen:
    def __init__(self, path, max_len=8192):
        from vllm import LLM
        self.llm = LLM(model=path, dtype="half", tensor_parallel_size=2, enforce_eager=True,
                       disable_custom_all_reduce=True, gpu_memory_utilization=0.90, max_model_len=max_len)
        self.tok = self.llm.get_tokenizer()

    def generate(self, prompts, n, temperature=0.8):
        from vllm import SamplingParams
        sp = SamplingParams(n=n, temperature=temperature, top_p=0.95, max_tokens=2000)
        texts = [self.tok.apply_chat_template([{"role": "user", "content": p}], tokenize=False,
                                              add_generation_prompt=True) for p in prompts]
        res = self.llm.generate(texts, sp)
        return [[o.text for o in r.outputs] for r in res], sum(len(o.token_ids) for r in res for o in r.outputs)


# ---------------------------------------------------------------- the loop
def run(task, model, minutes, islands=4, keep=5, n=16, batch=4, migrate_every=10, seed=0):
    rng = random.Random(seed)
    start = task.start()
    v = check(task, start)
    assert v["ok"], v
    pools = [[(v["score"], start)] for _ in range(islands)]
    best = (v["score"], start)
    found = [{"t": 0.0, "score": v["score"], "program": start, "how": "start"}]
    log = open(os.path.join(OUT, "search_log.jsonl"), "w")
    t0, step, tokens, checked, valid, repaired = time.time(), 0, 0, 0, 0, 0
    seen = {start}

    def add(i, score, prog, how):
        nonlocal best
        if prog in seen:
            return
        seen.add(prog)
        pools[i].append((score, prog))
        pools[i].sort(key=lambda x: x[0])
        del pools[i][keep:]
        if score < best[0]:
            best = (score, prog)
            found.append({"t": round(time.time() - t0, 1), "score": score, "program": prog, "how": how})

    while time.time() - t0 < minutes * 60:
        step += 1
        jobs = []
        for _ in range(batch):
            i = rng.randrange(islands)
            pool = pools[i]
            w = [1.0 / (1 + k) for k in range(len(pool))]
            score, parent = rng.choices(pool, weights=w)[0]
            j = rng.randrange(islands)
            other = rng.choice(pools[j]) if j != i and rng.random() < 0.3 else None
            other = (other[1], other[0]) if other else None
            jobs.append((i, improve_prompt(task, parent, score, other)))
        outs, tk = model.generate([p for _, p in jobs], n)
        tokens += tk
        repairs = []
        for (i, _), texts in zip(jobs, outs):
            for text in texts:
                cand = extract(text)
                r = check(task, cand)
                checked += 1
                if r["ok"]:
                    valid += 1
                    add(i, r["score"], task.canonical(r["payload"]) if r.get("payload") else cand, "rewrite")
                elif r.get("score") is not None and r["score"] < best[0] + 2:
                    repairs.append((i, repair_prompt(task, cand, r["message"])))
        if repairs:
            repairs = repairs[:batch * 2]
            outs, tk = model.generate([p for _, p in repairs], max(2, n // 4))
            tokens += tk
            for (i, _), texts in zip(repairs, outs):
                for text in texts:
                    r = check(task, extract(text))
                    checked += 1
                    if r["ok"]:
                        valid += 1
                        repaired += 1
                        add(i, r["score"], task.canonical(r["payload"]) if r.get("payload") else extract(text),
                            "repair")
        if step % migrate_every == 0:
            a, b = rng.sample(range(islands), 2)
            add(b, *pools[a][0], "migration")
        log.write(json.dumps({"step": step, "t": round(time.time() - t0, 1), "best": best[0],
                              "islands": [p[0][0] for p in pools], "checked": checked, "valid": valid,
                              "repaired": repaired, "tokens": tokens}) + "\n")
        log.flush()
        summary = {"task": task.name, "minutes": minutes, "steps": step, "checked": checked, "valid": valid,
                   "repaired": repaired, "tokens": tokens, "best_score": best[0], "found": found,
                   "islands": [[s for s, _ in p] for p in pools]}
        json.dump(summary, open(os.path.join(OUT, "search.json"), "w"), indent=1)
    return summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", default="bilinear:4")
    ap.add_argument("--model", default="Qwen/Qwen2.5-Coder-14B-Instruct-AWQ")
    ap.add_argument("--minutes", type=float, default=60)
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    task = make_task(a.task)
    if a.fake:
        model = Fake(task, a.seed)
    else:
        from huggingface_hub import snapshot_download
        path = snapshot_download(a.model, cache_dir="/tmp/hf",
                                 allow_patterns=["*.json", "*.safetensors", "*.txt", "*.model", "*.py"])
        model = Qwen(path)
    s = run(task, model, a.minutes, seed=a.seed)
    print(json.dumps({k: v for k, v in s.items() if k != "found"}, indent=1))
    print("improvements:", [(f["t"], f["score"], f["how"]) for f in s["found"]])


if __name__ == "__main__":
    main()
