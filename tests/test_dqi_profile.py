"""Tests for tools/dqi_profile.py, a circuit's profile along its instruction stream."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import dqi_profile as P  # noqa: E402

TEXT = """\
APPEND_TO_REGISTER q0 r
REGISTER r "syndrome"
X q0
CCX q0 q1 q2
HMR q2 b0
CCZ q0 q1 q3 if b0
PUSH_CONDITION if b0
CSWAP q0 q3 q4
CX q4 q1
POP_CONDITION
INFO_TAG "x"
R q3
CX q0 q1
"""


def test_counts_and_conditions():
    p = P.profile(TEXT.splitlines(), bins=2)
    assert p["instructions"] == 8
    assert p["toffoli_static"] == 1 and p["toffoli_conditioned_static"] == 2
    assert p["kinds"] == {"CCX": 1, "CCZ": 1, "CSWAP": 1, "CX": 2, "HMR": 1, "R": 1, "X": 1}
    assert sum(r["hmr"] for r in p["bins"]) == 1
    assert [r["instructions"] for r in p["bins"]] == [4, 4]


def test_bits_are_not_qubits_and_lifetimes():
    p = P.profile(TEXT.splitlines(), bins=1)
    assert p["qubits_used"] == 5                       # q0..q4; b0 is a classical bit
    assert p["first_last"]["2"] == [1, 2]               # CCX, then HMR
    assert p["first_last"]["3"] == [3, 6]               # CCZ ... R
    assert p["first_last"]["0"] == [0, 7]


def test_live_qubits_and_peak():
    p = P.profile(TEXT.splitlines(), bins=8)
    live = [r["live_max"] for r in p["bins"]]
    # lifetimes q0 [0, 7], q1 [1, 7], q2 [1, 2], q3 [3, 6], q4 [4, 5]
    assert live == [1, 3, 3, 3, 4, 4, 3, 2]
    assert p["peak_live"] == 4 and p["peak_live_at"] == 4


def test_unbalanced_blocks_are_refused():
    with pytest.raises(ValueError):
        P.profile(["PUSH_CONDITION if b0", "X q0"])
    with pytest.raises(ValueError):
        P.profile(["X q0", "POP_CONDITION"])


def _bins(spec):
    return {"bins": [{"toffoli": t, "toffoli_conditioned": c, "hmr": h, "instructions": 10} for t, c, h in spec]}


def test_phases_split_at_the_scan():
    spec = [(0, 0, 0)] * 3 + [(500, 0, 5)] * 4 + [(0, 900, 800)] * 3 + [(10, 0, 0)] + [(0, 700, 600)] + [(400, 50, 9)] * 5
    ph = P.phases(_bins(spec))
    assert ph["setup"]["bins"] == [0, 2] and ph["setup"]["toffoli"] == 0
    assert ph["forward"]["bins"] == [3, 6] and ph["forward"]["toffoli"] == 2000
    assert ph["scan"]["bins"] == [7, 11] and ph["scan"]["toffoli_conditioned"] == 3400   # a one-bin gap is bridged
    assert ph["backward"]["bins"] == [12, 16] and ph["backward"]["toffoli"] == 2000
    total = sum(sum(r[k] for k in ("toffoli", "toffoli_conditioned")) for r in _bins(spec)["bins"])
    assert sum(v["toffoli"] + v["toffoli_conditioned"] for v in ph.values()) == total


def test_phases_need_a_scan():
    with pytest.raises(ValueError):
        P.phases(_bins([(5, 0, 0)] * 10))


def test_heat_groups_by_register_and_by_tens():
    lines = TEXT.splitlines() + ["CCX q0 q12 q13", "HMR q12 b1"]
    h = P.heat(lines, P.profile(lines)["instructions"], bins=2)
    assert h["groups"][0] == "syndrome"            # q0 is in the register named "syndrome"
    t = [sum(r.get(g, 0) for r in h["toffoli"]) for g in h["groups"]]
    by = dict(zip(h["groups"], t))
    assert by["syndrome"] == 4                     # CCX, CCZ, CSWAP and the new CCX all touch q0
    assert by["work:0"] == 3                       # q1..q4 (not in a register): CCX, CCZ, CSWAP, each once
    assert by["work:10"] == 1                      # q12, q13: the new CCX, counted once
    assert sum(sum(r.values()) for r in h["hmr"]) == 2


def test_heat_checks_its_count_and_late_registers():
    lines = TEXT.splitlines()
    with pytest.raises(ValueError):
        P.heat(lines, 5)
    late = ["X q0", "APPEND_TO_REGISTER q0 r", "REGISTER r \"s\"", "CCX q0 q1 q2"]
    h = P.heat(late, 2, bins=1)
    assert h["registers_after_gates"] and h["toffoli"][0] == {"s": 1, "work:0": 1}


def test_reduce_heat_by_phase():
    heat = {"groups": ["S0", "work:840"], "registers_after_gates": False,
            "toffoli": [{"S0": 2, "work:840": 1}, {}, {"work:840": 3}, {"S0": 1}],
            "hmr": [{"work:840": 1}, {}, {"S0": 2}, {}]}
    report = {"decoders": {"d": {"heat": heat}}}
    phase_bins = {"d": {"forward": [0, 499], "backward": [500, 999]}}   # heat bin b covers profile bins 250b..250b+249
    r = P.reduce_heat(report, phase_bins)["decoders"]["d"]
    assert r["bins"][0] == {"toffoli_syndrome": 2, "toffoli_work": 1, "hmr_syndrome": 0, "hmr_work": 1, "registers_touched": 1}
    assert r["phases"]["forward"]["toffoli_work"] == 1 and r["phases"]["forward"]["heat_bins"] == [0, 1]
    assert r["phases"]["backward"]["toffoli_work"] == 3 and r["phases"]["backward"]["hmr_syndrome"] == 2
    assert r["named_groups"] == 1
