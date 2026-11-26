"""Tests for tools/dqi_temporaries.py on small made-up circuits (written by Claude)."""
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("dqi_temporaries", ROOT / "tools" / "dqi_temporaries.py")
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)
T.SYNDROME_QUBITS = 4          # inputs q0..q3; work qubits from q4
T.NQ = 16


def run(tmp_path, body, slices=(1,), lanes=64):
    path = tmp_path / "c.kmx"
    path.write_text("\n".join(body) + "\n")
    first = T.simulate(str(path), list(slices), lanes, 7)
    rows = []
    T.simulate(str(path), list(slices), lanes, 7, keep=first["good"], report=rows)
    return first, rows


def kinds(rows, qubit):
    return [(r[6], r[5]) for r in rows if r[0] == qubit]


def test_a_product_used_then_undone_by_a_toffoli_is_savable(tmp_path):
    first, rows = run(tmp_path, ['INFO_TAG "@e:1"', "CCX q0 q1 q4", "CZ q4 q3", "CCX q0 q1 q4", 'INFO_TAG "@x:1"'])
    assert first["good"] == (1 << 64) - 1
    assert kinds(rows, 4) == [("savable", 1)]


def test_a_control_changed_before_the_last_use_is_not(tmp_path):
    _, rows = run(tmp_path, ['INFO_TAG "@e:1"', "CCX q0 q1 q4", "CX q2 q0", "CZ q4 q3", "CX q2 q0",
                             "CCX q0 q1 q4", 'INFO_TAG "@x:1"'])
    assert kinds(rows, 4) == [("control changed", 1)]


def test_a_control_changed_after_the_last_use_is_still_savable(tmp_path):
    _, rows = run(tmp_path, ['INFO_TAG "@e:1"', "CCX q0 q1 q4", "CZ q4 q3", "CX q2 q0", "CX q2 q0",
                             "CCX q0 q1 q4", 'INFO_TAG "@x:1"'])
    assert kinds(rows, 4) == [("savable", 1)]


def test_a_measured_temporary_is_counted_as_measured(tmp_path):
    _, rows = run(tmp_path, ['INFO_TAG "@e:1"', "CCX q0 q1 q4", "CZ q4 q3", "HMR q4 b0", 'INFO_TAG "@x:1"'])
    assert kinds(rows, 4) == [("measured", 0)]


def test_a_swap_moves_the_lifetime(tmp_path):
    _, rows = run(tmp_path, ['INFO_TAG "@e:1"', "CCX q0 q1 q4", "SWAP q4 q5", "CZ q5 q3", "CCX q0 q1 q5",
                             'INFO_TAG "@x:1"'])
    assert kinds(rows, 5) == [("savable", 1)] and kinds(rows, 4) == []


def test_a_controlled_swap_disqualifies(tmp_path):
    _, rows = run(tmp_path, ['INFO_TAG "@e:1"', "CCX q0 q1 q4", "CSWAP q2 q4 q5", "CZ q3 q5",
                             "CSWAP q2 q4 q5", "CCX q0 q1 q4", 'INFO_TAG "@x:1"'])
    assert kinds(rows, 4) == [("imported", 1)]


def test_toffolis_just_before_a_measurement_are_found(tmp_path):
    _, rows = run(tmp_path, ['INFO_TAG "@e:1"', "CCX q0 q1 q4", "CZ q4 q3", "CCX q0 q2 q4", "HMR q4 b0",
                             'INFO_TAG "@x:1"'])
    assert kinds(rows, 4) == [("measured, savable before", 1)]


def test_a_skipped_stretch_counts_as_a_use_and_is_not_simulated(tmp_path):
    body = ['INFO_TAG "@e:1"', "CCX q0 q1 q4", 'INFO_TAG "@x:1"',
            "X q6",                                    # skipped: q6 would stay dirty
            'INFO_TAG "@e:2"', "CCX q0 q1 q4", 'INFO_TAG "@x:2"']
    first, rows = run(tmp_path, body, slices=(1, 2))
    assert first["good"] == (1 << 64) - 1
    assert kinds(rows, 4) == [("savable", 1)]


def test_lanes_left_dirty_are_dropped(tmp_path):
    # q4 = q0 AND q1 is never cleared: every lane where it is 1 fails the check.
    first, _ = run(tmp_path, ['INFO_TAG "@e:1"', "CCX q0 q1 q4", 'INFO_TAG "@x:1"'])
    assert 0 < bin(first["good"]).count("1") < 64


def test_summary_counts_savable_toffolis_by_place(tmp_path):
    _, rows = run(tmp_path, ['INFO_TAG "@e:1"', 'INFO_TAG "@e:9"', "CCX q0 q1 q4", "CZ q4 q3",
                             "CCX q0 q1 q4", 'INFO_TAG "@x:9"', 'INFO_TAG "@x:1"'])
    s = T.summarize(rows, {9: ("inner", "f.py")})
    assert s["savable"] == 1 and s["places"][0]["call"] == 9 and s["places"][0]["name"] == "inner"


def test_the_kaggle_run_embeds_the_tool_unchanged():
    run_script = (ROOT / "tools" / "kaggle" / "dqi_census_run.py").read_text()
    tool = (ROOT / "tools" / "dqi_temporaries.py").read_text()
    start = run_script.index("TEMPORARIES_SOURCE = r'''") + len("TEMPORARIES_SOURCE = r'''")
    assert run_script[start:run_script.index("'''", start)] == tool


def peaks(tmp_path, body, slices=(1,)):
    path = tmp_path / "c.kmx"
    path.write_text("\n".join(body) + "\n")
    first = T.simulate(str(path), list(slices), 64, 7)
    second = T.simulate(str(path), list(slices), 64, 7, keep=first["good"], report=[])
    return {k: v["qubits"] for k, v in second["peak"].items()}, second


def test_two_temporaries_one_after_the_other_need_one_qubit(tmp_path):
    p, s = peaks(tmp_path, ['INFO_TAG "@e:1"', "CCX q0 q1 q4", "CZ q4 q3", "CCX q0 q1 q4",
                            "CCX q0 q2 q5", "CZ q5 q3", "CCX q0 q2 q5", 'INFO_TAG "@x:1"'])
    assert p == {"value": 1, "touched": 1, "reset_only": 2}
    assert s["work_qubits_touched"] == 2 and s["highest_qubit"] == 5


def test_a_measurement_ends_a_use_for_every_measure(tmp_path):
    p, _ = peaks(tmp_path, ['INFO_TAG "@e:1"', "CCX q0 q1 q4", "CZ q4 q3", "HMR q4 b0",
                            "CCX q0 q2 q5", "CZ q5 q3", "HMR q5 b1", 'INFO_TAG "@x:1"'])
    assert p == {"value": 1, "touched": 1, "reset_only": 1}


def test_overlapping_temporaries_need_two(tmp_path):
    p, _ = peaks(tmp_path, ['INFO_TAG "@e:1"', "CCX q0 q1 q4", "CCX q0 q2 q5", "CZ q4 q5",
                            "HMR q4 b0", "HMR q5 b1", 'INFO_TAG "@x:1"'])
    assert p == {"value": 2, "touched": 2, "reset_only": 2}


def test_a_qubit_touched_but_zero_on_every_lane_stays_in_use(tmp_path):
    # q4 is written from q5, which is still zero: nothing changes on any lane, but a
    # rarely set flag would look the same, so "touched" keeps both in use (q4 until its
    # reset, q5 to the end) while q6 is in use too.
    p, _ = peaks(tmp_path, ['INFO_TAG "@e:1"', "CX q5 q4", "CCX q0 q1 q6", "CZ q6 q3", "CCX q0 q1 q6",
                            "R q4", 'INFO_TAG "@x:1"'])
    assert p == {"value": 1, "touched": 3, "reset_only": 3}


def test_the_peak_records_the_calls_running(tmp_path):
    _, s = peaks(tmp_path, ['INFO_TAG "@e:1"', 'INFO_TAG "@e:2"', "CCX q0 q1 q4", "CCX q0 q2 q5",
                            "HMR q4 b0", "HMR q5 b1", 'INFO_TAG "@x:2"', 'INFO_TAG "@x:1"'])
    assert s["peak"]["value"]["stack"] == [1, 2] and s["peak"]["value"]["at"] == 2


def test_samples_and_idle_qubits_at_the_peak(tmp_path):
    path = tmp_path / "c.kmx"
    path.write_text("\n".join(['INFO_TAG "@e:1"', "CCX q0 q1 q4", "CZ q0 q3", "CZ q1 q3", "CCX q0 q2 q5",
                               "HMR q4 b0", "HMR q5 b1", 'INFO_TAG "@x:1"']) + "\n")
    first = T.simulate(str(path), [1], 64, 7)
    second = T.simulate(str(path), [1], 64, 7, keep=first["good"], report=[], sample_every=2)
    # a sample is taken just before its instruction runs
    assert [(n, v, t) for n, v, t, _ in second["samples"]] == [(2, 1, 1), (4, 1, 1), (6, 1, 1)]
    assert second["peak"]["value"]["idle"] == [(4, 3), (5, 0)]    # q4 last touched at 1, the peak at 4
