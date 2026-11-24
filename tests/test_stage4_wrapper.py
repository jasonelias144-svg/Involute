"""Tests for the call-tagging wrapper inside tools/kaggle/stage4_trace.py (written by Claude).

The wrapper's text is taken out of the Kaggle script as it ran and run here on a
small made-up generator with a made-up builder. Python 3.12 and later use
sys.monitoring; older ones use sys.setprofile; the test runs whichever this
Python has.
"""
import json
import os
import pathlib
import subprocess
import sys
import textwrap

ROOT = pathlib.Path(__file__).resolve().parents[1]


def wrapper_text():
    script = (ROOT / "tools" / "kaggle" / "stage4_trace.py").read_text()
    start = script.index("WRAP.write_text(r'''") + len("WRAP.write_text(r'''")
    return script[start:script.index("''')", start)]


BUILDER = '''
class CircuitBuilder:
    def __init__(self):
        self.ops, self.n = [], 840
    @property
    def num_allocated_qubits(self):
        return self.n
    def info_tag(self, text):
        self.ops.append('INFO_TAG "%s"' % text)
    def ccx(self, a, b, c):
        self.ops.append("CCX q%d q%d q%d" % (a, b, c))
'''

KEY = '''
from contextlib import contextmanager

@contextmanager
def binding():                      # a generator: never followed
    yield

def pair_query(b, old, slot):
    for _ in range(old + 1):
        b.ccx(old, slot, 840)

def extraction_prefix(b, stage):
    for group in range(3):
        slot = 3 + 2 * group
        for old in range(slot):
            pair_query(b, old, slot)
        stage(dict(stage="group", slot=slot + 1))

def emit_prefix(b, stage):
    with binding():
        b.n = 864
        extraction_prefix(b, stage)
    return {}
'''

EMIT = '''
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fake_builder import CircuitBuilder
import keymod

class Full:
    @staticmethod
    def emit(builder, syndromes, masks, P, Key, stage):
        for i in range(30):
            helper(builder, i)
        stage("hybrid_adaptive_mask_gauge")
        Key.emit_prefix(builder, stage)
        try:
            fails(builder)
        except ValueError:
            pass
        builder.n = 840
        return {}

def helper(b, i):
    b.ccx(i, i + 1, i + 2)

def fails(b):
    b.ccx(3, 4, 5)
    raise ValueError("on purpose")

def main():
    b = CircuitBuilder()
    def stage(label):
        if isinstance(label, str):
            print(json.dumps(dict(stage=label, live_Q=b.n)), flush=True)
    b.ccx(0, 1, 2)                  # before the full emit: no tags
    Full.emit(b, [], [], None, keymod, stage)
    open(os.environ["FAKE_OUT"], "w").write("\\n".join(b.ops) + "\\n")

main()
'''


def run(tmp_path):
    gen, lib = tmp_path / "gen", tmp_path / "lib"
    gen.mkdir()
    lib.mkdir()
    (gen / "fake_emit.py").write_text(EMIT)
    (gen / "keymod.py").write_text(KEY)
    (lib / "fake_builder.py").write_text(textwrap.dedent(BUILDER))
    # The builder is not the generator's code: put it outside the traced tree.
    (gen / "fake_builder.py").symlink_to(lib / "fake_builder.py")
    wrap = tmp_path / "call_tags.py"
    wrap.write_text(wrapper_text())
    env = dict(os.environ, FAKE_OUT=str(tmp_path / "out.txt"), STAGE_EVENTS=str(tmp_path / "stages.jsonl"),
               CALL_EVENTS=str(tmp_path / "calls.jsonl"), TRACE_ROOTS=json.dumps([str(gen) + "/"]),
               TRACE_DEPTH="1", TRACE_DEEP_NAMES=json.dumps(["pair_query", "stage"]), TRACE_DEEP_DEPTH="8",
               TRACE_PER_CODE="20")
    r = subprocess.run([sys.executable, "-B", str(wrap), str(gen / "fake_emit.py")], env=env,
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    lines = (tmp_path / "calls.jsonl").read_text().splitlines()
    return json.loads(lines[0])["meta"], [json.loads(x) for x in lines[1:]], (tmp_path / "out.txt").read_text()


def test_wrapper_tags_balance_and_measure(tmp_path):
    meta, calls, out = run(tmp_path)
    assert meta["done"] and meta["mismatch"] == 0 and not meta["errors"] and not meta["capped"]
    assert meta["mode"] == ("sys.monitoring" if sys.version_info >= (3, 12) else "setprofile")
    names = [c["n"] for c in calls]
    assert names[0] == "Full.emit" and calls[0]["d"] == 0
    # The 30 helper calls: 20 tagged, the other 10 counted against the cap.
    assert names.count("helper") == 20 and list(meta["code_capped"].values()) == [10]
    # Deep names are followed below the depth limit; the generator is not.
    assert names.count("pair_query") == 3 + 5 + 7 and "binding" not in names
    # The function that raised is closed.
    assert "fails" in names
    # Every tag opens once and closes once, after it opens; nothing before the full emit.
    tags = [ln.split('"')[1] for ln in out.splitlines() if ln.startswith("INFO_TAG")]
    assert out.splitlines()[0] == "CCX q0 q1 q2"
    pos = {t: i for i, t in enumerate(tags)}
    assert len(pos) == len(tags)
    for c in calls:
        assert pos["@e:%d" % c["s"]] < pos["@x:%d" % c["s"]]
    # A call's gates lie between its tags: pair_query(old) emits old + 1 Toffolis.
    lines = out.splitlines()
    where = {ln.split('"')[1]: i for i, ln in enumerate(lines) if ln.startswith("INFO_TAG")}
    for c in calls:
        if c["n"] == "pair_query":
            body = lines[where["@e:%d" % c["s"]] + 1:where["@x:%d" % c["s"]]]
            assert len(body) == c["a"]["old"] + 1 and all(b.startswith("CCX") for b in body)
