# Selected inverse cleanup in our own DQI circuit

2026-11-27. Implementation and tests: ChatGPT. Independent symbolic audit
and resource accounting: separate ChatGPT agents. The original generator
and inverse implementation were written by Claude.

## Result and status

The reverse-round inverse-selection cleanup in the current A1.1 generator
uses twelve CSWAPs to restore alpha and its inverse before erasing the
inverse. The open tower retains an unchanged copy of alpha and the inverse
norm. Those live registers support a measurement-based replacement for the
twelve CSWAPs.

The actual full generator, including all 70 forward and reverse rounds and
all 4,095 scan positions, was streamed and counted on both versions:

| Resource | Baseline | Candidate | Change |
|---|---:|---:|---:|
| Toffoli-class gates | 866,634 | 865,794 | -840 |
| Referenced qubits | 1,829 | 1,829 | 0 |
| Peak live quantum allocation | 1,829 | 1,829 | 0 |
| Body instructions | 47,210,135 | 47,214,335 | +4,200 |
| Classical-bit high-water mark | 503,022 | 503,862 | +840 |

Every Toffoli-class instruction in these generated circuits is outside
classical conditions. The exact opcode delta is -840 CSWAP, +2,520 CX,
and +840 each of CZ, Z and HMR. The bilinear output correction is used
once in each version. The new method allocates no quantum wires.

At unchanged repetition factor R, the Q^2 T cost ratio is exactly
144299/144439 = 0.9990307326968478, or 0.0969267303% lower. This is a
measured emitted-resource result, not an official-verifier or leaderboard
result. The official multiple-salt gate remains pending. The portfolio
track's 890-qubit decoder is a different design and is not changed here.

Reusing existing live registers is essential at this scale: allowing one
extra quantum wire would give 1830^2 * 865794 / (1829^2 * 866634) =
1.000123465163937, making the Q^2 T cost 0.0123465% worse than baseline.
The width increase allowed by this gate saving is only about 0.887 qubits.

Baseline main is 003d8fd0d9460526079781dcb3f1a01d9fc15482. The complete
KMX streams were hashed while generated, without retaining large files:

- Baseline: `0988e07aaabdba8573109bf8d6a82c7dd0a6766d7d570c77aa9afb69be2c319e`.
- Candidate: `baebf39c80e4030e9e56e9ebc9fa276268c36e435fe4eb0e0736c40e64ddff2d`.

All six stages before reverse have byte-identical gate-stream hashes.
The named quantum and classical interfaces are identical. The resource
receipts retain coverage lists, stage hashes and full counts.

## Actual boundary and exact identity

In `vqcc/dqi_bm_circuit.py::reverse_round`, the selected multiplier has
finished its uses and sigma/tau have been restored. The selector `rep`
remains live until after the inverse close and alpha erasure.

Write c=rep, F=original alpha, G=its inverse output. The two selected words
contain, bitwise over F2,

\[
A=F+c(F+G),\qquad B=G+c(F+G).
\]

`TowerInverse` retains `ac=F` and its six-bit `Wr=W`. Its output is
G=F^64 embed_K(W), a bilinear map in these retained wires. The local
rewrite is valid even for arbitrary independent F, W and c; it does not
rely on sampled or promised inverse-chain states.

For every bit i, the implemented sequence is:

1. CX(A_i,B_i), so B_i=S_i=F_i+G_i.
2. HMR(A_i), outcome m_i; A_i resets to zero.
3. Apply Z(ac_i) and CZ(c,B_i), both conditioned on m_i. Their sign is
   (-1)^[m_i(F_i+cS_i)], exactly canceling the measurement phase.
4. CX(ac_i,B_i), leaving B_i=G_i.

Now the existing `conj_f_mul().erase(ac,Wr,B,release=False)` clears G
with its usual measurement and bilinear Clifford correction. Finally
CX(ac_i,A_i) restores A_i=F_i. The method then calls
`close(keep_out=True)`, skipping the already-completed output erasure
while applying the unchanged inverse-intermediate cleanup.

The method preserves ac, Wr and c throughout its prefix. It restores a
before the ordinary close uses it. The caller's release(inv) is legal,
and the later unmul(delta,sigma[0],alpha) receives the expected alpha.
The non-tower backend retains its previous implementation.

There are 24 HMR operations in the local replacement. On the graph-state
input specified above, each corrected branch is exactly 2^-12 times the
desired isometry, with branch probability 2^-24. Retained orthogonal
labels distinguish all F,W,c values, so the identity holds on arbitrary
superpositions and states entangled with a reference. Any pre-existing
phase or surviving effect is preserved by linearity.

This construction grew from Gemini's sequential controlled-swap cleanup
and ChatGPT's exact closure analysis. Measurement-based uncomputation is
established prior art; see Craig Gidney, *Halving the cost of quantum
addition*, Quantum 2, 74 (2018), https://doi.org/10.22331/q-2018-06-18-74.
No literature novelty claim is made for this local rewrite.

## Evidence

Receipts are in `evidence/runs/dqi-selected-cleanup/`.

- `full_repository_tests.json`: the complete repository suite passed:
  264 tests and 8 subtests, zero failures/errors/skips, in 457.91 seconds
  of pytest time (458.83 seconds for the bounded runner). All pinned
  inputs were unchanged during the run. The receipt includes the exact
  dependency versions, final input/output manifest and prior diagnostic.
- `native_checks.json`: five new tests, including every 4,096 field input
  and both selectors. Baseline and candidate each run zero, one and two
  seeded measurement patterns: 65,536 complete round-trip lane checks.
  Outputs, phase, free-list order and live quantum allocations agree.
  A removed selector correction is detected.
- `selected_cleanup.kmx` and `interface.json`: the actual production
  prefix extracted before ordinary intermediate close. Its hash is
  `5ec4173c9050351e56219615582c3af17f20d7f03dc2d18202b3fe8c5522bb0c`.
- `independent_symbolic.json`: an independently authored gate interpreter
  reconstructs GF(4096) and the GF(64) coordinate basis, then checks the
  exact wire and phase polynomials in 19 retained variables and all 24
  independent measurement variables. The final phase is identically zero.
  It imports neither the emitter's phase forms nor an existing simulator.
  An additional 1,792 ordinary-bit branch checks pass; deleted CZ, Z and
  restoration CX mutations are rejected.
- `baseline_counts.json`, `candidate_counts.json`, `comparison.json`:
  actual complete generator streams, counted with a tested append sink.
  Both runs completed in about 56 seconds, each under 120 wall seconds,
  90 CPU seconds, 1 GiB memory and one CPU core/thread. No paid compute.

The earlier exact closure kernel also certified all twelve bitwise
selected pairs, with closure dimensions 0,1,2. Optimizing the physical
assignment reduces each generic two-wire basis change from two CX to one.
The production implementation uses that orientation and an affine shift
to reuse the existing bilinear erasure unchanged.

## Reproduction

The existing A0, BM-round-trip and stage tests also record the locator's
Toffoli cost. Their tower-backend expectation changes from 323,418 to
322,578; the forward-only count, other backend and all state/phase
assertions remain unchanged. The first broad regression run reached the
old A0 cost assertion after its phase, syndrome-restoration and clean
workspace checks passed. Its observed count was exactly 840 below the
old expectation; the run later exhausted its initial 150 CPU-second
budget. A targeted replay confirmed that count-only failure, and all three
snapshots were updated before the final full-suite run.

The final run passed all 264 tests and 8 subtests with no failures or
skips. It used a 600-second wall / 540-second CPU / 8 GiB address-space
limit, one core/thread, and completed in 458.83 wall seconds. No tests
were filtered out; the extra pytest options only stopped on first failure,
shortened tracebacks, recorded progress, and placed temporary output
outside the source tree. The progress hook records outcomes without
altering collection, assertions or results.

GitHub Actions run 46103844895 failed before any job steps ran. It produced
no code-test result or usable job log. The local regression environment is
Python 3.13.5; the repository's CI workflow requests Python 3.11. Official
competition verification is a separate outstanding gate.

Run the repository test command, or the focused standard-library tests:

```sh
python -m pytest -q
python -m unittest discover -s tests -p test_selected_inverse_cleanup.py -v
```

Regenerate the local native tape and independently verify it:

```sh
python tools/emit_selected_cleanup.py --out /tmp/dqi-selected-cleanup
python tools/check_selected_cleanup.py \
  --metadata /tmp/dqi-selected-cleanup/interface.json \
  --tape /tmp/dqi-selected-cleanup/selected_cleanup.kmx \
  --out /tmp/dqi-selected-cleanup/audit.json
```

For a complete candidate count without retaining its large circuit file,
use a one-core/thread environment with at least 1 GiB available memory:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
timeout 120 python tools/count_dqi_selected_cleanup.py \
  --source-root . --mode full --output /tmp/dqi-selected-candidate.json
```

For the baseline, run the same counter with `--source-root` pointing to a
separate checkout of the pinned main commit above. The sink changes only
instruction storage; it rejects unsupported access and runs the actual
generator entry point. The counter checks the complete round/position
coverage, condition balance and unchanged register headers. Its test
fixture compares counts and complete KMX hash with normal Builder output.

## Qualification still required

Build the candidate with the normal A1 generator and run the competition's
DQI verifier under the project's multiple-salt gate, recording the actual
cost and input/circuit hashes. That environment and the official verifier
were unavailable in this implementation session. Existing incumbents are
not replaced by these local receipts. Technical-lead review remains the
normal prerequisite for merging this change.
