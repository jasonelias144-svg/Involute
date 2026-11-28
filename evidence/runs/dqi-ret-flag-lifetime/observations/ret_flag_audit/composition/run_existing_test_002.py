"""Run one unchanged PR87 test, apart from its declared width snapshot.

Observers retain identical arguments/results and record the fixtures and
completed trace calls. They do not alter the circuit or simulator.
"""

from pathlib import Path
import hashlib
import json
import os
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
CANDIDATE = ROOT / "combined_candidate"
OUTPUT = ROOT / "ret_flag_audit/composition/run-002"
os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
sys.path.insert(0, str(CANDIDATE))
os.chdir(CANDIDATE)

import pytest


report = {
    "status": "running",
    "test": "tests/test_dqi_bm_circuit.py::test_forward_then_reverse_restores_everything[tower]",
    "affinity": sorted(os.sched_getaffinity(0)),
    "fixtures": [],
    "completed_traces": [],
}


def save():
    (OUTPUT / "report.json").write_text(json.dumps(report, indent=2) + "\n")


class ObserveExistingTest:
    def pytest_runtest_setup(self, item):
        module = item.module
        original_shots = module._shots
        original_run = module.run

        def observe_shots(gf):
            shots = original_shots(gf)
            for s in shots:
                _, _, _, stack = module.reference(gf, s)
                values = [int(v) for v in s]
                report["fixtures"].append({
                    "syndrome_sha256": hashlib.sha256(json.dumps(values).encode()).hexdigest(),
                    "syndrome_count": len(values),
                    "retain_rounds": [r for _, r in stack],
                })
            save()
            return shots

        def observe_run(*args, **kwargs):
            result = original_run(*args, **kwargs)
            q, phase, tof = result
            report["completed_traces"].append({
                "outcomes": kwargs["outcomes"],
                "width": args[1],
                "phase_mod_2": str(phase % 2),
                "toffoli_class_count": tof,
                "nonzero_ancillas": sum(bool(v) for v in q[840:]),
            })
            save()
            return result

        module._shots = observe_shots
        module.run = observe_run


save()
started = time.monotonic()
code = pytest.main([
    "-q", report["test"], "--durations=1", "-p", "no:cacheprovider",
    "--junitxml=" + str(OUTPUT / "junit.xml"),
], plugins=[ObserveExistingTest()])
report["pytest_exit_code"] = int(code)
report["elapsed_seconds"] = time.monotonic() - started
report["imported_project_modules"] = {
    name: str(Path(module.__file__).resolve())
    for name, module in sorted(sys.modules.items())
    if (name == "vqcc" or name.startswith("vqcc.")) and getattr(module, "__file__", None)
}
report["coverage_complete"] = (
    len(report["fixtures"]) == 5
    and any(f["retain_rounds"] for f in report["fixtures"])
    and [r["outcomes"] for r in report["completed_traces"]] == ["random", "zero", "one"] * 5
    and all(Path(p).is_relative_to(CANDIDATE) for p in report["imported_project_modules"].values())
)
report["status"] = "passed" if int(code) == 0 and report["coverage_complete"] else "failed"
save()
print(json.dumps({k: report[k] for k in ("status", "pytest_exit_code", "coverage_complete", "elapsed_seconds")}))
raise SystemExit(0 if report["status"] == "passed" else int(code) or 1)
