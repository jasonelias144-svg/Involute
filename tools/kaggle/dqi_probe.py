"""Involute dqi probe 1 (written by Claude). Read only; nothing is submitted.

Prints what a bit-exact classical model of the dqi decoder needs from
kickmix: GF(2^12)'s modulus and primitive element, products and powers to
check against, and the verifier's default distribution parameters; and the
names of the circuit builder's methods, for the build later.
Results: /kaggle/working/probe1.json.
"""
import glob, json, pathlib, sys
comp = glob.glob("/kaggle/input/**/verify_submission_invsqrt.py", recursive=True)
ROOT = pathlib.Path(comp[0]).parents[2]
sys.path[:0] = [str(ROOT / "kickmix"), str(ROOT / "verifiers")]
import kickmix as km
from dqi import verify_submission_dqi as vd

out = {"kickmix_version": getattr(km, "__version__", None)}
F = km.GF2Field(12)
out["field_attrs"] = [a for a in dir(F) if not a.startswith("__")]
for a in out["field_attrs"]:
    try:
        v = getattr(F, a)
        if isinstance(v, (int, str, bool, float)):
            out[f"field.{a}"] = v
    except Exception as e:
        out[f"field.{a}"] = f"error {e!r}"
prim = F.primitive_element
out["primitive_element"] = int(prim)
out["pow_prim_0_to_40"] = [int(F.pow(prim, k)) for k in range(41)]
pairs = [(3, 5), (4095, 4095), (2048, 2), (1234, 3210), (prim, prim), (77, 2049)]
if hasattr(F, "mul"):
    out["mul_samples"] = [[a, b, int(F.mul(a, b))] for a, b in pairs]
spec = vd.ProblemSpecDQI.benchmark_instance()
out["spec"] = {"m": spec.m, "n": spec.n, "degree": spec.degree, "r": spec.r, "num_shots": spec.num_shots, "max_errors": spec.max_errors}
out["vd_names"] = [n for n in dir(vd) if not n.startswith("_")]
out["km_names"] = [n for n in dir(km) if not n.startswith("_")]
out["builder_methods"] = [n for n in dir(km.CircuitBuilder) if not n.startswith("_")]
pathlib.Path("/kaggle/working/probe1.json").write_text(json.dumps(out, indent=1, default=str))
print(json.dumps({k: out[k] for k in ("primitive_element", "spec")}, default=str))
print("field attrs:", out["field_attrs"])
