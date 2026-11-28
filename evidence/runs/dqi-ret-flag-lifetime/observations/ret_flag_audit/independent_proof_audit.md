# Independent audit: DQI ret-flag rescheduling

## Verdict and exact claim

**Verdict: proved as written for the local scheduling change at the pinned
candidate sources below. No correctness blocker found.**

Moving the forward `ret = and_(nz, sign)` to immediately before `_push`, and
moving the reverse pair `_fix([ret], m["ret"])`; `unand(ret, nz, sign)` to
immediately after `_pop`, preserves the logical quantum channel. More
precisely, each conditioned Kraus operator is unchanged after consistently
renaming internal measurement outcomes and clean workspace wires. This holds
for arbitrary input amplitudes and external reference entanglement. The
reverse scheduling identity itself does not require `ret = nz * sign`; that
graph relation is required only to interpret the erasure as ideal cleanup of
the inherited valid round state.

Both reviewed candidates implement exactly this change. The main candidate
uses the original inverse close. The combined candidate uses PR87's selected
inverse close. The proof covers both because neither intervening inverse
implementation uses `ret` or changes `nz` or the counter sign.

This audit does **not** prove the full decoder, global allocated width, the
stack-overflow branch, score, or official verifier acceptance. It proves the
specified local rewrite relative to the inherited circuit. Full emitted-tape
resource and integration checks are separate evidence.

## Source identity and independence

Project root for all paths is
`/workspace/scratch/39d59d4c6bfd/next_circuit`.

| Role | Project-relative file | SHA256 |
| --- | --- | --- |
| Main baseline | `own_width_audit/baseline/vqcc/dqi_bm_circuit.py` | `711a4db8419549756da7c5fb00f824c8893c56718f5df86c1e9ac8f2d2fa01a1` |
| Main candidate | `worktree/vqcc/dqi_bm_circuit.py` | `8263a9eaaf80789f395787f7893a4118a9b4dd3a85715803b5f07f3b60890214` |
| PR87 baseline | `own_width_audit/source/vqcc/dqi_bm_circuit.py` | `9e3faf2cb60bca83e9435bb16ec53078bdd12fa5874145eda99f1ec9697e9069` |
| Combined candidate | `combined_candidate/vqcc/dqi_bm_circuit.py` | `bb2b305151347998c8b09e1345376817c4826465adaf2756a341283d1dbe153f` |
| Builder semantics | `own_width_audit/source/vqcc/build.py` | `49011f2dc33e5478ff3245d4d0e411174ade9dab6f22c4199fae52ea686cddf2` |

The auditor read the source, the two complete candidate diffs, the relevant
inverse/cleanup implementations, and Builder allocation/measurement code.
The algebra and small checker were authored independently, without reading
other agents' proofs or helper code. No production source was edited by this
audit. There were no remote writes or official-verifier runs.

## Interface and measurement convention

Write `n = nz`, `s = sign`, `p = rep`, and `t = ret`. Let `m` be the stored
forward measurement outcome for `ret`, `h` the outcome of its reverse HMR,
and `k` the outcome of reverse `rep` HMR. All are bits. Other live data and
any inaccessible reference system are denoted by `R`.

Builder's `and_` allocates a zero wire and applies CCX. Its `unand(t,n,s)`
applies HMR to `t`, applies CZ(n,s) conditioned on that outcome, and releases
the reset wire. Under the inherited HMR convention,

\[
M_t^h=|0\rangle\langle h_X|,
\qquad M_t^h|v\rangle=2^{-1/2}(-1)^{hv}|0\rangle.
\]

The audit assumes distinct live logical wires, clean allocated workspace,
and correct operation of the unchanged allocator and primitive gates. It
does not assume that correlated controls are classical mixtures: all claims
are linear-operator statements and allow coherent superpositions.

## Forward move

Between the old AND site and `_push`, the source computes `alpha` and `inv`,
performs selections controlled by `rep`, and updates locator coefficients.
It does not access `ret`, `nz`, or `sign`. In a logical-wire presentation,
every intervening Kraus operator therefore acts as the identity on
`(n,s,t)` and commutes with `CCX(n,s,t)`.

The earlier allocation of a zero `t` can be replaced by a later allocation:
the unused zero wire is a product factor, and intervening fresh workspace
can be consistently renamed. Correlation of `rep` or other data with `n,s`
does not change the operator commutation. At `_push` both schedules have
exactly the same state, including phases and the flag `t = ns`. The
remainder of the forward round is unchanged.

## Reverse move: exact branchwise argument

The entire moved pair has Kraus operator

\[
E_h^{(m)}=D_{n,s}^{h}M_t^h Z_t^m,
\qquad D_{n,s}=CZ(n,s).
\]

On every computational basis column, including invalid flag assignments,

\[
E_h^{(m)}|n,s,t\rangle
=2^{-1/2}(-1)^{(m+h)t+hns}|n,s,0\rangle.
\]

Let `B_y` be any intervening conditional operator which does not access `t`
and preserves the computational labels `n,s`. It may apply nontrivial
operations or measurements to `R`, controlled coherently by `n,s`:

\[
B_y=\sum_{n,s}|n,s\rangle\langle n,s|\otimes B_{n,s,y}.
\]

Then, directly on basis columns and therefore by linearity,

\[
B_yE_h^{(m)}=E_h^{(m)}B_y.
\]

No relation between `t,n,s` was needed. Equality for each complete outcome
tuple implies the same outcome probabilities and quantum channel, including
external references, after role-based relabelling of outcomes.

### Why the source's whole intervening block meets the condition

Opening the inverse, selecting `alpha`/`inv`, fixing all other deferred
phases, undoing locator updates, closing the inverse, and erasing `alpha`
never access `t`. They leave `n,s` unchanged. In particular, the deferred Z
on `nz` is diagonal and commutes with the moved pair. Shared control `rep`
and any entanglement with the flags are harmless.

The only apparent exception is the old final `rep` cleanup:

```python
x(sign)
unand(rep, nz, sign)
x(sign)
```

One must commute across this **whole block**, not assert that CZ(n,s)
commutes with either individual X(s). For fixed outcome `k`, its operator is

\[
P_k=X_sD_{n,s}^{k}M_p^kX_s
=M_p^k Z_n^kD_{n,s}^{k},
\]

because `X_s D_{n,s} X_s = Z_n D_{n,s}`. Thus the complete `rep` cleanup is
also diagonal in the surviving labels `n,s`, acts trivially on `t`, and
commutes with `E_h^(m)`. This resolves the shared-control/sign-flip issue
without any computational-basis-only assumption.

The ret deferred Z has no intervening `t` use to obstruct moving it. Moving
that Z together with the HMR/CZ erasure is essential: omitting it leaves the
old measurement phase on valid inputs.

## Valid graph state and counter restoration

On an inherited valid reverse-round boundary, the reconstructed flags match
the forward branch. The counter undo happens before the new erasure site.
For an 8-bit counter `D`, forward update and its inverse are exactly

\[
D'=(D\mathbin{\oplus}(255p))+1\pmod {256},
\qquad
D=(D'-1)\mathbin{\oplus}(255p).
\]

The decrement and controlled bitwise complement therefore restore the old
sign, including modular endpoint values. Correct identification of `p` as
the original branch remains an inherited round invariant; the rewrite does
not modify that identification. `_pop` then changes only stack data and its
own temporaries, reading `ret` as a control. It does not change `n,s,t` as
computational labels. Any phases left by preceding operations are allowed
in the general commutation argument.

Consequently, on the inherited valid graph `t=ns`,

\[
E_h^{(m)}|n,s,ns\rangle
=2^{-1/2}(-1)^{mns}|n,s,0\rangle.
\]

The forward HMR had supplied the same sign `(-1)^(mns)`, so the deferred
phase is cancelled. The correction removes the fresh HMR phase for either
`h`. This identity holds termwise for arbitrary amplitudes and arbitrary
reference states. Similarly the valid `rep=n(1+s)` relation makes its own
unchanged cleanup phase-free. The two flag erasures can therefore be
scheduled in either order with the source's complete sign-flip block.

## Measurement records, allocator reuse, and failure scope

The moved HMR receives a different numeric classical-bit identifier because
it occurs earlier. Comparison must pair outcomes by logical operation,
updating their uses consistently. It must not require identical integer
bit numbers or the same random-stream assignment in chronological order.
The moved deferred correction continues to read the stored `m["ret"]`.
Within the crossed BM/inverse routines, there are no `release_bits` calls;
new outcome identifiers cannot overwrite still-live deferred bits through
this move. Outer bit-pool recycling remains subject to its existing
lifetime contract.

HMR resets `t` to exactly zero on every branch, even before assuming the
graph relation. Early release therefore satisfies Builder's clean-wire
requirement. Subsequent inverse allocation may reuse that physical wire.
This is valid logical workspace reuse, not a later use of the erased flag.
All live controls remain separately allocated. Early measurement can leave
correlations with its classical outcome on invalid graph inputs, but the
Kraus commutation identity already preserves those correlations.

The baseline explicitly leaves stack overflow unhandled. No claim that an
overflowed or malformed state decodes correctly follows from this audit.
The local old/new schedule equality remains valid even if the graph
relation fails at the cut; therefore the rewrite introduces no additional
algorithmic validity assumption and does not repair any inherited failure.

The gate-emitting operations are moved, not added. The live logical `ret`
wire is absent from the crossed inverse interval. A one-wire reduction in
that interval does not by itself establish a one-wire reduction in the
maximum over the entire decoder; that requires the separate full allocation
measurement.

## Bounded independent exact check

The predeclared contract is `ret_flag_audit/contract.json`. The checker is
`ret_flag_audit/check_flag_schedule.py`; it imports no project simulator and
uses exact bits, exact sign exponents, and a count of HMR normalization
factors. Its payload is CX(rep,x), followed by CZ(nz,x) under a classical
bit. This tests shared coherent controls and phases on a five-register
fragment. It does not stand in for the arbitrary-channel proof above.

The completed run used CPython 3.12.14, no randomness, one core/thread, a
15-second wall cap, a 10-second CPU cap, a 256-MiB address-space cap, and a
256-KiB output cap. Results in `ret_flag_audit/run-001/report.json`:

| Check | Result |
| --- | --- |
| Every reverse branch/basis-column comparison | 512/512 agree exactly |
| Valid graph phase cancellation, including inherited forward ret phase | 128/128 agree exactly |
| Every forward branch/basis-column comparison | 32/32 agree exactly |
| Deliberately omit moved deferred Z | Detected in 128 comparisons |
| Deliberately use inverted-sign ret correction | Detected in 128 comparisons |

The run's evidence manifest validated successfully with status `completed`.
The manifest pins both candidate sources and both baseline sources, while
explicitly recording that the checker does not import them. The assertion
and results were inspected. These finite results support the flag algebra;
the universal conclusion rests on the branchwise operator proof.

## Required integration boundary

This audit approves only the two pinned source diffs. A changed candidate
requires checking its diff against the stated interface obligations.
Before a resource or performance claim, verify the complete generated
circuit's peak and the relevant local project checks. The audit neither
waives nor performs any independently required official gate.
