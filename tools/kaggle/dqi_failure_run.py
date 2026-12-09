"""Involute dqi failure 1 (written by Claude). Read only; nothing is submitted.

Round 4's decoder ("tower42") had one value error in 102,400 shots under the
empty salt, and none under the second salt. This replays the verifier's own
draw for that file and salt (its seed from the file's hash, its batches and
simulator seeds, as `verify_submission_dqi.verify` does) to find the failed
shot; records the shot (weight, positions, values, syndromes) and which
syndrome bits or work qubits it left wrong; then runs the same batch again
with other simulator seeds (other measurement outcomes), on round 4's file and
on round 3's ("tower15"). Output: /kaggle/working/failure.json.
"""
import glob, hashlib, json, pathlib, sys, time, zipfile
import numpy as np

T0 = time.time()
OUT = pathlib.Path("/kaggle/working")
comp = glob.glob("/kaggle/input/**/verify_submission_invsqrt.py", recursive=True)
roots = [r for r in {pathlib.Path(p).parents[2] for p in comp} if (r / "kickmix").is_dir() and (r / "sample_submission").is_dir()]
assert len(roots) == 1, roots
sys.path[:0] = [str(roots[0] / "kickmix"), str(roots[0] / "verifiers")]
import kickmix as km  # noqa: E402
from dqi import verify_submission_dqi as vd  # noqa: E402

LOG = {"notes": []}
def say(*a):
    print(f"[{time.time() - T0:6.0f}s]", *a, flush=True)
def save():
    (OUT / "failure.json").write_text(json.dumps(LOG, indent=1, default=str))

def load(tag):
    z = [p for p in glob.glob(f"/kaggle/input/**/involute-own-round-{tag}/**/submission.zip", recursive=True)]
    assert len(z) == 1, (tag, z)
    d = OUT / f"r{tag}"
    d.mkdir(exist_ok=True)
    with zipfile.ZipFile(z[0]) as a:
        a.extract("dqi.kmb", d)
    p = d / "dqi.kmb"
    LOG[f"round{tag}_kmb_sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
    return km.Circuit.from_file(str(p), format="kmb")

N_BATCH = vd.DEFAULT_NUM_SHOTS // vd.DEFAULT_BATCH_SIZE
spec = vd.ProblemSpecDQI.benchmark_instance(num_shots=N_BATCH * vd.DEFAULT_BATCH_SIZE)
B = vd.DEFAULT_BATCH_SIZE
weight_probs = vd.optimal_dqi_weights(spec.m, spec.max_errors, spec.degree, spec.r) ** 2
tables = vd.FieldTables(km.GF2Field(spec.degree))
max_value = (1 << tables.degree) - 1

def shots_with_errors(rng_seed):
    """sample_shots, the same draws in the same order, also keeping each shot's positions and values."""
    rng = np.random.default_rng(rng_seed)
    weights = rng.choice(len(weight_probs), size=B, p=weight_probs)
    mbuc = rng.integers(0, max_value, size=(B, spec.m), endpoint=True, dtype=np.int64)
    errs = {}
    for shot in np.flatnonzero(weights):
        k = int(weights[shot])
        pos = rng.choice(spec.m, size=k, replace=False)
        vals = rng.integers(1, max_value, size=k, endpoint=True, dtype=np.int64)
        errs[int(shot)] = (pos.tolist(), vals.tolist())
    return weights, errs

def run(circuit, task, keep_detail=False):
    start, rng_seed, sim_seed = task
    syndrome_qubits, mbuc_bits, ancilla_qubits = vd.validate_registers(circuit, spec)
    syndrome_array, mbuc_array = km.array(syndrome_qubits), km.array(mbuc_bits)
    rng = np.random.default_rng(rng_seed)
    syndromes, mbuc, phases = vd.sample_shots(spec, tables, rng, B, weight_probs)
    sim = km.Simulator(batch_size=B, debug_print=False, counting_operations=True, seed=sim_seed)
    sim.use_same_registers_as(circuit)
    inp = vd.to_bits(syndromes, spec.degree)
    sim.write_across_shots(syndrome_array, inp)
    sim.write_across_shots(mbuc_array, vd.to_bits(mbuc, spec.degree))
    sim.do(circuit)
    flipped = sim.read_phase_flipped_across_shots()
    reg_diff = sim.read_across_shots(syndrome_array) ^ inp
    junk = sim.read_across_shots(ancilla_qubits) if len(ancilla_qubits) else np.zeros((0, B), dtype=bool)
    val_err = reg_diff.any(axis=0) | junk.any(axis=0)
    phase_err = (flipped ^ phases) & ~val_err
    res = {"start": start, "value_shots": np.flatnonzero(val_err).tolist(), "phase_shots": np.flatnonzero(phase_err).tolist()}
    if keep_detail:
        res["detail"] = {}
        for j in res["value_shots"]:
            res["detail"][j] = {"syndrome_bits_wrong": np.flatnonzero(reg_diff[:, j]).tolist(),
                                "work_rows_set": np.flatnonzero(junk[:, j]).tolist(),
                                "work_qubits_set": [str(ancilla_qubits[i]) for i in np.flatnonzero(junk[:, j]).tolist()][:200],
                                "syndromes": syndromes[j].tolist()}
    return res

c4 = load(4)
h = vd._circuit_sha256(c4)
LOG["round4_circuit_sha256"] = h
seed0 = vd._initial_seed(h, "")
starts = range(0, spec.num_shots, B)
seeds = np.random.SeedSequence(seed0, pool_size=8).generate_state(8 * len(starts), dtype=np.uint64).reshape(-1, 2, 4)
tasks = [(s, int.from_bytes(seeds[i, 0], "little"), int.from_bytes(seeds[i, 1], "little")) for i, s in enumerate(starts)]
say("replaying", len(tasks), "batches of round 4 under the empty salt")
res = vd._run_parallel(lambda t: run(c4, t), tasks, None)
LOG["replay"] = {"value_errors": sum(len(r["value_shots"]) for r in res), "phase_errors": sum(len(r["phase_shots"]) for r in res),
                 "failed": [(r["start"], r["value_shots"], r["phase_shots"]) for r in res if r["value_shots"] or r["phase_shots"]]}
say("replay", LOG["replay"])
save()

bad = [(i, r) for i, r in enumerate(res) if r["value_shots"]]
c3 = load(3)
for i, r in bad:
    task = tasks[i]
    d = run(c4, task, keep_detail=True)
    weights, errs = shots_with_errors(task[1])
    rec = {"batch": i, "task": task, "again_same_seed": d}
    for j in d["value_shots"]:
        pos, vals = errs.get(j, ([], []))
        rec.setdefault("shots", {})[j] = {"weight": int(weights[j]), "positions": pos, "values": vals}
    other = [int(x) for x in np.random.SeedSequence(12345 + i).generate_state(16, dtype=np.uint64)]
    rec["round4_other_sim_seeds"] = [run(c4, (task[0], task[1], s))["value_shots"] for s in other]
    rec["round3_same_sim_seed"] = run(c3, task, keep_detail=True)
    rec["round3_other_sim_seeds"] = [run(c3, (task[0], task[1], s))["value_shots"] for s in other]
    LOG.setdefault("batches", []).append(rec)
    say("batch", i, {k: rec[k] for k in ("round4_other_sim_seeds", "round3_other_sim_seeds")})
    save()
say("done")
save()
