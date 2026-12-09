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


CONVERTER = C.load(ROOT / "evidence" / "runs" / "census2-converter-calls.jsonl")


def test_the_converter_forward_runs_first_inside_the_prefix():
    # Part 1 had the two calls the wrong way round; this pins which is which.
    by, _ = C.tree(CONVERTER)
    conv = C.converter(CONVERTER)
    fwd, undo = by[conv["forward"]["s"]], by[conv["undone"]["s"]]
    assert fwd["s"] < undo["s"] and fwd["toff"] == 51747 and undo["toff"] == 52633

    def outer(r):
        while by[r["p"]]["d"] > 0:
            r = by[r["p"]]
        return C.short(r["n"])
    assert "prefix" in outer(fwd) and "closing" in outer(undo)


def test_the_converter_by_level():
    conv = C.converter(CONVERTER)
    assert [l["own"] for l in conv["forward"]["levels"]] == [14084, 12259, 10279, 2976, 2700, 2424, 2148,
                                                             1848, 3029]
    assert [l["own"] for l in conv["undone"]["levels"]] == [14257, 12427, 10447, 3032, 2756, 2480, 2204,
                                                            1904, 3126]
    for side in conv.values():
        assert sum(l["own"] for l in side["levels"]) == side["total"]
        own = [l["own"] for l in side["levels"]]
        assert [own[i] - own[i + 1] for i in range(3, 6)] == [276, 276, 276]   # levels 3 to 6, one class
        assert sum(side["top_level_parts"].values()) == own[0]


def test_converter_levels_on_a_made_up_tree():
    rows = [dict(s=0, d=0, p=-1, n="emit", f="a.py", toff=20, hmr=0, a={}),
            dict(s=1, d=1, p=0, n="x.frame_d56e", f="a.py", toff=20, hmr=3, a={"closing": False}),
            dict(s=2, d=2, p=1, n="part", f="a.py", toff=5, hmr=0, a={}),
            dict(s=3, d=2, p=1, n="wrap", f="a.py", toff=15, hmr=2, a={}),
            dict(s=4, d=3, p=3, n="x.frame_d56e", f="a.py", toff=12, hmr=1, a={"closing": False})]
    conv = C.converter(rows)["forward"]
    assert [l["own"] for l in conv["levels"]] == [8, 12]
    assert conv["top_level_parts"] == {"part": 5}         # wrap's own 3 Toffolis are not a tagged call


def test_every_converter_level_divides_into_parts_that_shrink_by_a_constant():
    conv = C.converter(CONVERTER)
    for side in conv.values():
        levels = side["levels"]
        for lv in levels:
            assert sum(lv["parts"].values()) == lv["own"]              # fully divided

        def step(name, idx):
            steps = {levels[i]["parts"][name] - levels[i + 1]["parts"][name] for i in idx}
            assert len(steps) == 1, name                                # one class: the same step each level
            return steps.pop()
        # levels 0 to 2; 42 is one GF(2^12) product
        assert {n: step(n, (0, 1)) for n in ("emit_wth_70b6", "emit_wfr_70b6", "_split_step2_eval_products",
                                             "source", "undo_source")} == {
            "emit_wth_70b6": 12 * 42, "emit_wfr_70b6": 12 * 42, "_split_step2_eval_products": 6 * 42,
            "source": 324, "undo_source": 324}                          # 324 is not whole products
        # levels 3 to 6
        assert {n: step(n, (3, 4, 5)) for n in ("upper", "lower", "source_forward", "source_reverse")} == {
            "upper": 2 * 42, "lower": 2 * 42, "source_forward": 42, "source_reverse": 42}


def test_the_profile_by_part_reproduces_the_kept_table():
    import json
    profile = json.loads((ROOT / "evidence" / "runs" / "census2-v5-profile.json").read_text())
    assert C.profile_by_part(profile["samples"]) == profile["by_part"]
    parts = {p["call"]: p for p in C.profile_by_part(profile["samples"])}
    assert parts[302266]["value"] == [24, 35.8, 49] and parts[302266]["share_touched_49_or_50"] == 9.7


def test_the_profile_by_part_on_made_up_samples():
    samples = [[5, 0, 0, [0, 1]], [10, 30, 49, [0, 2, 3]], [15, 40, 50, [0, 2]], [20, 20, 30, [0, 2, 4]]]
    assert C.profile_by_part(samples) == [
        dict(call=1, samples=1, value=[0, 0.0, 0], touched=[0, 0.0, 0], share_touched_49_or_50=0.0),
        dict(call=2, samples=3, value=[20, 30.0, 40], touched=[30, 43.0, 50], share_touched_49_or_50=66.7),
    ]


def _children(rows, parent):
    return [r for r in rows if r["p"] == parent["s"]]


def test_the_finish_divides_down_as_docs_analysis_dqi_finish_says():
    by_name = {r["n"].split(".")[-1]: r for r in ROWS if r["d"] == 1}
    forward, undo = by_name["emit_finish_prefix_d61a"], by_name["emit_finish_closing_keep_inverse_d61a"]
    assert (forward["toff"], undo["toff"], undo["toff"] - forward["toff"]) == (1752, 5725, 3973)
    f = _children(ROWS, forward)
    slots = [r for r in f if r["n"] == "emit_prefix"]
    assert [r["toff"] for r in slots] == [99] * 16
    assert sorted(r["toff"] for r in f if r not in slots) == [42, 126]
    (inner,) = _children(ROWS, undo)
    u = _children(ROWS, inner)
    closings = [r for r in u if r["n"].endswith("make_coupled_closing.<locals>.closing")]
    assert [r["toff"] for r in closings] == [338] * 16
    assert sorted(r["toff"] for r in u if r not in closings) == [42] * 6 + [65]


def test_the_in_place_division_runs_41_times():
    by_s = {r["s"]: r for r in ROWS}
    calls = [r for r in ROWS if r["n"].endswith("make_coupled_closing.<locals>.closing")]
    assert {r["toff"] for r in calls} == {338} and len(calls) == 41
    files = sorted(by_s[r["p"]]["f"] for r in calls)
    assert files.count("fused_crt_synthesis.py") == 25 and files.count("design61_outer_finish_seam_upgrade.py") == 16


def test_the_free_stretch_lies_mostly_in_the_scans_last_call():
    import collections
    import json
    profile = json.loads((ROOT / "evidence" / "runs" / "census2-v5-profile.json").read_text())
    inside = collections.Counter(tuple(s[3][1:3]) for s in profile["samples"] if 80_165_000 <= s[0] <= 82_210_000)
    assert inside[(302266, 393181)] == 380 and inside[(407380, 407381)] == 14
    undo = [s[0] for s in profile["samples"] if len(s[3]) > 1 and s[3][1] == 407380]
    assert (min(undo), max(undo)) == (82_145_000, 82_810_000)


def test_the_free_stretch_holds_no_toffolis_after_the_scans_main_call():
    by_name = {r["n"].split(".")[-1]: r for r in ROWS if r["d"] == 1}
    scan, undo = by_name["emit"], by_name["emit_finish_closing_keep_inverse_d61a"]
    (main,) = [r for r in ROWS if r["p"] == scan["s"] and r["n"].endswith("emit_scan")]
    assert main["tx"] == scan["tx"] and scan["instr"] - main["instr"] > 1_900_000   # the tail: no Toffolis
    assert undo["te"] == scan["tx"]                                                  # nothing between
    (inner,) = [r for r in ROWS if r["p"] == undo["s"]]
    first = min((r for r in ROWS if r["p"] == inner["s"]), key=lambda r: r["at"])
    assert first["te"] == undo["te"]                                                 # the opening map: none


def test_the_25_other_divisions_sit_in_the_key_equations_undo():
    by_s = {r["s"]: r for r in ROWS}

    def top(r):
        while r["d"] > 1:
            r = by_s[r["p"]]
        return r["n"].split(".")[-1]
    calls = [r for r in ROWS if r["n"].endswith("make_coupled_closing.<locals>.closing")]
    assert sorted(top(r) for r in calls) == ["emit_closing"] * 25 + ["emit_finish_closing_keep_inverse_d61a"] * 16


def test_the_free_stretches_of_section_7a():
    import json
    samples = json.loads((ROOT / "evidence" / "runs" / "census2-v5-profile.json").read_text())["samples"]
    decoder = (59_775_000, 100_690_000)              # the key equation's start to its undo's end
    runs = C.stretches(samples, 35, *decoder)
    assert runs[0] == [80_165_000, 82_210_000, 410, 33]      # at least 17 free at every sample
    assert runs[1][1] - runs[1][0] == 350_000                 # the next longest, at the same threshold
    assert C.stretches(samples, 30, *decoder)[0][1] - C.stretches(samples, 30, *decoder)[0][0] == 350_000


def test_the_version_4_shares_of_section_7():
    import json
    samples = json.loads((ROOT / "evidence" / "runs" / "census2-occupancy-profile.json").read_text())["samples"]
    key_forward, conv_forward, scan, conv_undo, key_undo = 250062, 252451, 302266, 419455, 420765
    assert [C.share_between(samples, c, 45, 50) for c in (key_forward, key_undo, scan)] == [59.5, 37.3, 0.0]
    assert [C.share_between(samples, c, 30, 40) for c in (conv_forward, conv_undo)] == [34.9, 33.5]
    assert [C.share_between(samples, c, 24, 24) for c in (conv_forward, conv_undo)] == [44.4, 49.6]


def test_stretches_on_made_up_samples():
    samples = [[i * 10, 0, t, [0, 1]] for i, t in enumerate([40, 30, 31, 45, 20, 20, 20, 50])]
    assert C.stretches(samples, 31) == [[40, 60, 3, 20], [10, 20, 2, 31]]


def test_version_6_bounds_the_temporaries_over_every_ccx():
    import json
    run = json.loads((ROOT / "evidence" / "runs" / "census2-v6.json").read_text())
    r = run["configurations"]["whole emit, shots"]["result"]
    assert r["good_lanes"] == r["second_pass_good_lanes"] == 256
    placed = sum(k["toffoli"] for k in r["by_kind"].values())
    assert placed + r["open_toffoli"] + r["unseen"]["toffoli"] == 353_337        # 343,017 CCX + 10,320 CSWAPs
    assert (r["after_last_use_any"], r["unseen"]["toffoli"], r["unseen"]["hidden"], r["bound"]) == (32, 1660, 0, 1692)
    assert r["open_by_region"] == {"syndromes": {"lifetimes": 840, "toffoli": 4978}, "work": {"lifetimes": 0, "toffoli": 0}}
    assert r["peak"]["value"]["qubits"] == 50 and r["peak"]["value_all"]["qubits"] == 890


def test_version_7_bounds_the_temporaries_with_each_cswap_one_gate():
    import json
    run = json.loads((ROOT / "evidence" / "runs" / "census2-v7.json").read_text())
    for label, parts in (("whole emit, shots", (80, 1660, 2, 0, 1742)), ("whole emit, uniform", (73, 23533, 2, 0, 23608))):
        r = run["configurations"][label]["result"]
        assert r["good_lanes"] == r["second_pass_good_lanes"] == 256
        u = r["unseen"]
        placed = sum(k["toffoli"] for k in r["by_kind"].values())
        # every CSWAP's Toffoli sits in two lifetimes, so it is placed twice
        assert u["cswap_in_two"] == 10_320
        assert placed + r["open_toffoli"] + u["toffoli"] - u["cswap_in_two"] == 353_337
        assert (r["after_last_use_any"], u["toffoli"], u["hidden"], r["open_work_after_last_use"], r["bound"]) == parts
        assert r["open_by_region"] == {"syndromes": {"lifetimes": 840, "toffoli": 4978}, "work": {"lifetimes": 0, "toffoli": 0}}
    r = run["configurations"]["whole emit, shots"]["result"]
    assert [c[2] for c in r["unseen"]["hidden_calls"]] == ["toggle_zero", "toggle_zero"]
    assert r["peak"]["value"]["qubits"] == 50 and r["peak"]["value_all"]["qubits"] == 890


def test_version_7_unplaced_toffolis_by_part():
    import bisect, json
    runs = ROOT / "evidence" / "runs"
    r = json.loads((runs / "census2-v7.json").read_text())["configurations"]["whole emit, shots"]["result"]
    parts = [p["call"] for p in json.loads((runs / "census2-v7-profile.json").read_text())["by_part"]]
    by = {}
    for call, n, _ in r["unseen"]["calls"]:
        part = parts[bisect.bisect_right(parts, call) - 1]
        by[part] = by.get(part, 0) + n
    # the key equation forward, the scan, the converter undone, the key equation undone
    assert by == {250062: 2, 302266: 813, 419455: 519, 420765: 99}
    assert r["unseen"]["toffoli"] - r["unseen"]["calls_listed"] == 227          # in calls beyond the 200 listed


def test_version_7_profile_matches_version_5_at_every_sample():
    import json
    runs = ROOT / "evidence" / "runs"
    v5 = json.loads((runs / "census2-v5-profile.json").read_text())
    v7 = json.loads((runs / "census2-v7-profile.json").read_text())
    assert v5["samples"] == v7["samples"] and v5["by_part"] == v7["by_part"]


def test_version_6_profile_matches_version_5_but_one_sample():
    import json
    runs = ROOT / "evidence" / "runs"
    v5 = json.loads((runs / "census2-v5-profile.json").read_text())
    v6 = json.loads((runs / "census2-v6-profile.json").read_text())
    differ = [(a[0], a[2], b[2]) for a, b in zip(v5["samples"], v6["samples"]) if a[:3] != b[:3]]
    assert len(v5["samples"]) == len(v6["samples"]) == 21136 and differ == [(92_175_000, 38, 39)]
    assert v5["by_part"] == v6["by_part"]
