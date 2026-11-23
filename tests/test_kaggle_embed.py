"""tools/kaggle/embed.py puts a module into a Kaggle script unchanged."""
import hashlib
import subprocess
import sys
import types
from pathlib import Path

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
