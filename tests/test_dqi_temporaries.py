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


def test_a_controlled_swap_is_one_gate_counted_in_both_lifetimes(tmp_path):
    # A CSWAP reads c, x and y, then writes x and y: its Toffoli is in both lifetimes.
    _, rows = run(tmp_path, ['INFO_TAG "@e:1"', "CCX q0 q1 q4", "CSWAP q2 q4 q5", "CZ q3 q5",
                             "CSWAP q2 q4 q5", "CCX q0 q1 q4", 'INFO_TAG "@x:1"'])
    assert kinds(rows, 4) == [("imported", 2)] and kinds(rows, 5) == [("imported", 1)]
    assert sum(r[4] for r in rows) == 6          # two CCX, and the two CSWAPs' Toffolis twice each


def bound(tmp_path, body, ns=8, nq=40, unseen=None):
    """(after_last_use_any, unplaced, hidden, open_work_after_last_use, swap_kept), on 64
    lanes, with inputs q0..q(ns-1). Their sum is the tool's bound."""
    old = T.SYNDROME_QUBITS, T.NQ
    T.SYNDROME_QUBITS, T.NQ = ns, nq
    try:
        path = tmp_path / "b.kmx"
        path.write_text("\n".join(['INFO_TAG "@e:1"'] + body + ['INFO_TAG "@x:1"']) + "\n")
        first = T.simulate(str(path), [1], 64, 7)
        rows = []
        second = T.simulate(str(path), [1], 64, 7, keep=first["good"], report=rows)
        assert first["good"] == (1 << 64) - 1
        u = second["unseen"]
        # every probe checks that each kept Toffoli and moved value is settled once or still open
        checks = T.self_check(u, second)
        assert all(checks.values()), checks
        if unseen is not None:
            unseen.update(u)
        return (T.summarize(rows)["after_last_use_any"], u["toffoli"], u["hidden"],
                second["open_work_after_last_use"], u["swap_kept"])
    finally:
        T.SYNDROME_QUBITS, T.NQ = old


# The independent re-review's probes (Involute #77): an uncomputation whose terms do not
# cancel, on a qubit zero on every lane, must still be counted when the qubit is reused.
LADDER = ["CCX q0 q1 q8", "CCX q8 q2 q9", "CCX q9 q3 q10", "CCX q10 q4 q11",
          "CCX q11 q5 q12", "CCX q12 q6 q13", "CCX q13 q7 q14"]
REUSE = ["CCX q0 q3 q12", "CZ q12 q7", "CCX q0 q3 q12", "CCX q1 q3 q13", "CZ q13 q7", "CCX q1 q3 q13"]


def test_undo_after_a_control_swapped_out_and_back_is_counted(tmp_path):
    body = LADDER + ["CZ q14 q7", "SWAP q5 q6", "SWAP q5 q6"] + LADDER[::-1] + REUSE
    # true count 9; version 13 counts one more, a rung whose only read sees no nonzero lane
    assert bound(tmp_path, body) == (8, 0, 2, 0, 0)


def test_undo_after_a_control_restored_by_two_cx_is_counted(tmp_path):
    body = LADDER + ["CZ q14 q7", "CX q0 q5", "CX q0 q5", "CX q0 q6", "CX q0 q6"] + LADDER[::-1] + REUSE
    # true count 9; version 13 counts one more, a rung whose only read sees no nonzero lane
    assert bound(tmp_path, body) == (8, 0, 2, 0, 0)


def test_undo_from_a_moved_control_is_counted(tmp_path):
    body = (LADDER[:5] + ["CZ q12 q7", "SWAP q5 q20", "CCX q11 q20 q12", "SWAP q5 q20"] + LADDER[:4][::-1]
            + ["CCX q0 q3 q12", "CZ q12 q7", "CCX q0 q3 q12"])
    # true count 6; version 13 counts one more, a read that sees no nonzero lane
    assert sum(bound(tmp_path, body)) == 7


def test_undo_under_a_condition_inverted_twice_is_counted(tmp_path):
    body = ["PUSH_CONDITION if b0", "CCX q0 q1 q8", "POP_CONDITION", "CZ q8 q3",
            "BIT_INVERT b0", "BIT_INVERT b0", "CCX q0 q1 q8 if b0", "CCX q0 q2 q8", "CZ q8 q3", "CCX q0 q2 q8"]
    assert sum(bound(tmp_path, body)) == 2             # true count 2


def test_no_hidden_toffolis_when_the_undo_cancels(tmp_path):
    body = LADDER + ["CZ q14 q7"] + LADDER[::-1] + ["CCX q0 q3 q12", "CZ q12 q7", "CCX q0 q3 q12"]
    assert bound(tmp_path, body) == (9, 0, 0, 0, 0)    # version 13: one more, a read that sees nothing


def test_an_undo_cswap_on_dead_temporaries_is_counted(tmp_path):
    body = ["CCX q0 q1 q8", "CSWAP q2 q8 q9", "CZ q8 q3", "CZ q9 q3", "CSWAP q2 q8 q9", "HMR q8 b0"]
    assert sum(bound(tmp_path, body)) == 2             # true count 1; the CSWAP is in two lifetimes


# The second re-review's probes (Involute #77 at 55acbdf).
N1_HEAD = LADDER[:4] + ["CCX q11 q5 q12"]               # q12 = q11 AND q5: zero on every lane
N1_TAIL = ["CCX q0 q3 q12", "CZ q12 q7", "CCX q0 q3 q12", "CZ q11 q7"] + LADDER[:4][::-1]


def test_a_never_used_value_undone_after_a_control_swapped_out_and_back_is_counted(tmp_path):
    # Its compute and undo (2), the reuse's undo (1), the ladder's undo (4): true count 7.
    assert sum(bound(tmp_path, N1_HEAD + ["CCX q11 q5 q12"] + N1_TAIL)) == 7     # the undo cancels
    assert bound(tmp_path, N1_HEAD + ["SWAP q5 q6", "SWAP q5 q6", "CCX q11 q5 q12"] + N1_TAIL) == (5, 0, 2, 0, 0)
    assert bound(tmp_path, N1_HEAD + ["CX q0 q5", "CX q0 q5", "CCX q11 q5 q12"] + N1_TAIL) == (5, 0, 2, 0, 0)


def test_a_never_used_value_then_another_zero_lane_value_is_counted(tmp_path):
    tail = ["CCX q11 q6 q12", "CZ q12 q7", "CCX q11 q6 q12", "CZ q11 q7"] + LADDER[:4][::-1]
    assert sum(bound(tmp_path, N1_HEAD + ["SWAP q5 q6", "SWAP q5 q6", "CCX q11 q5 q12"] + tail)) == 8   # true 7


def test_a_stale_undo_then_a_fresh_unused_value_is_counted(tmp_path):
    body = LADDER[:4] + ["CCX q11 q5 q12", "CZ q12 q7", "SWAP q5 q6", "SWAP q5 q6", "CCX q11 q5 q12",
                         "CCX q0 q3 q12", "CCX q0 q3 q12", "CZ q11 q7"] + LADDER[:4][::-1]
    u = {}
    assert bound(tmp_path, body, unseen=u) == (7, 0, 0, 0, 0)  # true count 7
    assert u["held_then_finished"] == 1                       # held aside, then counted at the clear


def test_a_stale_undo_at_the_end_is_counted_in_the_open_lifetime(tmp_path):
    body = LADDER[:4] + ["CCX q11 q5 q12", "CZ q12 q7", "SWAP q5 q6", "SWAP q5 q6", "CCX q11 q5 q12",
                         "CZ q11 q7"] + LADDER[:4][::-1]
    assert bound(tmp_path, body) == (4, 0, 0, 1, 0)            # true count 5


MOVE = ["CCX q0 q1 q8", "CSWAP q2 q8 q9", "CZ q8 q3", "CZ q9 q3", "CSWAP q2 q8 q9"]


def mirror(body):
    out = []
    for g in body:
        p = g.split()
        out.append(" ".join([p[0], p[1], p[3], p[2]] + p[4:]) if p[0] == "CSWAP" else g)
    return out


def test_the_bound_does_not_depend_on_the_order_of_the_swapped_pair(tmp_path):
    lost = ["CX q0 q17", "SWAP q0 q1", "SWAP q0 q1", "CX q0 q17"]      # q17 clear on the lanes only
    n4 = (LADDER[:5] + lost + ["CCX q0 q2 q16", "CSWAP q12 q16 q17", "CZ q16 q7", "CCX q0 q2 q16", "CZ q12 q7"]
          + LADDER[:5][::-1])
    for body, low in ((MOVE + ["CCX q0 q1 q8"], 2), (MOVE + ["HMR q8 b0"], 1), (n4, 6)):
        b = bound(tmp_path, body)
        assert b == bound(tmp_path, mirror(body)) and sum(b) >= low     # low: the true count


def test_two_moves_needing_opposite_lowerings_are_both_counted(tmp_path):
    # Any one lowering for every CSWAP misses one of the two undo CSWAPs: true count 4.
    other = ["CCX q4 q5 q10", "CSWAP q6 q11 q10", "CZ q10 q3", "CZ q11 q3", "CSWAP q6 q11 q10", "CCX q4 q5 q10"]
    u = {}
    assert sum(bound(tmp_path, MOVE + ["CCX q0 q1 q8"] + other, unseen=u)) == 6
    assert u["cswap_in_two"] == 4


# The third re-review's probes (Involute #77 at 3e0b2c0): a swap counted as a read of
# an operand it does not move discarded the Toffolis that uncompute that operand.
B3 = ["CCX q3 q4 q8", "CCX q5 q6 q8", "CCX q3 q5 q8"]


def test_an_undo_before_a_swap_that_does_not_move_it_is_kept(tmp_path):
    # x = a; CSWAP c x y; B on x; use x, y; B undone; CSWAP back; x = a undone. Before the
    # second CSWAP x is zero wherever c = 1, so the CSWAP does not read it: measuring x
    # out saves B's undo (3), and y too saves the CSWAP (true count 4).
    body = ["CX q0 q8", "CSWAP q2 q8 q9"] + B3 + ["CZ q8 q7", "CZ q9 q7"] + B3[::-1] + ["CSWAP q2 q8 q9", "CX q0 q8"]
    assert bound(tmp_path, body) == (2, 0, 0, 0, 3)              # 5 >= 4; the 3e0b2c0 tool gave 2
    b5 = B3 + ["CCX q4 q6 q8", "CCX q3 q6 q8"]
    body5 = ["CX q0 q8", "CSWAP q2 q8 q9"] + b5 + ["CZ q8 q7", "CZ q9 q7"] + b5[::-1] + ["CSWAP q2 q8 q9", "CX q0 q8"]
    assert sum(bound(tmp_path, body5)) == 7                       # true count 6
    assert sum(bound(tmp_path, ["CX q0 q8"] + B3 + ["CZ q8 q7"] + B3[::-1] + ["CX q0 q8"])) == 3   # no swap: 3


def test_a_kept_undo_is_split_by_what_follows_the_swap(tmp_path):
    u = {}
    body = ["CX q0 q8", "CSWAP q2 q8 q9"] + B3 + ["CZ q8 q7", "CZ q9 q7"] + B3[::-1] + ["CSWAP q2 q8 q9", "CX q0 q8"]
    bound(tmp_path, body, unseen=u)
    assert (u["swap_kept_then_used"], u["swap_kept_then_ended"]) == (0, 3)     # the lifetime ends: savable
    # The same undo, but x is read again after the swap: the kept Toffoli is followed by a real use.
    u = {}
    body = ["CX q0 q8", "CSWAP q2 q8 q9", "CCX q3 q4 q8", "CZ q8 q7", "CCX q3 q4 q8", "CSWAP q2 q8 q9",
            "CZ q8 q7", "CX q0 q8"]
    assert bound(tmp_path, body, unseen=u)[4] == 1
    assert (u["swap_kept_then_used"], u["swap_kept_then_ended"]) == (1, 0)


def test_a_kept_undo_before_a_swap_that_never_fired_is_labelled(tmp_path):
    # The control is a qubit zero on every lane (q12, the ladder's top rung), as a rare
    # zero-test flag is on the inputs simulated: the CSWAP never fires.
    ladder = LADDER[:5]
    body = (ladder + ["CX q0 q20", "CCX q3 q4 q20", "CZ q20 q7", "CCX q3 q4 q20", "CSWAP q12 q20 q21",
                      "CX q0 q20"] + ladder[::-1])
    u = {}
    assert bound(tmp_path, body, unseen=u)[4] == 1
    assert u["swap_kept_unfired"] == 1
    # Q1's reverse CSWAP fires (q2 is random) with x empty where it fires: kept, not "unfired".
    u = {}
    body = ["CX q0 q8", "CSWAP q2 q8 q9"] + B3 + ["CZ q8 q7", "CZ q9 q7"] + B3[::-1] + ["CSWAP q2 q8 q9", "CX q0 q8"]
    bound(tmp_path, body, unseen=u)
    assert u["swap_kept"] == 3 and u["swap_kept_unfired"] == 0


def test_a_kept_undo_before_an_unfired_swap_and_a_later_read_is_left_out_of_the_tight_bound(tmp_path):
    # The CSWAP's control (q12) is zero on every lane, and q20 is read again after it: the undo
    # before the swap is needed on every input simulated, so the tight bound leaves it out.
    ladder = LADDER[:5]
    body = (ladder + ["CX q0 q20", "CCX q3 q4 q20", "CZ q20 q7", "CCX q3 q4 q20", "CSWAP q12 q20 q21",
                      "CZ q20 q7", "CX q0 q20"] + ladder[::-1])
    u = {}
    parts = bound(tmp_path, body, unseen=u)
    assert parts[4] == 1 and u["swap_kept_unfired_then_used"] == 1
    assert sum(parts) - u["swap_kept_unfired_then_used"] == sum(parts) - 1     # the tight bound


def test_a_moved_value_is_followed_through_later_swaps(tmp_path):
    # v = q0 AND q1 is moved by a CSWAP that fires, moved back, and undone, never read. Two
    # Toffolis are discarded at real swap reads: the compute (at the first swap's read of q8)
    # and the first swap itself (at the second swap's read of q9). Neither reaches a real use,
    # so both are "moved_then_ended". All four Toffolis could go; the bound counts 4 (the
    # second swap's Toffoli twice, once in each of its lifetimes, and the compute not at all),
    # and 6 with the moved values. A CSWAP's Toffoli may count twice: over, never under.
    body = ["CCX q0 q1 q8", "CSWAP q2 q8 q9", "CSWAP q2 q8 q9", "CCX q0 q1 q8"]
    u = {}
    assert sum(bound(tmp_path, body, unseen=u)) == 4
    assert (u["swap_reads_discarded"], u["moved_then_ended"], u["moved_then_used"]) == (2, 2, 0)
    # The same with the moved value read on its new qubit: "moved_then_used".
    u = {}
    bound(tmp_path, body[:2] + ["CZ q9 q3"] + body[2:], unseen=u)
    assert (u["moved_then_ended"], u["moved_then_used"]) == (0, 1)


def test_kept_toffolis_go_on_with_a_value_a_later_swap_moves(tmp_path):
    # v = q0 AND q1 passes an unfired CSWAP (q12 is never set), which keeps the compute
    # pending; a CSWAP that fires then moves v, there and back, and v is undone, never read.
    # The moving swap is not a read of v, so the kept compute must not count as then used
    # (it did before this fix, and the tight bound left it out).
    body = ["CCX q0 q1 q8", "CSWAP q12 q8 q9", "CSWAP q2 q8 q9", "CSWAP q2 q8 q9", "CCX q0 q1 q8"]
    u = {}
    bound(tmp_path, body, unseen=u)
    assert u["swap_kept_unfired"] >= 1
    assert (u["swap_kept_unfired_then_used"], u["moved_then_used"]) == (0, 0)
    assert u["swap_kept_then_ended"] + u["swap_kept_then_used"] == u["swap_kept"]
    # Read on its new qubit after the first moving swap, it is then used, and so is the
    # kept compute it carries.
    u = {}
    bound(tmp_path, body[:3] + ["CZ q9 q3"] + body[3:], unseen=u)
    assert u["swap_kept_unfired_then_used"] >= 1 and u["moved_then_used"] >= 1


def test_a_swap_that_fires_only_where_the_value_is_zero_leaves_it_in_place(tmp_path):
    # q15 = NOT q0, so the CSWAP fires only where v = q0 AND q1 is zero: it never moves v,
    # but it fires. v stays in place, nonzero, where it does not fire, and CZ then reads it.
    # The compute is kept at the swap (fired, seen), then used: the tight bound leaves it
    # out, the unfired-only one does not. The undo after the read stays in the bound.
    body = ["CX q0 q15", "X q15", "CCX q0 q1 q12", "CSWAP q15 q12 q13", "CZ q12 q7",
            "CCX q0 q1 q12", "X q15", "CX q0 q15"]
    u = {}
    parts = bound(tmp_path, body, unseen=u)
    assert parts[4] == 1 and parts[0] >= 1
    assert (u["swap_kept_unfired"], u["swap_kept_visible"], u["swap_kept_visible_then_used"]) == (0, 1, 1)
    assert u["swap_kept_unfired_then_used"] == 0


def test_kept_toffolis_are_settled_once_through_a_chain_of_swaps(tmp_path):
    # v = q0 AND q1 passes two unfired CSWAPs in a row (q12 is never set), then is read and
    # undone. The compute is kept at the first swap and stays pending through the second:
    # it is settled once, as then used, and nothing is settled that was not kept.
    body = ["CCX q0 q1 q8", "CSWAP q12 q8 q9", "CSWAP q12 q8 q10", "CZ q8 q3", "CCX q0 q1 q8"]
    u = {}
    bound(tmp_path, body, unseen=u)
    assert u["swap_kept"] >= 1
    assert u["swap_kept_then_used"] + u["swap_kept_then_ended"] <= u["swap_kept"]
    assert u["swap_kept_unfired_then_used"] <= u["swap_kept_unfired"]
    assert u["swap_kept_visible_then_used"] <= u["swap_kept_visible"]


def test_an_undo_before_a_conditioned_swap_that_does_not_move_it_is_kept(tmp_path):
    body = (["HMR q20 b0", "CX q0 q8", "SWAP q8 q9 if b0"] + B3 + ["CZ q8 q7", "CZ q9 q7"] + B3[::-1]
            + ["SWAP q8 q9 if b0", "CX q0 q8"])
    assert bound(tmp_path, body) == (0, 0, 0, 0, 3)              # true count 3


def test_a_cswaps_own_toffoli_can_be_hidden_and_is_labelled(tmp_path):
    ladder = LADDER[:5]
    body = ladder + ["CZ q12 q7", "CSWAP q2 q12 q20", "CZ q12 q7", "CSWAP q2 q12 q20", "CZ q12 q7"] + ladder[::-1]
    u = {}
    bound(tmp_path, body, unseen=u)
    assert u["hidden"] == 2 and u["hidden_kinds"] == {"CSWAP": 2}


def test_an_undo_cswap_between_two_copies_is_counted(tmp_path):
    # The CSWAP changes nothing; it and both undos come after the last uses: true count 3.
    body = ["CCX q0 q1 q8", "CCX q0 q1 q9", "CZ q8 q3", "CZ q9 q3", "CSWAP q2 q8 q9", "CCX q0 q1 q8", "CCX q0 q1 q9"]
    assert sum(bound(tmp_path, body)) == 4


def test_a_toffoli_before_a_reset_is_in_the_bound(tmp_path):
    assert sum(bound(tmp_path, ["CCX q0 q1 q8", "CZ q8 q3", "CCX q0 q2 q8", "R q8"])) == 1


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
    return {k: second["peak"][k]["qubits"] for k in ("value", "touched", "reset_only")}, second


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
    assert [(n, v, t) for n, v, t, _, _ in second["samples"]] == [(2, 1, 1), (4, 1, 1), (6, 1, 1)]
    assert second["peak"]["value"]["idle"] == [(4, 3), (5, 0)]    # q4 last touched at 1, the peak at 4


# Faults found by the independent review of #77, each pinned.

def test_a_flag_zero_on_every_lane_is_followed_by_its_terms(tmp_path):
    # q8 is a work qubit never set, so q9 = q0 AND q8 is zero on every lane. The
    # lanes cannot see it, but its terms can: the second Toffoli cancels the first.
    _, rows = run(tmp_path, ['INFO_TAG "@e:1"', "CCX q0 q8 q9", "CZ q9 q3", "CCX q0 q8 q9", 'INFO_TAG "@x:1"'])
    assert kinds(rows, 9) == [("savable", 1)]


def test_a_ladder_undone_by_toffolis_counts_every_rung(tmp_path):
    body = ['INFO_TAG "@e:1"', "CCX q0 q1 q4", "CCX q4 q2 q5", "CCX q5 q15 q6", "CCX q6 q1 q7",
            "CZ q7 q3",
            "CCX q6 q1 q7", "CCX q5 q15 q6", "CCX q4 q2 q5", "CCX q0 q1 q4", 'INFO_TAG "@x:1"']
    _, rows = run(tmp_path, body)
    # q6, q7 are zero on every lane. q5's only read, CCX q5 q15 q6, is active nowhere (q15 is
    # never set), so version 13 counts q5's compute too: both its Toffolis could go.
    assert [kinds(rows, r) for r in (4, 5, 6, 7)] == [[("savable", 1)], [("savable", 2)], [("savable", 1)], [("savable", 1)]]
    assert T.summarize(rows)["after_last_use_any"] == 5


def test_swapping_two_lifetimes_that_watch_the_same_control_keeps_both_watches(tmp_path):
    body = ['INFO_TAG "@e:1"', "CCX q0 q1 q4", "CCX q0 q2 q5", "SWAP q4 q5",
            "CX q3 q0", "CZ q4 q3", "CZ q5 q3", "CX q3 q0",       # q0 changes before both last uses
            "CCX q0 q2 q4", "CCX q0 q1 q5", 'INFO_TAG "@x:1"']
    _, rows = run(tmp_path, body)
    assert kinds(rows, 4) == [("control changed", 1)] and kinds(rows, 5) == [("control changed", 1)]


def test_writes_under_the_same_condition_cancel(tmp_path):
    body = ['INFO_TAG "@e:1"', "HMR q5 b0", "PUSH_CONDITION if b0", "CCX q0 q1 q4", "POP_CONDITION",
            "CZ q4 q3", "CCX q0 q1 q4 if b0", 'INFO_TAG "@x:1"']
    first, rows = run(tmp_path, body)
    assert first["good"] == (1 << 64) - 1
    assert kinds(rows, 4) == [("savable", 1)]


def test_shots_load_syndromes_and_masks(tmp_path):
    head = ["APPEND_TO_REGISTER q0 r0", "APPEND_TO_REGISTER q1 r0", 'REGISTER r0 "S0"',
            "APPEND_TO_REGISTER b0 r1", "APPEND_TO_REGISTER b1 r1", 'REGISTER r1 "E0"']
    body = ['INFO_TAG "@e:1"', "CX q1 q4 if b1", "CZ q4 q3", "CX q1 q4 if b1",
            "CCX q0 q1 q2", "CCX q0 q1 q2", 'INFO_TAG "@x:1"']
    path = tmp_path / "c.kmx"
    path.write_text("\n".join(head + body) + "\n")
    regs = T.registers(str(path))
    assert regs == {"S0": ("q", [0, 1]), "E0": ("b", [0, 1])}

    def peaks_for(syndromes, masks):
        shots = {"syndromes": [[v] for v in syndromes], "masks": [[v] for v in masks]}
        first = T.simulate(str(path), [1], 2, 7, shots=shots, regs=regs)
        assert first["good"] == 3
        rows = []
        second = T.simulate(str(path), [1], 2, 7, keep=3, report=rows, shots=shots, regs=regs)
        return second, rows

    # lane 0: S0 = 2 (q1 set), E0 = 2 (b1 set), so q4 is written there; lane 1: no mask
    second, rows = peaks_for([2, 2], [2, 0])
    assert second["peak"]["value"]["qubits"] == 1 and kinds(rows, 4) == [("savable", 0)]
    assert second["unseen"]["toffoli"] == 2          # q2 is a syndrome qubit left zero on both lanes
    # with every mask zero the write never happens on a lane, but its terms still open a lifetime
    second, rows = peaks_for([2, 2], [0, 0])
    assert second["peak"]["value"]["qubits"] == 0 and kinds(rows, 4) == [("savable", 0)]


def test_value_all_counts_the_syndrome_qubits_too(tmp_path):
    _, s = peaks(tmp_path, ['INFO_TAG "@e:1"', "CCX q0 q1 q4", "HMR q4 b0", 'INFO_TAG "@x:1"'])
    assert s["peak"]["value_all"]["qubits"] == 5      # four random syndromes and q4


def test_a_controlled_swap_never_shows_a_count_it_did_not_reach(tmp_path):
    # x empty, y holding a value, c zero on every lane: one value alive throughout.
    old = T.SYNDROME_QUBITS, T.NQ
    T.SYNDROME_QUBITS, T.NQ = 8, 40
    try:
        _, s = peaks(tmp_path, ['INFO_TAG "@e:1"', "CCX q0 q1 q9", "CSWAP q16 q8 q9", "CZ q9 q3", "CCX q0 q1 q9",
                                'INFO_TAG "@x:1"'])
    finally:
        T.SYNDROME_QUBITS, T.NQ = old
    assert s["peak"]["value"]["qubits"] == 1


def test_a_swap_never_shows_a_count_it_did_not_reach(tmp_path):
    # The empty operand first: the tool at df82280 showed 2 here (the re-review's P3).
    _, s = peaks(tmp_path, ['INFO_TAG "@e:1"', "CCX q0 q1 q4", "SWAP q5 q4", "SWAP q4 q5",
                            "CCX q0 q1 q4", 'INFO_TAG "@x:1"'])
    assert s["peak"]["value"]["qubits"] == 1 and s["peak"]["value_all"]["qubits"] <= 5


def test_lane_simulation_matches_kmx_run_on_random_conditioned_circuits(tmp_path, monkeypatch):
    # The reviewer's differential probe of #77, kept as a test: values on every lane
    # against vqcc/kmx.py, one input at a time. HMR bits are never used as conditions,
    # since the two draw measurement outcomes differently.
    import random
    import sys
    sys.path.insert(0, str(ROOT))
    from vqcc import kmx
    ns, nq, lanes = 6, 14, 64
    monkeypatch.setattr(T, "SYNDROME_QUBITS", ns)
    monkeypatch.setattr(T, "NQ", nq)
    for trial in range(50):
        r = random.Random(trial)
        lines, depth = [], 0
        for _ in range(60):
            k = r.random()
            cond = f" if b{r.randrange(4)}" if r.random() < 0.2 else ""
            qs = r.sample(range(nq), 3)
            if k < 0.08:
                lines.append(f"BIT_{r.choice(['STORE0', 'STORE1', 'INVERT'])} b{r.randrange(4)}{cond}")
            elif k < 0.14 and depth < 3:
                lines.append(f"PUSH_CONDITION if b{r.randrange(4)}"); depth += 1
            elif k < 0.20 and depth:
                lines.append("POP_CONDITION"); depth -= 1
            elif k < 0.35:
                lines.append(f"X q{qs[0]}{cond}")
            elif k < 0.55:
                lines.append(f"CX q{qs[0]} q{qs[1]}{cond}")
            elif k < 0.75:
                lines.append(f"CCX q{qs[0]} q{qs[1]} q{qs[2]}{cond}")
            elif k < 0.83:
                lines.append(f"SWAP q{qs[0]} q{qs[1]}{cond}")
            elif k < 0.91:
                lines.append(f"CSWAP q{qs[0]} q{qs[1]} q{qs[2]}{cond}")
            elif k < 0.95:
                lines.append(f"HMR q{qs[0]} b{4 + r.randrange(2)}{cond}")
            else:
                lines.append(f"R q{qs[0]}{cond}")
        lines += ["POP_CONDITION"] * depth
        path = tmp_path / "d.kmx"
        path.write_text("\n".join(['INFO_TAG "@e:1"'] + lines + ['INFO_TAG "@x:1"']) + "\n")
        out = T.simulate(str(path), [1], lanes, 11)
        start = random.Random(11)
        start = [start.getrandbits(lanes) for _ in range(ns)]
        ops = kmx.parse_lines(lines)
        for lane in range(lanes):
            x = sum(((start[i] >> lane) & 1) << i for i in range(ns))
            want, _, _ = kmx.run(ops, nq, x, width=ns, outcomes="zero")
            assert [(out["final_qubits"][i] >> lane) & 1 for i in range(nq)] == want, (trial, lane)


def test_the_kaggle_run_embeds_the_shot_model_unchanged():
    run_script = (ROOT / "tools" / "kaggle" / "dqi_census_run.py").read_text()
    model = (ROOT / "vqcc" / "dqi_model.py").read_text()
    start = run_script.index("DQI_MODEL_SOURCE = r'''") + len("DQI_MODEL_SOURCE = r'''")
    assert run_script[start:run_script.index("'''", start)] == model


def test_the_shot_loader_gives_the_same_lanes_with_numpy_and_without(monkeypatch):
    """Version 17 packs lanes with numpy when it is there; the values must equal the plain loop's."""
    import builtins
    import random as _random
    r = _random.Random(17)
    lanes = 70
    shots = dict(syndromes=[[r.randrange(16) for _ in range(3)] for _ in range(lanes)],
                 masks=[[r.randrange(8) for _ in range(2)] for _ in range(lanes)])
    regs = {"S0": ("q", [0, 1, 2, 3]), "S1": ("q", [4, 5, 6, 7]), "S2": ("q", [8, 9, 10, 11]),
            "E0": ("b", [0, 1, 2]), "E1": ("b", [3, 4, 5])}
    with_np = T.load_shots(shots, regs, lanes)
    real_import = builtins.__import__

    def no_numpy(name, *a, **k):
        if name == "numpy":
            raise ImportError("numpy hidden for the test")
        return real_import(name, *a, **k)
    monkeypatch.setattr(builtins, "__import__", no_numpy)
    without = T.load_shots(shots, regs, lanes)
    assert with_np == without
    assert any(with_np[0].values()) and any(with_np[1].values())
