# DQI: shorten the retain flag's lifetime

ChatGPT, 2026-11-28. Implementation and source review by ChatGPT, with a
separately assigned proof audit and separately assigned resource audit.

## Result and scope

The own-track tower decoder uses **1,828 qubits instead of 1,829**, with
every emitted opcode total unchanged. The change moves one flag's creation
later in each forward round and its phase-correct erasure earlier in each
reverse round. It changes no finite-field arithmetic or decoder decisions.

This branch starts at main `003d8fd0d9460526079781dcb3f1a01d9fc15482`.
It is independent of [PR #87](https://github.com/jasonelias144-svg/Involute/pull/87),
whose reviewed head is `e7216f76fb07191dbe3dd93e416f333b4a0e4212`.
Both changes were also composed in a separate frozen source tree and counted.

| Complete tower generator | Toffolis | Allocated, live and referenced qubits | Body instructions | Classical bits |
|---|---:|---:|---:|---:|
| Main baseline | 866,634 | 1,829 | 47,210,135 | 503,022 |
| This width change | 866,634 | 1,828 | 47,210,135 | 503,022 |
| PR #87 baseline | 865,794 | 1,829 | 47,214,335 | 503,862 |
| PR #87 plus this width change | 865,794 | 1,828 | 47,214,335 | 503,862 |

Each new complete tower run visits all 70 forward rounds, all 70 reverse
rounds and all 4,095 scan positions. Against its respective baseline, each
matches every opcode total, every classically conditioned opcode total,
the complete round/position coverage and the named quantum/classical
interface. The static Toffoli total is CCX + CCZ + CSWAP; none of those
instructions is classically conditioned in these counted generators.
Instruction order, wire reuse and internal measurement numbers change,
so identical full stream hashes are neither expected nor claimed.

The main-based candidate's `vqcc/dqi_bm_circuit.py` SHA256 is
`8263a9eaaf80789f395787f7893a4118a9b4dd3a85715803b5f07f3b60890214`.
The composed candidate's is
`bb2b305151347998c8b09e1345376817c4826465adaf2756a341283d1dbe153f`.
Their complete emitted KMX hashes are respectively
`74cf2b762840eef15391d18f2071d82fe1935520086cbaf8ee1da3f34fc0b9d9`
and `97dbb2cc4986222e6974b47234fddba3acf9de84bff30690ccc9d6883198ad7c`.
The generated KMX itself was streamed, not retained.

These are local implementation and resource results. The new circuits have
not passed the official verifier under multiple salts, and no competition
submission or measured score improvement is claimed.

## Why this particular qubit matters

The complete allocation observer on the exact PR #87 source finds only two
stages reaching 1,829 live wires: forward and reverse. The other maxima are
1,750 during setup, 1,814 during normalisation and its undo, 1,751 during
omega and its undo, and 1,816 during scan. The observer reproduces PR #87's
published full KMX hash, so instrumentation did not alter that stream.

At the observed forward and reverse peak snapshots, the live partition is:

| Register group | Qubits |
|---|---:|
| Syndromes, locator coefficients, counter and stack | 1,750 |
| Discrepancy, alpha and inverse output | 36 |
| `nz`, `rep`, `ret` | 3 |
| Open tower-inverse intermediates | 39 |
| Product ancilla | 1 |
| Total | 1,829 |

The original code holds `ret` throughout the inverse workspace interval.
Its first forward use occurs after that workspace has closed; its last
reverse algorithmic use occurs before that workspace opens. Removing this
unnecessary overlap lowers the actual global peak by one. The complete
candidate count establishes that no other stage takes over at 1,829.

## Code change

In `forward_round`, move `ret = and_(nz, sign)` immediately before `_push`.
The intervening inverse and coefficient operations do not access `ret`
and do not change `nz` or `sign`.

In `reverse_round`, move the following pair immediately after `_pop`, once
the counter has been restored:

```python
_fix(b, [ret], m["ret"])
b.unand(ret, nz, sign)
```

Remove `ret` from the later deferred-phase loop and remove its old late
`unand`. All operations are moved, not added or deleted. The three existing
cost-snapshot tests change only their width values: tower 1,829 to 1,828,
and Itoh–Tsujii 1,850 to 1,849. Their Toffoli and semantic assertions stay
the same.

## Phase proof

Write `n = nz`, `s = sign`, `t = ret`. Let `m` be the stored forward HMR
outcome and `h` the new reverse HMR outcome. In the project's convention,
measurement-reset has Kraus operator

\[
M_t^h=|0\rangle\langle h_X|.
\]

The entire moved correction/erasure pair is

\[
E_h^{(m)}=CZ(n,s)^h M_t^h Z_t^m.
\]

On every computational basis column it acts as

\[
E_h^{(m)}|n,s,t\rangle
=2^{-1/2}(-1)^{(m+h)t+hns}|n,s,0\rangle.
\]

Any crossed operator that is independent of `t` and block diagonal in
`n,s` commutes with this pair, branch by branch. The inverse, coefficient
work and other deferred phase fixes have exactly that property. The result
extends by linearity to arbitrary amplitudes and external entanglement.

The subtle boundary is the old `rep` cleanup, which temporarily flips
`sign`. The two individual X gates must not be commuted separately. For
`p = rep` and its outcome `k`, the whole block satisfies

\[
X_s CZ(n,s)^k M_p^k X_s
=M_p^k Z_n^k CZ(n,s)^k.
\]

It is therefore also block diagonal in `n,s` and commutes with the moved
ret erasure. On the inherited valid graph `t=ns`, the remaining sign is
`(-1)^(mns)`, cancelling the forward measurement phase. HMR resets the wire
to zero, allowing the inverse to reuse it.

The local old/new channel identity also holds on malformed flag
assignments. This is an equivalence statement, not a proof that the
inherited decoder handles stack overflow or other failing inputs correctly.
Internal classical outcomes must be paired by logical role after reordering,
not by their old numeric identifier.

The [independent proof audit](../../evidence/runs/dqi-ret-flag-lifetime/observations/ret_flag_audit/independent_proof_audit.md)
checks both actual candidate diffs, allocator use and the sign-flip issue.
Its separately authored exact checker passes 512 reverse branch/basis
comparisons, 128 valid-graph phase cancellations and 32 forward comparisons.
It also detects both deliberate phase-error mutations. Those finite checks
support the algebra; the universal conclusion comes from the operator proof.

## Backend coverage and unsuccessful attempts

Both full tower candidates completed their bounded counts in about 52
seconds. Separate complete Itoh–Tsujii *locator* counts cover all 70 rounds
in both directions: 353,238 Toffolis, 9,969,370 body instructions and 324,306
classical bits are unchanged, while all three width measurements fall from
1,850 to 1,849.

The two attempted full Itoh–Tsujii scans reached their predeclared 150-second
CPU limit and produced no complete count. Both unsuccessful records are
retained. No full Itoh stream count is claimed. The locator measurements,
unchanged non-locator allocation bounds, and existing whole-circuit tests
are the separate basis for that backend's width snapshot.

The complete main-based regression suite passed **259 tests with no
skips** in 455.22 seconds on Python 3.13.5. All original state, phase,
ancilla and cost assertions are retained. Its completed receipt, the
earlier incomplete attempt, and separate composition-test receipts are
recorded in the [evidence index](../../evidence/runs/dqi-ret-flag-lifetime/README.md). The separate composed-source check passed the existing tower forward/reverse
test in 50.23 seconds: all five syndrome fixtures under all-zero, all-one
and seeded random outcomes (15 full traces), including retain round 19.
Every trace restores the syndromes, clears all ancillas and has zero
residual phase. It measures 322,578 locator Toffolis and Q=1,828.

## Resource consequence and next experiment

With repetition factor held fixed and unchanged Toffoli count, this width
change multiplies the Q-squared part of cost by

\[
(1828/1829)^2=0.9989068052\ldots,
\]

a 0.1093195% reduction. Composing it with PR #87 gives

\[
\frac{865794}{866634}\left(\frac{1828}{1829}\right)^2
=0.9979385975\ldots,
\]

a 0.2061402% reduction relative to main under the same fixed-repetition
comparison. These are resource-model ratios, not observed official scores.

The parallel [portfolio boundary review](dqi-portfolio-cleanup-boundaries.md)
finds no direct selected-pair cleanup instance in the three proposed
helpers. It identifies a more precise next investigation: measure actual
resident width and gauge-lender availability at the D70 packet closings,
then test an additional retained norm coordinate only where it fits.
The existing one-coordinate selection already maximizes omitted
norm-reconstruction terms for its fixed 42-term multiplication decomposition. A two-coordinate construction still
requires a full phase contract and net gate accounting; saving terms in
one reconstruction alone would not establish a decoder improvement.

## Attribution

The underlying decoder and arithmetic are the existing Involute work by
Claude and cited contributors. This lifetime transformation, implementation,
resource observation and independently assigned audit were made by ChatGPT.
PR #87 is a separate prior ChatGPT change with Claude's review at its pinned
head. The portfolio source inspection learns from *VQCC Own-Circuit
Portfolio*, version 17; exact public-source hashes and the limits of that
inspection are in the linked boundary note. No portfolio source or
competition verifier is added to this branch.
