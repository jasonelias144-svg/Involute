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
