"""Tests for the pair-query tools: the gate-text tensor reader, the flip walk, and the search loop's checker."""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools", "kaggle"))

import flip_tensor  # noqa: E402
import pairq_tensor  # noqa: E402
import qwen_search  # noqa: E402


def test_gate_text_reader_recovers_terms(tmp_path):
    # left q0 q1, right q2 q3, outputs q4 q5: one term (x0 + x1)(y1) -> both outputs, fanout conjugated
    text = "\n".join([
        'INFO_TAG "@e:7"',
        "CX q1 q0",            # parity x0 ^ x1 into q0
        "CX q4 q5",            # fanout from the pivot q4 to q5
        "CCX q0 q3 q4",
        "CX q4 q5",
        "CX q1 q0",
        'INFO_TAG "@x:7"',
    ]) + "\n"
    path = tmp_path / "cut.kmx"
    path.write_text(text)
    ops = pairq_tensor.read_ops(str(path), 7)
    L, R, T = pairq_tensor.registers(ops)
    assert (L, R, T) == ([0, 1], [3], [4, 5])
    terms, restored, clean = pairq_tensor.run(ops, L, R, T)
    assert restored and clean
    assert terms == [[0b11, 0b1, 0b11]]


def test_closed_form_field_is_quadratic_extension():
    M, irreducible = pairq_tensor.model(0)
    assert irreducible
    assert len(M) == 48 and len(M[0]) == 24


def test_flip_walk_reaches_gf8_minimum():
    t = qwen_search.Bilinear(3)
    terms = [(1 << i, 1 << j, t.fmul(1 << i, 1 << j)) for i in range(3) for j in range(3)]
    target = flip_tensor.tensor_of(terms, 3)
    w = flip_tensor.Walk(terms, random.Random(1))
    best = len(w)
    for _ in range(20000):
        if not w.flip():
            w.plus()
        if len(w) < best:
            best = len(w)
            assert flip_tensor.tensor_of([list(x) for x in w.terms.values()], 3) == target
        if best == 6:
            break
    assert best == 6


def test_search_checker_accepts_karatsuba_and_rejects_faults():
    task = qwen_search.Bilinear(2)
    good = qwen_search.Bilinear.render([(1, 1, 0b11), (2, 2, 0b01), (3, 3, 0b10)])
    bad = qwen_search.Bilinear.render([(1, 1, 0b11), (2, 2, 0b11), (3, 3, 0b10)])
    assert qwen_search.check(task, good)["ok"] and qwen_search.check(task, good)["score"] == 3
    assert not qwen_search.check(task, bad)["ok"]
    assert not qwen_search.check(task, "def terms():\n    while True: pass\n", timeout=2)["ok"]
