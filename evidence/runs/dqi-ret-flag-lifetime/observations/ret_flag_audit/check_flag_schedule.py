"""Independent exact sanity check for ret-flag scheduling (no project imports).

Tracks basis labels, signs in F_2, and powers of 1/sqrt(2).  Exhausting
basis columns for each outcome gives exact small-operator comparisons.
The separate audit supplies the proof for arbitrary middle channels.
"""

from itertools import product
import json
from pathlib import Path


class State:
    def __init__(self, values):
        self.q = dict(zip(("n", "s", "p", "t", "x"), values))
        self.phase = 0
        self.measurements = 0

    def x(self, target):
        self.q[target] ^= 1

    def cx(self, control, target):
        self.q[target] ^= self.q[control]

    def ccx(self, a, b, target):
        self.q[target] ^= self.q[a] * self.q[b]

    def z(self, target, outcome=1):
        self.phase ^= outcome * self.q[target]

    def cz(self, a, b, outcome=1):
        self.phase ^= outcome * self.q[a] * self.q[b]

    def hmr(self, target, outcome):
        self.phase ^= outcome * self.q[target]
        self.q[target] = 0
        self.measurements += 1

    def signature(self):
        return tuple(self.q[k] for k in ("n", "s", "p", "t", "x")), self.phase, self.measurements


def payload(state, v):
    # Includes a shared, potentially entangled control p and a diagonal
    # phase involving n.  It leaves n, s and t as computational labels.
    state.cx("p", "x")
    state.cz("n", "x", v)


def erase_rep(state, k):
    state.x("s")
    state.hmr("p", k)
    state.cz("n", "s", k)
    state.x("s")


def erase_ret(state, m, h, mutation=None):
    if mutation != "omit_deferred_z":
        state.z("t", m)
    state.hmr("t", h)
    if mutation == "wrong_sign_correction":
        state.x("s")
    state.cz("n", "s", h)
    if mutation == "wrong_sign_correction":
        state.x("s")


def schedule(values, m, h, k, v, early, mutation=None):
    state = State(values)
    if early:
        erase_ret(state, m, h, mutation)
        payload(state, v)
        erase_rep(state, k)
    else:
        payload(state, v)
        state.z("t", m)
        erase_rep(state, k)
        # The deferred Z was already applied at its old site.
        state.hmr("t", h)
        state.cz("n", "s", h)
    return state


def main():
    reverse_cases = graph_cases = forward_cases = 0
    mutation_mismatches = {"omit_deferred_z": 0, "wrong_sign_correction": 0}
    first_witness = {}
    for values in product((0, 1), repeat=5):
        n, s, p, t, x = values
        for m, h, k, v in product((0, 1), repeat=4):
            old = schedule(values, m, h, k, v, False)
            new = schedule(values, m, h, k, v, True)
            assert old.signature() == new.signature(), (values, m, h, k, v)
            reverse_cases += 1
            for mutation in mutation_mismatches:
                changed = schedule(values, m, h, k, v, True, mutation)
                if changed.signature() != old.signature():
                    mutation_mismatches[mutation] += 1
                    first_witness.setdefault(mutation, {"registers_nsptx": values, "m_h_k_v": [m, h, k, v]})
            if t == n * s and p == n * (1 ^ s):
                # Include the inherited forward ret-measurement phase.
                assert new.phase ^ (m * t) == v * n * (x ^ p)
                assert new.q["p"] == new.q["t"] == 0
                graph_cases += 1
    for n, s, p, x, v in product((0, 1), repeat=5):
        old = State((n, s, p, 0, x))
        old.ccx("n", "s", "t")
        payload(old, v)
        new = State((n, s, p, 0, x))
        payload(new, v)
        new.ccx("n", "s", "t")
        assert old.signature() == new.signature()
        forward_cases += 1
    assert reverse_cases == 512 and graph_cases == 128 and forward_cases == 32
    assert all(mutation_mismatches.values())
    result = {
        "status": "pass",
        "arithmetic": "exact bits and phase signs; equal HMR normalization factors",
        "reverse_branch_basis_comparisons": reverse_cases,
        "valid_graph_phase_cancellation_checks": graph_cases,
        "forward_branch_basis_comparisons": forward_cases,
        "deliberate_mutation_mismatches": mutation_mismatches,
        "first_mutation_witnesses": first_witness,
        "scope": "Five-register flag fragment and declared payload only; no decoder, emitted production tape, resource, or official verifier claim.",
    }
    out = Path("ret_flag_audit/run-001/report.json")
    out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
