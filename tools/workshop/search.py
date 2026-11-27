"""Private circuit workshop. Every recorded candidate is compiled and simulated."""
import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import random
import sys
import time

from tools.workshop.circuits import Design, FEATURES, WEIGHTS, compile_design, panels, screen


def save(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, sort_keys=True, indent=2) + "\n")
    tmp.replace(path)


def utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def rank(reading):
    if reading["proxy_cost"] is not None:
        return (0, reading["proxy_cost"])
    return (1, not reading["clean"], reading["worst_ratio"])


def random_design(rng):
    k = rng.choice((0, 1, 1, 2, 2, 3))
    terms = tuple(sorted((f, rng.choice(WEIGHTS)) for f in rng.sample(FEATURES, k)))
    return Design(rng.randint(12, 16), rng.randint(29, 37), terms)


def vary(parent, mate, rng):
    move = rng.choice(("precision", "division", "edit", "edit", "drop", "combine"))
    j, steps, terms = parent.j, parent.steps, dict(parent.terms)
    if move == "precision":
        j = min(16, max(12, j + rng.choice((-1, 1))))
    elif move == "division":
        steps = min(37, max(29, steps + rng.choice((-2, -1, 1, 2))))
    elif move == "combine":
        j = rng.choice((j, mate.j))
        steps = rng.choice((steps, mate.steps))
        terms.update(rng.sample(mate.terms, rng.randint(0, len(mate.terms))))
    elif move == "drop" and terms:
        del terms[rng.choice(list(terms))]
    else:
        terms[rng.choice(FEATURES)] = rng.choice(WEIGHTS)
    while len(terms) > 3:
        del terms[rng.choice(list(terms))]
    parents = [parent.key(), mate.key()] if move == "combine" else [parent.key()]
    return Design(j, steps, tuple(sorted(terms.items()))), move, parents


class ModelSeat:
    """Offline Qwen2.5-Coder selects a concrete, legal edit by next-token logits."""
    def __init__(self, root):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        paths = sorted(p.parent for p in root.rglob("config.json")
                       if "coder" in str(p).lower() and (p.parent/"tokenizer.json").exists())
        if len(paths) != 1:
            raise RuntimeError(f"expected one local coder model, found {len(paths)}")
        torch.set_num_threads(min(3, torch.get_num_threads()))
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(paths[0], local_files_only=True)
        dtype = torch.bfloat16 if getattr(torch.cpu, "_is_avx512_bf16_supported", lambda: False)() else torch.float32
        self.model = AutoModelForCausalLM.from_pretrained(paths[0], torch_dtype=dtype,
                                                         local_files_only=True).eval()
        letters = [self.tok.encode(c, add_special_tokens=False) for c in "ABCD"]
        if any(len(t) != 1 for t in letters):
            raise ValueError("ambiguous menu tokens")
        self.ids = [t[0] for t in letters]

    def vote(self, menu, feedback):
        options = [f"{letter} {d.key()} ({move})" for letter, (d, move, _) in zip("ABCD", menu)]
        prompt = ("Choose a reversible inverse-square-root circuit to test. Lower correct cost wins. "
                  "j and steps control root and division precision. Each R predicate changes terminal phase. "
                  "Worst error/tolerance must be below one. Last tester report: " + feedback +
                  "\nChoose a single letter for the next candidate.\n" + "\n".join(options))
        rendered = self.tok.apply_chat_template([dict(role="user", content=prompt)],
                                                tokenize=False, add_generation_prompt=True)
        with self.torch.inference_mode():
            logits = self.model(**self.tok(rendered, return_tensors="pt")).logits[0, -1, self.ids[:len(menu)]]
        return int(logits.argmax()), [round(float(x), 5) for x in logits.tolist()]


def official(kmx_path, out, log):
    from glob import glob
    roots = [Path(p).parents[2] for p in glob("/kaggle/input/**/verify_submission_invsqrt.py", recursive=True)]
    roots = [p for p in roots if (p/"kickmix").is_dir() and (p/"sample_submission").is_dir()]
    if len(roots) != 1:
        raise RuntimeError(f"expected one competition install, found {len(roots)}")
    sys.path[:0] = [str(roots[0]/"kickmix"), str(roots[0]/"verifiers")]
    import kickmix as km
    from invsqrt import verify_submission_invsqrt as vi
    circuit = km.Circuit.from_file(str(kmx_path), format="kmx")
    digest = hashlib.sha256(kmx_path.read_bytes()).hexdigest()
    rows = []
    for salt in ("", "involute-workshop-second-salt"):
        log("official_start", digest=digest, salt=salt)
        raw = vi.verify(circuit, vi.ProblemSpecInvSqrt.for_n_p(10), salt=salt)
        fields = ("status", "score", "num_qubits", "toffoli_count", "t_count", "rotation_count",
                  "verified_shots", "value_errors", "phase_errors")
        row = {k:raw[k] for k in fields if k in raw}
        row = json.loads(json.dumps(row, default=lambda x: x.item()))
        rows.append(dict(salt=salt, **row))
        save(out/f"official-{digest[:16]}.json", dict(sha256=digest, results=rows))
        log("official_result", digest=digest, **rows[-1])
    return rows


def run(arm, out, seconds, limit, seed, allow_official):
    out.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    history = out/"events.jsonl"
    counts = Counter()
    def log(kind, **record):
        counts[kind] += 1
        event = dict(kind=kind, utc=utc(), elapsed_s=round(time.monotonic()-start, 3), **record)
        with history.open("a") as handle:
            handle.write(json.dumps(event, sort_keys=True)+"\n")
        if kind != "design" or counts["design"] <= 3 or counts["design"] % 24 == 0:
            brief = event if kind != "design" else dict(kind=kind, n=counts[kind], actor=record["actor"],
                          design=record["key"], ratio=record["reading"]["worst_ratio"],
                          proxy_cost=record["reading"]["proxy_cost"], sha256=record["reading"]["sha256"])
            print("WORKSHOP", json.dumps(brief), flush=True)
    log("open", arm=arm, seed=seed, search_seconds=seconds, max_trials=limit,
        neutral_precision=14, neutral_steps=37, model="Qwen2.5-Coder-0.5B-Instruct" if arm=="council" else None)
    board = panels(seed, 768)
    rng = random.Random(seed)
    anchor = Design(14,37)
    baseline = screen(compile_design(anchor), board, "random", seed)
    log("calibration", design=anchor.key(), reading=baseline)
    population = {anchor:baseline}
    seen = {anchor}
    witnessed = []
    checked = {}
    latest = f"{anchor.key()}, sampled cost {baseline['proxy_cost']:.1f}."
    seat = None
    if arm == "council":
        try:
            seat = ModelSeat(Path("/kaggle/input"))
            log("model_ready", model="Qwen2.5-Coder-0.5B-Instruct")
        except Exception as exc:
            log("model_unavailable", error=f"{type(exc).__name__}: {exc}", fallback="recorded algorithmic inheritance")
    def official_attempt(digest):
        try:
            return official(out/f"{digest[:16]}.kmx", out, log)
        except Exception as exc:
            log("official_error", digest=digest, error=f"{type(exc).__name__}: {exc}")
            return []

    contender = None
    official_digests = set()
    for trial in range(1, limit+1):
        if trial > 1 and time.monotonic()-start >= seconds:
            break
        elite = sorted(population, key=lambda d:rank(population[d]))[:10]
        pool = []
        while len(pool) < 4:
            if arm == "control" or rng.random()<0.24:
                candidate = (random_design(rng), "random", [])
            else:
                candidate = vary(rng.choice(elite), rng.choice(elite), rng)
            if candidate[0] not in seen and all(candidate[0] != x[0] for x in pool):
                pool.append(candidate)
        idx, actor, votes = 0, ("uniform sampler" if arm=="control" else "inheritance policy"), None
        if seat is not None and trial % 4 == 1:
            try:
                idx, votes = seat.vote(pool, latest)
                actor = "Qwen2.5-Coder-0.5B-Instruct"
            except Exception as exc:
                log("model_unavailable", error=f"{type(exc).__name__}: {exc}", fallback="recorded algorithmic inheritance")
                seat = None
        design, method, parents = pool[idx]
        compiled = compile_design(design)
        data = screen(compiled, board, "random", seed)
        log("design", trial=trial, actor=actor, key=design.key(), spec=asdict(design), parents=parents,
            move=method, reading=data, menu=[c[0].key() for c in pool] if votes else None, logits=votes)
        seen.add(design)
        population[design] = data
        if trial % 8 == 0 or trial == 1:
            # Fresh draws and square boundaries plus up to 24 recent counterexamples.
            # Control receives an equal allowance of independently sampled inputs.
            import numpy as np
            extras = witnessed[-24:] if arm != "control" else []
            fill = np.random.default_rng(seed+trial).integers(1, 3133453, 24-len(extras))
            test_board = panels(seed+trial*171, 4096, extras+list(fill))
            pending = [d for d in population if d not in checked]
            chosen = min(pending, key=lambda d:rank(population[d]))
            actual = screen(compile_design(chosen), test_board, "one", seed+trial)
            checked[chosen] = actual
            if actual["failures"]:
                witnessed.append(actual["worst_x"])
                if arm != "control":
                    population.pop(chosen)
            latest = (f"{chosen.key()} worst ratio {actual['worst_ratio']:.5f} at x={actual['worst_x']}, "
                      f"signed phase error {actual['signed_error']} units, tolerance {actual['tolerance']}.")
            log("test", trial=trial, key=chosen.key(), actor="boundary tester", reading=actual,
                retained_witnesses=extras, fresh_panel_seed=seed+trial*171)
            if chosen != anchor and actual["proxy_cost"] is not None and population[chosen]["proxy_cost"] is not None:
                quality = max(actual["proxy_cost"], population[chosen]["proxy_cost"])
                if contender is None or quality < contender[0]:
                    contender = (quality, chosen)
                    csource, digest, _, _ = compile_design(chosen)
                    (out/f"{digest[:16]}.kmx").write_text(csource)
                    log("promotion", key=chosen.key(), digest=digest, sampled_cost=quality)
        # Exercise the official verifier during the run, then again at closing for a new champion.
        if allow_official and contender and not official_digests and time.monotonic()-start >= seconds*0.30:
            _, digest, _, _ = compile_design(contender[1])
            official_attempt(digest)
            official_digests.add(digest)
    if allow_official and contender:
        _, digest, _, _ = compile_design(contender[1])
        if digest not in official_digests:
            official_attempt(digest)
    log("closed", trials=counts["design"], tests=counts["test"], contender=contender[1].key() if contender else None,
        witness_count=len(witnessed))
    save(out/"summary.json", dict(arm=arm, seed=seed, counts=dict(counts), finished=utc(),
         contender=asdict(contender[1]) if contender else None,
         events_sha256=hashlib.sha256(history.read_bytes()).hexdigest()))


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("arm", choices=["control","inheritance","council"])
    p.add_argument("out", type=Path)
    p.add_argument("--seconds", type=int, default=9000)
    p.add_argument("--limit", type=int, default=100000)
    p.add_argument("--seed", type=int, default=2711)
    p.add_argument("--official", action="store_true")
    a=p.parse_args()
    run(a.arm, a.out, a.seconds, a.limit, a.seed, a.official)
