"""tools/kaggle/embed.py puts a module into a Kaggle script unchanged."""
import hashlib
import subprocess
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def test_embedded_module_is_the_repository_module():
    run = subprocess.run(
        [sys.executable, str(ROOT / "tools/kaggle/embed.py"), str(ROOT / "tools/kaggle/dfthcsos_onebody.py"),
         str(ROOT / "vqcc/dfthcsos_words.py")], capture_output=True, text=True, check=True).stdout
    module = (ROOT / "vqcc/dfthcsos_words.py").read_text(encoding="utf-8")
    assert "@@" not in run
    # run the script's embedding block alone: the source and checksum it holds
    block = run[run.index("MODULE_SHA256 ="):run.index('LOG["module_sha256"]')]
    g = {"hashlib": hashlib, "types": types}
    exec(block, g)
    assert g["MODULE_SRC"] == module
    assert g["MODULE_SHA256"] == hashlib.sha256(module.encode()).hexdigest()
    assert callable(g["words_mod"].optimize_one_body)
    compile(run, "run.py", "exec")


def test_two_modules_are_embedded_with_their_own_checksums():
    paths = ["vqcc/dfthcsos_words.py", "vqcc/dfthcsos_qat.py"]
    run = subprocess.run([sys.executable, "tools/kaggle/embed.py", "tools/kaggle/dfthcsos_fit2.py", *paths],
                         capture_output=True, text=True, check=True, cwd=ROOT).stdout
    assert "@@" not in run
    for path in paths:
        module = (ROOT / path).read_text(encoding="utf-8")
        assert module in run
        assert hashlib.sha256(module.encode()).hexdigest() in run
    compile(run, "run.py", "exec")


def test_an_unknown_marker_is_refused():
    # absolute paths do not match the markers, so the markers stay and the helper refuses
    run = subprocess.run([sys.executable, str(ROOT / "tools/kaggle/embed.py"), str(ROOT / "tools/kaggle/dfthcsos_fit2.py"),
                          str(ROOT / "vqcc/dfthcsos_words.py")], capture_output=True, text=True)
    assert run.returncode != 0 and "unfilled" in run.stderr


@pytest.mark.parametrize("launcher", ["tools/kaggle/dfthcsos_fit1b.py", "tools/kaggle/dfthcsos_fit1c.py"])
def test_fit1b_worker_is_carried_unchanged(launcher):
    import ast
    worker = "tools/kaggle/dfthcsos_fit1b_worker.py"
    run = subprocess.run([sys.executable, "tools/kaggle/embed.py", launcher, worker],
                         capture_output=True, text=True, check=True, cwd=ROOT).stdout
    assert "@@" not in run
    held = {node.targets[0].id: node.value.value for node in ast.parse(run).body
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id in ("WORKER_SRC", "WORKER_SHA")}
    module = (ROOT / worker).read_text(encoding="utf-8")
    assert held["WORKER_SRC"] == module
    assert held["WORKER_SHA"] == hashlib.sha256(module.encode()).hexdigest()
    compile(module, worker, "exec")


def test_portfolio_rebuild_carries_the_gate_unchanged():
    import ast
    gate = "tools/kaggle/gate.py"
    run = subprocess.run([sys.executable, "tools/kaggle/embed.py", "tools/kaggle/portfolio_rebuild.py", gate],
                         capture_output=True, text=True, check=True, cwd=ROOT).stdout
    assert "@@" not in run
    held = {node.targets[0].id: node.value.value for node in ast.parse(run).body
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id in ("GATE_SRC", "GATE_SHA")}
    module = (ROOT / gate).read_text(encoding="utf-8")
    assert held["GATE_SRC"] == module
    assert held["GATE_SHA"] == hashlib.sha256(module.encode()).hexdigest()
    assert module.count("CANDIDATE = None") == 1


def test_the_gate_runs_two_salts_or_eight():
    module = (ROOT / "tools/kaggle/gate.py").read_text(encoding="utf-8")
    assert module.count("EXTRA_SALTS = 0 ") == 1
    lines = [l for l in module.splitlines() if l.startswith(("SALTS =", "SALTS +=", "EXTRA_SALTS ="))]
    assert len(lines) == 3
    for extra, n in ((0, 2), (6, 8)):
        ns = {}
        exec("\n".join(lines).replace("EXTRA_SALTS = 0 ", f"EXTRA_SALTS = {extra} "), ns)
        assert len(ns["SALTS"]) == len(set(ns["SALTS"])) == n
        assert ns["SALTS"][:2] == ["", "involute-gate-2026-11-23-second-salt"]


def test_portfolio_rebuild_sets_the_gates_extra_salts():
    src = (ROOT / "tools/kaggle/portfolio_rebuild.py").read_text(encoding="utf-8")
    assert src.count("GATE_EXTRA_SALTS = 0 ") == 1
    assert 'gate.replace("EXTRA_SALTS = 0 ", f"EXTRA_SALTS = {int(GATE_EXTRA_SALTS)} ", 1)' in src


def test_dqi_compare_carries_the_profile_unchanged():
    import ast
    tool = "tools/dqi_profile.py"
    run = subprocess.run([sys.executable, "tools/kaggle/embed.py", "tools/kaggle/dqi_compare.py", tool],
                         capture_output=True, text=True, check=True, cwd=ROOT).stdout
    assert "@@" not in run
    held = {node.targets[0].id: node.value.value for node in ast.parse(run).body
            if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id in ("PROFILE_SRC", "PROFILE_SHA")}
    module = (ROOT / tool).read_text(encoding="utf-8")
    assert held["PROFILE_SRC"] == module
    assert held["PROFILE_SHA"] == hashlib.sha256(module.encode()).hexdigest()
