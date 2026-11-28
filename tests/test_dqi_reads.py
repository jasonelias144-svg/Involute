"""The fourth re-review's probes of the census tool's reads (Involute #77, R4-1 to R4-3), as tests.

Each probe's true count is the saving of an exact rewrite: one register measured out with a
Clifford phase fix, and Toffolis on that register deleted, checked on every basis input by
measure_out.check. The tool's claim figure (bound_tight_with_moved_values) must be at least the
true count, and every self-check must hold. The probe circuits are the reviewer's, unchanged.
Inputs q0..q7; work qubits from q8."""
import pathlib
import random
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools"))
import dqi_temporaries as T  # noqa: E402
from measure_out import check  # noqa: E402

M = None
CASES = []


def report(M, title, body, rewrites, checkable=True):
    CASES.append((title.split(":")[0], title, body, rewrites, checkable))


def inv(gs):
    return gs[::-1]


# A: the later "use" reads z only where the swap fired, i.e. only the content moved in.
# k = q2 (random): the CSWAP fires where k = 1, and z = 0 there, so it does not read z.
# z's own content stays in place where k = 0 (visible); U = CCX k z t reads z only where k = 1.
NK = ["CX q2 q10", "X q10"]                       # nk = NOT k
COMP = ["CCX q10 q1 q8"]                          # z = nk.b (zero wherever k = 1)
T5 = ["CCX q10 q3 q8", "CCX q10 q4 q8", "CCX q10 q5 q8", "CCX q10 q6 q8", "CCX q10 q0 q8"]
A = (NK + ["CX q3 q9"] + COMP + ["CZ q8 q7"] + T5 + ["CSWAP q2 q8 q9", "CCX q2 q8 q11", "CZ q11 q7",
     "CCX q2 q8 q11", "CSWAP q2 q8 q9"] + inv(T5) + inv(COMP) + ["CX q3 q9"] + inv(NK))
# z alone: measure z out after its last real read (f = nk.b, degree 2), delete T5, T5^-1, COMP^-1.
i = A.index("CZ q8 q7") + 1
A_rw = A[:i] + ["MO q8"] + [g for g in A[i:] if g not in T5 and g not in COMP]
report(M, "A: a use under the swap's own control reads only the moved-in content", A, {"z alone": A_rw})

# A-unfired: the same with the control h a flag zero on every lane (q12, the ladder's top
# rung, as in the tests). z is computed under nb = NOT q1, so z = 0 wherever q1 = 1, which
# covers every input with h = 1: the rewrite is exact on every input, not only the lanes.
LAD = ["CCX q0 q1 q8", "CCX q8 q2 q9", "CCX q9 q3 q10", "CCX q10 q4 q11", "CCX q11 q5 q12"]   # q12 = q0..q5
NB = ["CX q1 q13", "X q13"]                        # nb = NOT b
COMPu = ["CCX q13 q6 q20"]                         # z = nb.g
T5u = ["CCX q13 q0 q20", "CCX q13 q2 q20", "CCX q13 q3 q20", "CCX q13 q4 q20", "CCX q13 q7 q20"]
Au = (LAD + NB + ["CX q3 q21"] + COMPu + ["CZ q20 q7"] + T5u + ["CSWAP q12 q20 q21", "CCX q12 q20 q22",
      "CZ q22 q7", "CCX q12 q20 q22", "CSWAP q12 q20 q21"] + inv(T5u) + inv(COMPu) + ["CX q3 q21"]
      + inv(NB) + inv(LAD))
i = Au.index("CZ q20 q7") + 1
Au_rw = Au[:i] + ["MO q20"] + [g for g in Au[i:] if g not in T5u and g not in COMPu]
report(M, "A-unfired: the swap and the use under a flag never set: the use is the identity on every lane",
       Au, {"z alone": Au_rw})

# A-cz: as A, but the use is a phase CZ k z (reads z only where k = 1).
Acz = (NK + ["CX q3 q9"] + COMP + ["CZ q8 q7"] + T5 + ["CSWAP q2 q8 q9", "CZ q2 q8", "CSWAP q2 q8 q9"]
       + inv(T5) + inv(COMP) + ["CX q3 q9"] + inv(NK))
i = Acz.index("CZ q8 q7") + 1
Acz_rw = Acz[:i] + ["MO q8"] + [g for g in Acz[i:] if g not in T5 and g not in COMP]
report(M, "A-cz: the use is CZ k z", Acz, {"z alone": Acz_rw})

# B: z's own content is cleared between the swap and the use, and the use reads only the
# content the swap moved in. The clearing Toffolis (W) come after the swap and before a use.
COMP5 = ["CCX q10 q1 q8", "CCX q10 q3 q8", "CCX q10 q4 q8", "CCX q10 q5 q8", "CCX q10 q6 q8"]
T1 = ["CCX q10 q0 q8"]
W = inv(T1) + inv(COMP5)
B = (NK + ["CX q0 q9"] + COMP5 + ["CZ q8 q7"] + T1 + ["CSWAP q2 q8 q9"] + W + ["CZ q8 q7", "CSWAP q2 q8 q9",
     "CX q0 q9"] + inv(NK))
i = B.index("CZ q8 q7") + 1
B_rw = B[:i] + ["MO q8"] + [g for g in B[i:] if g not in T1 and g not in COMP5]
report(M, "B: own content cleared after the swap; the use reads only the moved-in content", B, {"z alone": B_rw})

# Control: A with an ordinary use CZ z p after the swap (reads z where k = 0 too).
Actl = (NK + ["CX q3 q9"] + COMP + ["CZ q8 q7"] + T5 + ["CSWAP q2 q8 q9", "CZ q8 q7", "CSWAP q2 q8 q9"]
        + inv(T5) + inv(COMP) + ["CX q3 q9"] + inv(NK))
i = Actl.index("CZ q8 q7") + 1
Actl_rw = Actl[:i] + ["MO q8"] + [g for g in Actl[i:] if g not in T5 and g not in COMP]
j = len(Actl) - Actl[::-1].index("CSWAP q2 q8 q9")   # after the last swap
Actl_rw2 = Actl[:j] + ["MO q8"] + [g for g in Actl[j:] if g not in T5 and g not in COMP]
report(M, "Control: an ordinary use after the swap (the author's case)", Actl,
       {"z out before T": Actl_rw, "z out after the last swap": Actl_rw2})

# A-unfired-0: the same with a flag no gate ever sets (q30), as the tests model a rare
# flag (test_a_flag_zero_on_every_lane_is_followed_by_its_terms): no ladder, so no slack.
Az = (NK + ["CX q3 q9"] + COMP + ["CZ q8 q7"] + T5 + ["CSWAP q30 q8 q9", "CCX q30 q8 q11", "CZ q11 q7",
      "CCX q30 q8 q11", "CSWAP q30 q8 q9"] + inv(T5) + inv(COMP) + ["CX q3 q9"] + inv(NK))
i = Az.index("CZ q8 q7") + 1
Az_rw = Az[:i] + ["MO q8"] + [g for g in Az[i:] if g not in T5 and g not in COMP]
report(M, "A-unfired-0: swap and use under a flag never set (q30)", Az, {"z alone": Az_rw})

# N0: Toffolis whose net effect on z is zero (a pair), kept at an unfired swap, then an
# ordinary read of z. The tight bound leaves the pair out; no measure-out of z saves it
# (the read needs z's value), so this is not a gap: deleting a no-op pair is another saving.
N0 = (["CCX q0 q1 q8", "CZ q8 q7", "CCX q2 q3 q8", "CCX q2 q3 q8", "CSWAP q30 q8 q9", "CZ q8 q6",
       "CCX q0 q1 q8"])
i = N0.index("CZ q8 q7") + 1
j = N0.index("CZ q8 q6") + 1
report(M, "N0: a net-zero pair before an unfired swap, then an ordinary read", N0,
       {"z out after its first read": N0[:i] + ["MO q8"] + [g for g in N0[i:] if g.endswith("q8") is False or g.startswith("CZ") or g.startswith("CSWAP")],
        "z out after the read past the swap": N0[:j] + ["MO q8"]})

# O1: overwritten by an unconditioned SWAP between the swap and the use: the lifetime and
# its pending kept Toffolis move with the content (move()), and are settled where it ends.
O1 = (["CX q3 q10", "CCX q0 q1 q8", "CZ q8 q7", "CCX q0 q2 q8", "CSWAP q30 q8 q9", "SWAP q8 q10", "CZ q8 q7",
       "CCX q0 q2 q10", "CCX q0 q1 q10", "SWAP q8 q10", "CX q3 q10"])
report(M, "O1: an unconditioned SWAP between the kept swap and the read", O1, {})

# M1: x = a.b, read, then partly undone (T5, every gate controlled by a, so x = 0 wherever
# a = 0). CSWAP a x y fires wherever x is nonzero: x's content moves whole to y, and y's
# (y = c) moves into x where a = 1. The read CZ x p then sees only c, never the moved value.
COMP = ["CCX q0 q1 q8"]
T5 = ["CCX q0 q2 q8", "CCX q0 q3 q8", "CCX q0 q4 q8", "CCX q0 q5 q8", "CCX q0 q6 q8"]
M1 = (["CX q2 q9"] + COMP + ["CZ q8 q7"] + T5 + ["CSWAP q0 q8 q9", "CZ q8 q7", "CSWAP q0 q8 q9"]
      + inv(T5) + inv(COMP) + ["CX q2 q9"])
i = M1.index("CZ q8 q7") + 1
M1_rw = M1[:i] + ["MO q8"] + [g for g in M1[i:] if g not in T5 and g not in COMP]
report(M, "M1: the moved value sits whole on y; the read is of x (y's old content)", M1, {"x alone": M1_rw})

# M1-ctl: the same, but the read is of y, which holds the moved value: a real read of it.
M1c = (["CX q2 q9"] + COMP + ["CZ q8 q7"] + T5 + ["CSWAP q0 q8 q9", "CZ q9 q7", "CSWAP q0 q8 q9"]
       + inv(T5) + inv(COMP) + ["CX q2 q9"])
i = M1c.index("CZ q8 q7") + 1
M1c_rw = M1c[:i] + ["MO q8"] + [g for g in M1c[i:] if g not in T5 and g not in COMP]
j = len(M1c) - M1c[::-1].index("CSWAP q0 q8 q9")
M1c_rw2 = M1c[:j] + ["MO q8"] + [g for g in M1c[j:] if g not in T5 and g not in COMP]
report(M, "M1-ctl: the read is of y, which holds the moved value", M1c,
       {"x out before T": M1c_rw, "x out after the swap back": M1c_rw2})

# M2: moved twice (x -> y -> w), then the read is of x (other content); never read itself.
M2 = (["CX q2 q9", "CX q3 q10"] + COMP + ["CZ q8 q7"] + T5 + ["CSWAP q0 q8 q9", "CSWAP q0 q9 q10", "CZ q8 q7",
      "CSWAP q0 q9 q10", "CSWAP q0 q8 q9"] + inv(T5) + inv(COMP) + ["CX q3 q10", "CX q2 q9"])
i = M2.index("CZ q8 q7") + 1
M2_rw = M2[:i] + ["MO q8"] + [g for g in M2[i:] if g not in T5 and g not in COMP]
report(M, "M2: moved twice, x -> y -> w; the read is of x", M2, {"x alone": M2_rw})

# M3: copied by CX after the move: CX y u copies the moved value into u, which is then
# cleared by the same CX, never read. A CX control is a use by the tool's rules (as in every
# version), so this one is not a new gap: shown for completeness.
M3 = (["CX q2 q9"] + COMP + ["CZ q8 q7"] + T5 + ["CSWAP q0 q8 q9", "CX q9 q11", "CX q9 q11", "CSWAP q0 q8 q9"]
      + inv(T5) + inv(COMP) + ["CX q2 q9"])
i = M3.index("CZ q8 q7") + 1
M3_rw = M3[:i] + ["MO q8"] + [g for g in M3[i:] if g not in T5 and g not in COMP]
report(M, "M3: copied by CX and uncopied (a CX control is a use, as in every version)", M3, {"x alone": M3_rw})

# M4: one of the two qubits cleared while the other holds it: after the move, x (holding c
# where a = 1) is cleared by CCX a c x... x keeps nothing, y holds the value; y then ends.
M4 = (["CX q2 q9"] + COMP + ["CZ q8 q7"] + T5 + ["CSWAP q0 q8 q9", "CCX q0 q2 q8"]
      + ["CCX q0 q2 q9", "CCX q0 q3 q9", "CCX q0 q4 q9", "CCX q0 q5 q9", "CCX q0 q6 q9", "CCX q0 q1 q9",
         "CX q2 q9", "CCX q0 q2 q9"])
report(M, "M4: x cleared after the move, y ends without a read", M4, {})

# M5: kept at an unfired swap, then a "use" that is only a moving swap, then a read of the
# other content. The kept Toffolis ride the moved value to y; the read of x settles them as
# then used, and the tight bound leaves them out.
T6 = T5 + ["CCX q0 q7 q8"]
M5 = (["CX q2 q9"] + COMP + ["CZ q8 q7"] + T6 + ["CSWAP q30 q8 q10", "CSWAP q0 q8 q9", "CZ q8 q7",
      "CSWAP q0 q8 q9", "CSWAP q30 q8 q10"] + inv(T6) + inv(COMP) + ["CX q2 q9"])
i = M5.index("CZ q8 q7") + 1
M5_rw = M5[:i] + ["MO q8"] + [g for g in M5[i:] if g not in T6 and g not in COMP]
report(M, "M5: kept at an unfired swap, carried by a moving swap, then a read of the other content", M5,
       {"x alone": M5_rw})

# M1 with a conditioned SWAP (tool only: the checker has no classical bits; with b0 read as an
# input it is M1). x and T are written under b0, so the swap fires wherever x is nonzero.
M1s = (["HMR q20 b0", "CX q2 q9", "CCX q0 q1 q8 if b0", "CZ q8 q7"] + [g + " if b0" for g in T5]
       + ["SWAP q8 q9 if b0", "CZ q8 q7", "SWAP q8 q9 if b0"] + [g + " if b0" for g in inv(T5)]
       + ["CCX q0 q1 q8 if b0", "CX q2 q9"])
report(M, "M1-swap: M1 with SWAP x y if b0", M1s, {}, checkable=False)

# M6: a token on a measured qubit: the moved value is on y, y is measured, then x (other
# content) is read: the token is still settled as used.
M6 = (["CX q2 q9"] + COMP + ["CZ q8 q7"] + T5 + ["CSWAP q0 q8 q9", "HMR q9 b1", "CZ q8 q7", "CCX q0 q2 q8"])
report(M, "M6: the moved value's qubit is measured, then the other is read", M6, {}, checkable=False)

# Version 16's probes (written by the author, Claude, with the reviewer's checker): a lifetime's
# lanes come back when its content does, and only then.
# R1: z = a.b swapped out where k = 1 and straight back; a read under k then sees z's own
# content, so T5b (under k) is needed; only the undo after that read can go.
COMPb = ["CCX q0 q1 q8"]
T5b = ["CCX q2 q3 q8", "CCX q2 q4 q8", "CCX q2 q5 q8"]
R1 = (["CX q6 q9"] + COMPb + ["CZ q8 q7"] + T5b + ["CSWAP q2 q8 q9", "CSWAP q2 q8 q9", "CCX q2 q8 q11", "CZ q11 q7",
      "CCX q2 q8 q11"] + inv(T5b) + inv(COMPb) + ["CX q6 q9"])
i = R1.index("CZ q8 q7") + 1
j = len(R1) - R1[::-1].index("CCX q2 q8 q11")
report(M, "R1: out and back, then a read where the swaps fired", R1,
       {"z out after its first read": R1[:i] + ["MO q8"] + [g for g in R1[i:] if g not in T5b and g not in COMPb],
        "z out after its last read": R1[:j] + ["MO q8"] + [g for g in R1[j:] if g not in T5b and g not in COMPb]})

# R2: A with three swaps under k, z <-> y, y <-> w, z <-> y: z's content does not come back
# (z holds w's old content where k = 1), so the read under k still reads only content moved in.
COMP = ["CCX q10 q1 q8"]
T5 = ["CCX q10 q3 q8", "CCX q10 q4 q8", "CCX q10 q5 q8", "CCX q10 q6 q8", "CCX q10 q0 q8"]
ROT = ["CSWAP q2 q8 q9", "CSWAP q2 q9 q12", "CSWAP q2 q8 q9"]
R2 = (NK + ["CX q3 q9", "CX q4 q12"] + COMP + ["CZ q8 q7"] + T5 + ROT + ["CCX q2 q8 q11", "CZ q11 q7",
      "CCX q2 q8 q11"] + inv(ROT) + inv(T5) + inv(COMP) + ["CX q4 q12", "CX q3 q9"] + inv(NK))
i = R2.index("CZ q8 q7") + 1
report(M, "R2: three swaps, and z's content does not come back", R2,
       {"z alone": R2[:i] + ["MO q8"] + [g for g in R2[i:] if g not in T5 and g not in COMP]})

# R3: out and back, then CZ k z, which reads z's own content where the swaps fired.
T5c = ["CCX q3 q4 q8", "CCX q3 q5 q8", "CCX q4 q5 q8"]
R3 = (["CX q6 q9"] + COMPb + ["CZ q8 q7"] + T5c + ["CSWAP q2 q8 q9", "CSWAP q2 q8 q9", "CZ q2 q8"]
      + inv(T5c) + inv(COMPb) + ["CX q6 q9"])
i = R3.index("CZ q8 q7") + 1
j = R3.index("CZ q2 q8") + 1
report(M, "R3: out and back, then CZ k z", R3,
       {"z out after its first read": R3[:i] + ["MO q8"] + [g for g in R3[i:] if g not in T5c and g not in COMPb],
        "z out after the CZ": R3[:j] + ["MO q8"] + [g for g in R3[j:] if g not in T5c and g not in COMPb]})

# R4 (the checker's reset stands in for the measurement): A with y free, but y is measured
# while it holds z's content where k = 1, then given new content, and swapped back. z's lanes must not come back with it:
# z then holds y's new content where k = 1, and the read under k sees only that. TT, on z's
# own lanes between the swap back and that read, must stay countable. By A's argument (z is
# zero wherever k = 1, and nothing under k reads z's own content), T5, TT and their undos and
# COMP's undo, 17, can go.
TT = ["CCX q10 q5 q8", "CCX q10 q6 q8", "CCX q10 q0 q8"]
R4 = (NK + COMP + ["CZ q8 q7"] + T5 + ["CSWAP q2 q8 q9", "HMR q9 b1", "CX q4 q9", "CSWAP q2 q8 q9"]
      + TT + ["CCX q2 q8 q11", "CZ q11 q7", "CCX q2 q8 q11"] + inv(TT) + ["CSWAP q2 q8 q9", "CX q4 q9"]
      + inv(T5) + inv(COMP) + inv(NK))
report(M, "R4: the moved content is measured away before the swap back", R4, {}, checkable=False)

# M7 (found by the author while writing version 16): a CSWAP that fires where k = 1 leaves x's
# value on both qubits; SWAP x y then exchanges them whole. Version 13 moved the token's two
# masks one after the other, so it lost one and put the other on the wrong lanes: the read
# CZ nk x, which sees y's old content (q5), settled x's value as read (10 against a true 13).
COMPm = ["CCX q0 q1 q8"]
Tm = ["CCX q0 q3 q8", "CCX q0 q4 q8", "CCX q0 q5 q8", "CCX q1 q3 q8", "CCX q1 q4 q8", "CCX q1 q5 q8"]
M7 = (NK + ["CX q5 q9"] + COMPm + ["CZ q8 q7"] + Tm + ["CSWAP q2 q8 q9", "SWAP q8 q9", "CZ q10 q8",
      "SWAP q8 q9", "CSWAP q2 q8 q9"] + inv(Tm) + inv(COMPm) + ["CX q5 q9"] + inv(NK))
i = M7.index("CZ q8 q7") + 1
report(M, "M7: a moved value on both qubits, then SWAP x y, then a read of the other content", M7,
       {"x alone": M7[:i] + ["MO q8"] + [g for g in M7[i:] if g not in Tm and g not in COMPm]})

# F1 (found by the author after version 17): a Toffoli on content that a swap moved in. y's
# value is swapped into x where k = 1, changed there by Tf (under k), never read, swapped back,
# and uncomputed. Measuring y out after its last read lets Tf, its undo on y and y's uncompute
# go: 11. The tool charges every Toffoli on x to x's lifetime, so the read of x's own content
# where k = 0 (CZ nk x) discards Tf: the figure is 10. A known gap, not yet fixed.
COMPx, COMPy = ["CCX q0 q1 q8"], ["CCX q3 q4 q9"]
Tf = ["CCX q2 q5 q8", "CCX q2 q6 q8", "CCX q2 q0 q8", "CCX q2 q1 q8", "CCX q2 q3 q8"]
Tfy = [g[:-1] + "9" for g in Tf]
F1 = (NK + COMPx + COMPy + ["CZ q8 q7", "CZ q9 q7", "CSWAP q2 q8 q9"] + Tf + ["CZ q10 q8", "CSWAP q2 q8 q9"]
      + inv(Tfy) + COMPy + COMPx + inv(NK))
i = F1.index("CZ q9 q7") + 1
report(M, "F1: Toffolis on content a swap moved in, discarded by a read of the qubit's own content", F1,
       {"y out after its last read": F1[:i] + ["MO q9"] + [g for g in F1[i:] if g not in Tf + Tfy + COMPy]})


# Outside the bound's scope: a use whose result is discarded unread (here a CX copy undone)
# still counts as a use, as in every version; measuring the register out there also needs
# the copy deleted, a second register (a chain, like P7).
OUT_OF_SCOPE = {"M3"}
# In scope, and a gap in the tool: the figure is below the true count, so it is not a bound.
KNOWN_GAPS = {"F1"}


def figures(tmp_path, body, ns=8, nq=40):
    old = T.SYNDROME_QUBITS, T.NQ
    T.SYNDROME_QUBITS, T.NQ = ns, nq
    try:
        path = tmp_path / "p.kmx"
        path.write_text("\n".join(['INFO_TAG "@e:1"'] + body + ['INFO_TAG "@x:1"']) + "\n")
        first = T.simulate(str(path), [1], 64, 7)
        rows = []
        second = T.simulate(str(path), [1], 64, 7, keep=first["good"], report=rows)
        u = second["unseen"]
        bound = (T.summarize(rows)["after_last_use_any"] + u["toffoli"] + u["hidden"]
                 + second["open_work_after_last_use"] + u["swap_kept"])
        claim = bound - u["swap_kept_visible_then_used"] + u["moved_then_ended"] + second["moved_open_at_end"]
        return claim, T.self_check(u, second)
    finally:
        T.SYNDROME_QUBITS, T.NQ = old


def true_count(body, rewrites):
    best = 0
    for gates in rewrites.values():
        ok, deg, saved = check(body, gates)
        if ok and deg <= 2:
            best = max(best, saved)
    return best


@pytest.mark.parametrize("case", CASES, ids=[c[0] for c in CASES])
def test_the_claim_figure_is_at_least_the_true_count(tmp_path, case):
    name, title, body, rewrites, checkable = case
    claim, checks = figures(tmp_path, body)
    assert all(checks.values()), checks
    if not checkable or not rewrites:
        return
    true = true_count(body, rewrites)
    assert true > 0
    if name in OUT_OF_SCOPE:
        assert claim < true          # recorded: a chain, outside the bound's scope
    elif name in KNOWN_GAPS:
        assert claim < true          # recorded: a gap the tool does not yet close (see the probe)
    else:
        assert claim >= true, (title, claim, true)


def _random_block(r, n):
    gates = []
    for _ in range(n):
        k = r.random()
        a, b = r.sample(range(16), 2)
        w = r.randrange(8, 16)
        x, y = r.sample(range(8, 16), 2)
        if k < .35:
            gates.append(f"CCX q{a} q{b} q{w}" if w not in (a, b) else f"CX q{a} q{w}")
        elif k < .55:
            gates.append(f"CX q{a} q{w}" if a != w else f"X q{w}")
        elif k < .75:
            gates.append(f"CSWAP q{a} q{x} q{y}" if a not in (x, y) else f"SWAP q{x} q{y}")
        elif k < .85:
            gates.append(f"SWAP q{x} q{y}")
        else:
            gates.append(f"CZ q{a} q{b}")
    return gates


def test_the_lane_rule_only_raises_the_figure(tmp_path, monkeypatch):
    """Version 14's diagnostic switch (DQI_OWN_LANES=0) leaves a lifetime's lanes whole, so it
    skips only the reads that see zeros, a subset of what the lane rule skips. A skipped read
    can only leave Toffolis after a last use or a kept Toffoli unread, so the figure with the
    rule is never below the figure without it. This checks that premise on the probes and on
    random circuits (compute, read, uncompute, with swaps). Any sound tool that keeps the
    rule's reading of zeros skips at least those reads too, which is why the switch-off run
    (5,383 on the drawn shots, census2-v14.json) is argued to be a floor for such a tool."""
    r = random.Random(14)
    bodies = [c[2] for c in CASES]
    for _ in range(120):
        B = _random_block(r, r.randrange(4, 14))
        C = _random_block(r, r.randrange(2, 8))
        bodies.append(B + [f"CZ q{r.randrange(8, 16)} q{r.randrange(0, 8)}"] + C
                      + [f"CZ q{r.randrange(8, 16)} q7"] + inv(C) + inv(B))
    differ = 0
    for body in bodies:
        monkeypatch.setattr(T, "OWN_LANES", True)
        on, on_checks = figures(tmp_path, body)
        monkeypatch.setattr(T, "OWN_LANES", False)
        off, off_checks = figures(tmp_path, body)
        assert all(on_checks.values()) and all(off_checks.values())
        assert on >= off, body
        differ += on != off
    assert differ > 0          # the switch matters on some of them


def test_lanes_do_not_come_back_with_content_measured_away(tmp_path):
    """R4: a measurement ends z's content where it sat on y, so the swap back does not return
    z's lanes. Without that, the read under k would hide TT, and the figure would fall below
    the true 17 (14 with the measurement rule taken out)."""
    body = next(c[2] for c in CASES if c[0] == "R4")
    claim, checks = figures(tmp_path, body)
    assert all(checks.values()), checks
    # the checker's reset (z := 0 on every basis input) stands in for the measurement
    orig = ["MO q9" if g == "HMR q9 b1" else g for g in body]
    i = orig.index("CZ q8 q7") + 1
    drop = set(T5) | set(TT) | set(COMP)
    ok, deg, saved = check(orig, orig[:i] + ["MO q8"] + [g for g in orig[i:] if g not in drop])
    assert ok and deg <= 2 and saved == 17
    assert claim >= saved, claim


def test_the_trace_names_the_swap_that_took_the_lanes(tmp_path, monkeypatch):
    """Version 17's diagnostic: probe A's z loses the lanes where k = 1 at its first CSWAP, and
    the read under k is skipped for them; the trace of lifetimes ending in the call says so."""
    monkeypatch.setattr(T, "TRACE_ENDS", {1})
    old = T.SYNDROME_QUBITS, T.NQ
    T.SYNDROME_QUBITS, T.NQ = 8, 40
    try:
        body = next(c[2] for c in CASES if c[0] == "A")
        path = tmp_path / "p.kmx"
        path.write_text("\n".join(['INFO_TAG "@e:1"'] + body + ['INFO_TAG "@x:1"']) + "\n")
        first = T.simulate(str(path), [1], 64, 7)
        second = T.simulate(str(path), [1], 64, 7, keep=first["good"], report=[])
    finally:
        T.SYNDROME_QUBITS, T.NQ = old
    tr = second["unseen"]["trace"][1]
    assert tr[2] >= 1 and tr[0].get(1, 0) >= 1 and tr[1].get(1, 0) >= 1
