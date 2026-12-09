"""Involute dqi verifier read (written by Claude). Read only; nothing is submitted.

Copies the text of the competition's dqi verifier package to the output, so
that we can read how it draws its shots and counts a value error, before a
second run finds the shot our round-4 decoder got wrong. Nothing is run but
the import.
"""
import glob, json, pathlib, inspect, sys
comp = glob.glob("/kaggle/input/**/verify_submission_invsqrt.py", recursive=True)
roots = {pathlib.Path(p).parents[2] for p in comp}
roots = [r for r in roots if (r / "kickmix").is_dir() and (r / "sample_submission").is_dir()]
assert len(roots) == 1, roots
ROOT = roots[0]
out = {"root": str(ROOT), "files": {}}
for p in sorted((ROOT / "verifiers").rglob("*.py")):
    if "dqi" in str(p.relative_to(ROOT)).lower() or p.parent.name == "verifiers":
        out["files"][str(p.relative_to(ROOT))] = p.read_text()
out["tree"] = sorted(str(p.relative_to(ROOT)) for p in ROOT.rglob("*") if p.is_file() and p.stat().st_size < 10**7)[:400]
pathlib.Path("/kaggle/working/vd_src.json").write_text(json.dumps(out))
print({k: len(v) for k, v in out["files"].items()})
