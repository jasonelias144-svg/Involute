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
        groups += queries + [fn("prefix", 7, file="reciprocal_k24_packet.py")] + gap + [stage({"stage": "packet", "slot": slot + 1,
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
           children=[fn("extraction_closing", 90), fn("synthesis_closing", 50), fn("synthesis_closing", 60),
                     fn("make.<locals>.endpoint_queries_70b5", 9)])])
    core_f = fn("emit", 38, file="transpose14_core.py", children=[fn("xor_product", 2)])
    core_u = fn("emit", 44, file="transpose14_core.py")
    top = [fn("open_gauge"), stage("hybrid_adaptive_mask_gauge"), key_f, fn("emit_outer_prefix", children=[core_f]),
           fn("emit_finish_prefix", 2), stage("hybrid_finish_prefix"), fn("install.<locals>.emit", 30),
           fn("emit_finish_closing", 4), fn("outer_closing", children=[core_u]), fn("clean_boundary"), key_u,
           fn("close_gauge")]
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
    assert kf["between_tagged"] == [{"function": "local", "file": "x.py", "toffoli": 3}]
    assert out["key_undone_by_function"]["synthesis_closing"] == {"calls": 2, "toffoli": 110}
    pieces = out["pieces"]
    assert pieces["pair_queries"]["calls"] == 6 and pieces["packets"] == {"calls": 3, "toffoli": [7]}
    assert pieces["converter_core"]["by_work"] == {"converter, forward": 40, "converter, undone": 44}
    assert pieces["field_products"] == {"cost_counts": {"2": 1}, "in_parts": ["converter, forward"]}
    assert pieces["endpoint_queries_undone"] == [9]
    assert out["undone_over_forward"]["converter"] == pytest.approx(44 / 40, abs=1e-4)
    assert out["parts"]["key equation"]["toffoli"] == kf["total"] + 209


def test_untagged_work_inside_a_group_is_counted(tmp_path):
    # Work the tags miss still falls between the group's marks, and is listed.
    out = S4.parts(str(build(tmp_path, untagged_group_work=5)))
    assert [g["rest"] for g in out["groups"]] == [7, 7, 12]
    assert out["key_forward"]["extraction_untagged"] == [{"toffoli": 5, "before": "(the end)"}]


def test_a_reordered_top_level_is_caught(tmp_path):
    path = build(tmp_path)
    calls = [json.loads(x) for x in path.read_text().splitlines()]
    names = {c["n"] for c in calls if c["d"] == 1}
    assert "emit_finish_prefix" in names and "install.<locals>.emit" in names
    for c in calls:     # swap the names of the finish's forward and the scan
        if c["d"] == 1 and c["n"] in ("emit_finish_prefix", "install.<locals>.emit"):
            c["n"] = "install.<locals>.emit" if c["n"] == "emit_finish_prefix" else "emit_finish_prefix"
    path.write_text("".join(json.dumps(c) + "\n" for c in calls))
    with pytest.raises(AssertionError):
        S4.parts(str(path))


def test_reduce_keeps_what_parts_needs(tmp_path):
    path = build(tmp_path)
    calls = [json.loads(x) for x in path.read_text().splitlines()]
    run = tmp_path / "run"
    run.mkdir()
    tags = []
    for c in calls:
        tags.append([2 * c["s"], "@e:%d" % c["s"], c["te"], 0, 0])
        tags.append([2 * c["s"] + 1, "@x:%d" % c["s"], c["tx"], 0, 0])
    (run / "profile.json").write_text(json.dumps({"tags": tags}))
    measured = [{k: v for k, v in c.items() if k not in ("te", "tx")} for c in calls]
    measured.append(dict(measured[-1], s=10 ** 6, d=3, n="helper", toff=0))   # dropped: deep, no gates
    tags += [[0, "@e:%d" % 10 ** 6, 0, 0, 0], [0, "@x:%d" % 10 ** 6, 0, 0, 0]]
    (run / "profile.json").write_text(json.dumps({"tags": tags}))
    (run / "calls_measured.jsonl").write_text("".join(json.dumps(c) + "\n" for c in measured))
    kept = S4.reduce(str(run), str(tmp_path / "reduced.jsonl"))
    assert kept == len([c for c in calls if c["d"] <= 1 or c["toff"] or S4.label(c) is not None])
    assert S4.parts(str(tmp_path / "reduced.jsonl")) == S4.parts(str(path))


def test_qubits_are_placed_in_their_pieces(tmp_path):
    np = pytest.importorskip("numpy")
    path = build(tmp_path)
    calls = [json.loads(x) for x in path.read_text().splitlines()]
    top = [c for c in calls if c["d"] == 1 and not S4.is_stage(c)]
    tags = []
    for i, c in enumerate(top):
        tags += [[100 * i, "@e:%d" % c["s"], 0, 0, 0], [100 * i + 50, "@x:%d" % c["s"], 0, 0, 0]]
    first = np.full(1024, -1)
    last = np.full(1024, -1)
    first[840:890], last[840:890] = 110, 820     # inside the key equation forward and undone
    np.savez(tmp_path / "profile.npz", first=first, last=last)
    lines = {str(q): "X q%d" % q for q in range(840, 890)}
    (tmp_path / "profile.json").write_text(json.dumps({"tags": tags, "first_line": lines, "last_line": lines}))
    q = S4.qubits(str(tmp_path), top)
    assert q["840"] == {"first": 110, "first_in": "key equation, forward", "first_op": "X",
                        "last": 820, "last_in": "key equation, undone", "last_op": "X"}


def test_top_level_must_have_ten_pieces(tmp_path):
    path = build(tmp_path)
    calls = [json.loads(x) for x in path.read_text().splitlines()]
    calls = [c for c in calls if c["n"] != "close_gauge"]
    path.write_text("".join(json.dumps(c) + "\n" for c in calls))
    with pytest.raises(AssertionError):
        S4.parts(str(path))
