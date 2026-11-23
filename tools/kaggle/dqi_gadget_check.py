"""Involute dqi gadget check 1 (written by Claude). Read only; nothing is
submitted.

Runs our GF(2^12) gadgets, built on Kaggle by our own generator code
(embedded below with each module's SHA-256), through kickmix's own
Simulator, against kickmix's own field:
- c ^= a * b (`mul_acc`, 44 Toffolis);
- out ^= 1 / a (`inverse_acc`, 220 Toffolis);
on random inputs, with the simulator's random measurement outcomes. For
each: wrong outputs, inputs changed, dirty ancillas, phase flips, and
Toffolis per shot. Results: /kaggle/working/gadget_check.json.

Run tools/kaggle/embed.py on this file from the repository root to fill
the module markers.
"""
import glob, hashlib, json, pathlib, sys, time, types, traceback

import numpy as np

comp = glob.glob("/kaggle/input/**/verify_submission_invsqrt.py", recursive=True)
ROOT = pathlib.Path(comp[0]).parents[2]
sys.path[:0] = [str(ROOT / "kickmix")]
import kickmix as km  # noqa: E402

OUT = pathlib.Path("/kaggle/working")
LOG = {"started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "checks": [], "modules": {}}


def load_module(name, src, sha):
    assert hashlib.sha256(src.encode()).hexdigest() == sha, f"embedded {name} changed"
    mod = types.ModuleType(name)
    sys.modules[name] = mod
    exec(compile(src, name, "exec"), mod.__dict__)
    LOG["modules"][name] = sha
    return mod


pkg = types.ModuleType("vqcc")
pkg.__path__ = []
sys.modules["vqcc"] = pkg
load_module("vqcc.dqi_model", r'''@@SRC:vqcc/dqi_model.py@@''', "@@SHA256:vqcc/dqi_model.py@@")
build = load_module("vqcc.build", r'''@@SRC:vqcc/build.py@@''', "@@SHA256:vqcc/build.py@@")
load_module("vqcc.gf_bilinear", r'''@@SRC:vqcc/gf_bilinear.py@@''', "@@SHA256:vqcc/gf_bilinear.py@@")
gfc = load_module("vqcc.gf_circuits", r'''@@SRC:vqcc/gf_circuits.py@@''', "@@SHA256:vqcc/gf_circuits.py@@")

F = km.GF2Field(12)
BATCH = 2048
rng = np.random.default_rng(20261123)


def to_bits(values):
    """(batch,) words -> (12, batch) booleans, bit i first."""
    return ((values[None, :] >> np.arange(12)[:, None]) & 1) == 1


def from_bits(bits):
    return (bits.astype(np.int64) << np.arange(12)[:, None]).sum(axis=0)


def run(name, b, inputs, outputs_expected, seed):
    path = OUT / f"{name}.kmx"
    path.write_text(b.to_kmx())
    c = km.Circuit.from_file(str(path), format="kmx")
    sim = km.Simulator(batch_size=BATCH, debug_print=False, counting_operations=True, seed=seed)
    sim.use_same_registers_as(c)
    regs = c.register_data
    for reg, vals in inputs.items():
        sim.write_across_shots(regs[reg], to_bits(vals))
    sim.do(c)
    res = {"name": name, "num_qubits": int(c.num_qubits),
           "toffolis_per_shot": float(sim.operation_statistics().num_toffoli_like) / BATCH}
    named = {q for reg in regs for q in list(regs[reg])}
    wrong = np.zeros(BATCH, dtype=bool)
    for reg, want in {**{k: v for k, v in inputs.items()}, **outputs_expected}.items():
        got = from_bits(np.asarray(sim.read_across_shots(regs[reg])))
        wrong |= got != want
    res["wrong_outputs_or_inputs"] = int(wrong.sum())
    anc = [km.q(k) for k in range(c.num_qubits) if km.q(k) not in named]
    junk = np.asarray(sim.read_across_shots(km.array(anc))).any(axis=0) if anc else np.zeros(BATCH, bool)
    res["dirty_ancillas"] = int(junk.sum())
    res["phase_flips"] = int(np.asarray(sim.read_phase_flipped_across_shots()).sum())
    res["ok"] = res["wrong_outputs_or_inputs"] == 0 and res["dirty_ancillas"] == 0 and res["phase_flips"] == 0
    LOG["checks"].append(res)
    print(json.dumps(res))


try:
    a = rng.integers(0, 4096, BATCH)
    bb = rng.integers(0, 4096, BATCH)
    c0 = rng.integers(0, 4096, BATCH)
    want = np.array([int(F.mul(int(x), int(y))) for x, y in zip(a, bb)]) ^ c0
    LOG["field_matches_ours"] = bool(all(int(F.mul(int(x), int(y))) == sys.modules["vqcc.dqi_model"].GF().mul(int(x), int(y))
                                         for x, y in zip(a[:500], bb[:500])))
    b = build.Builder()
    A, B, C = b.alloc(12), b.alloc(12), b.alloc(12)
    for n, r in (("A", A), ("B", B), ("C", C)):
        b.register(n, r)
    gfc.mul_acc(b, A, B, C)
    run("mul_acc", b, {"A": a, "B": bb, "C": c0}, {"C": want}, seed=1)

    a = rng.integers(0, 4096, BATCH)
    o0 = rng.integers(0, 4096, BATCH)
    a[:3] = [0, 1, 4095]
    want = np.array([int(F.inverse(int(x))) if hasattr(F, "inverse") and x else
                     (sys.modules["vqcc.dqi_model"].GF().inv(int(x)) if x else 0) for x in a]) ^ o0
    b = build.Builder()
    A, O = b.alloc(12), b.alloc(12)
    b.register("A", A)
    b.register("O", O)
    gfc.inverse_acc(b, A, O)
    run("inverse_acc", b, {"A": a, "O": o0}, {"O": want}, seed=2)
except Exception:
    LOG["error"] = traceback.format_exc()
    print(LOG["error"])

LOG["all_ok"] = bool(LOG["checks"]) and all(c["ok"] for c in LOG["checks"]) and "error" not in LOG
LOG["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
(OUT / "gadget_check.json").write_text(json.dumps(LOG, indent=1))
print("all_ok", LOG["all_ok"])
