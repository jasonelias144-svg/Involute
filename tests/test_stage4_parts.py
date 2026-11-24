"""Tests for tools/stage4_parts.py on a small made-up call record (written by Claude)."""
import importlib.util
import json
import pathlib

import pytest

spec = importlib.util.spec_from_file_location(
    "stage4_parts", pathlib.Path(__file__).resolve().parents[1] / "tools" / "stage4_parts.py")
S4 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S4)


class Record:
    """Builds call records the way the trace writes them, with a running Toffoli count."""

    def __init__(self):
        self.calls, self.t, self.seq, self.stack = [], 0, 0, []

    def call(self, name, file="x.py", label=None, toffoli=0, children=()):
        s = self.seq
        self.seq += 1
        c = dict(s=s, d=len(self.stack), n=name, f=file, l=1, p=self.stack[-1] if self.stack else -1,
                 q=840, qx=840, a={"label": label} if label is not None else {}, c={}, te=self.t, hmr=0)
        self.calls.append(c)
        self.stack.append(s)
        self.t += toffoli          # work of the function itself, before its children
        for child in children:
            child(self)
        self.stack.pop()
        c["tx"] = self.t
        c["toff"] = c["tx"] - c["te"]
        return c


def untagged(toffoli):
    """Gates the caller emits between its tagged children (no record of their own)."""
    def emit(r):
        r.t += toffoli
    return emit


def stage(lab):
    return lambda r: r.call("main.<locals>.stage", label=lab)


def fn(name, toffoli=0, children=(), file="x.py"):
    return lambda r: r.call(name, file=file, toffoli=toffoli, children=children)


def build(tmp_path, untagged_group_work=0):
    groups = []
    for g, slot in enumerate((3, 5, 7)):
        queries = [fn("pair_query", 10) for _ in range(slot - 3)]
        gap = [untagged(untagged_group_work)] if g == 2 else []
        groups += queries + [fn("prefix", 7)] + gap + [stage({"stage": "packet", "slot": slot + 1,
                                                             "late": slot >= 5})]
    extraction = fn("make.<locals>.extraction_prefix", children=[fn("first3_prefix", 5)] + groups)
    synthesis = []
    for node, degree in ((1, 3), (0, 4)):
        synthesis += [fn("synthesis_prefix", 20 * degree),
                      stage({"stage": "repeated_outer_synthesis_prefix", "node": node, "degree": degree})]
    key_f = fn("install.<locals>.prefix", children=[
        fn("emit_prefix", file="reopen_partial_repeated_key.py",
           children=[extraction, fn("local", 3)] + synthesis)])
    key_u = fn("emit_closing", file="reopen_full_repeated_key.py", children=[
        fn("emit_closing", file="reopen_partial_repeated_key.py",
           children=[fn("extraction_closing", 90), fn("synthesis_closing", 50), fn("synthesis_closing", 60)])])
    top = [fn("open_gauge"), stage("hybrid_adaptive_mask_gauge"), key_f, fn("outer_prefix", 40),
           fn("finish_prefix", 2), stage("hybrid_finish_prefix"), fn("scan", 30), fn("finish_closing", 4),
           fn("outer_closing", 44), fn("clean_boundary"), key_u, fn("close_gauge")]
    r = Record()
    r.call("emit", file="build_hybrid.py", children=top)
    path = tmp_path / "calls.jsonl"
    path.write_text("".join(json.dumps(c) + "\n" for c in r.calls))
    return path


def test_parts_sum_and_groups(tmp_path):
    out = S4.parts(str(build(tmp_path)))
    assert out["total_toffoli"] == sum(r["toffoli"] for r in out["top"])
    kf = out["key_forward"]
    assert [g["slot"] for g in out["groups"]] == [3, 5, 7]
    assert [g["pair_queries"] for g in out["groups"]] == [0, 2, 4]
    assert [g["rest"] for g in out["groups"]] == [7, 7, 7]
    assert kf["groups"] + kf["first3"] == kf["extraction"]
    assert kf["synthesis"] == 140 and kf["between_extraction_and_synthesis"] == 3
    assert out["key_undone_by_function"]["synthesis_closing"] == {"calls": 2, "toffoli": 110}
    assert out["undone_over_forward"]["converter"] == pytest.approx(44 / 40, abs=1e-4)
    assert out["parts"]["key equation"]["toffoli"] == kf["total"] + 200


def test_untagged_work_inside_a_group_is_counted(tmp_path):
    # Work the tags miss still falls between the group's marks.
    out = S4.parts(str(build(tmp_path, untagged_group_work=5)))
    assert [g["rest"] for g in out["groups"]] == [7, 7, 12]


def test_top_level_must_have_ten_pieces(tmp_path):
    path = build(tmp_path)
    calls = [json.loads(x) for x in path.read_text().splitlines()]
    calls = [c for c in calls if c["n"] != "close_gauge"]
    path.write_text("".join(json.dumps(c) + "\n" for c in calls))
    with pytest.raises(AssertionError):
        S4.parts(str(path))
