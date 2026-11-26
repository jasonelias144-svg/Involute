"""Tests for tools/dqi_census.py, on the stage-4 trace kept in evidence/ (written by Claude)."""
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("dqi_census", ROOT / "tools" / "dqi_census.py")
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)

ROWS = C.load(ROOT / "evidence" / "runs" / "stage4-dqi-calls.jsonl")


def test_every_toffoli_in_exactly_one_class():
    cls = C.classes(ROWS)
    assert sum(c["toffoli"] for c in cls) == 359597
    assert len(cls) == 106
    top = [(c["function"], c["per_call"], c["calls"]) for c in cls[:5]]
    assert top == [("frame_d56e", 52633, 1), ("frame_d56e", 51747, 1), ("point_cell", 11, 3769),
                   ("pair_query", 183, 210), ("pair_query", 173, 210)]


def test_classes_count_a_call_only_for_its_own_work():
    rows = [dict(s=0, d=0, p=-1, n="emit", f="a.py", toff=10),
            dict(s=1, d=1, p=0, n="outer", f="a.py", toff=10),
            dict(s=2, d=2, p=1, n="inner", f="a.py", toff=3),
            dict(s=3, d=2, p=1, n="inner", f="a.py", toff=3)]
    cls = {(c["function"], c["per_call"]): c["calls"] for c in C.classes(rows)}
    assert cls == {("outer", 4): 1, ("inner", 3): 2}


def test_key_equation_pieces():
    k = C.key_equation(ROWS)
    assert k["forward"]["total"] == 91348 and k["undone"]["total"] == 104440
    assert k["forward"]["pieces"] == {"pair queries": 37380, "extraction": 19568, "endpoint queries": 5418,
                                      "axis, seeds, local step": 982, "synthesis": 28000}
    assert k["undone"]["pieces"] == {"pair queries": 37380, "extraction": 24053, "endpoint queries": 5418,
                                     "axis, seeds, local step": 1383, "synthesis": 36206}
    for side in k.values():
        assert sum(side["pieces"].values()) == side["total"]


def test_forward_untagged_work_is_the_size_of_the_undos_endpoint_queries():
    k = C.key_equation(ROWS)
    assert k["forward"]["untagged_at_root"] == 5418 and k["undone"]["untagged_at_root"] == 0
    tagged = sorted(r["toff"] for r in ROWS if r["n"].endswith("endpoint_queries_70b5"))
    assert tagged == [2646, 2772]


def test_pair_query_connections_alternate_and_reach_the_bound():
    c = C.connections(ROWS)
    assert c["toffoli_by_kind"] == {"h = 0": [173], "h != 0": [183]}
    assert c["nonzero_h_values"] == 29
    groups = c["groups"]
    assert len(groups) == 28                                 # 14 groups, each way
    assert sorted({g["queries"] for g in groups}) == list(range(2, 29, 2))
    for g in groups:
        assert not g["adjacent_zeros"]                       # never two in a row
        assert g["zeros"] == g["most_possible"] == g["queries"] // 2
    for side in ("forward", "undone"):
        assert sum(g["zeros"] for g in groups if g["side"] == side) == 105
