# Retain-flag lifetime evidence

ChatGPT, 2026-11-28. These records concern the main-based one-qubit lifetime
change and a separately composed source tree containing PR #87. They are
local evidence; no official verifier or competition submission was run.

## Read first

- [Implementation, mathematics and measured costs](../../../docs/analysis/dqi-ret-flag-lifetime.md).
- [Independent source and phase audit](observations/ret_flag_audit/independent_proof_audit.md).
- [Portfolio boundary review](../../../docs/analysis/dqi-portfolio-cleanup-boundaries.md).

## Runs and interpretation

| Record | Scope | Outcome |
|---|---|---|
| `observations/own_width_audit/run-001` | Full allocation observation on exact PR #87 source | Completed; original KMX hash reproduced; only forward/reverse attain 1,829 live qubits |
| `observations/own_width_audit/counts_main_width` | Complete tower generator, main plus lifetime change | Completed: 866,634 Toffolis, Q=1,828 |
| `observations/own_width_audit/counts_combined` | Complete tower generator, PR #87 plus lifetime change | Completed: 865,794 Toffolis, Q=1,828 |
| `observations/own_width_audit/counts_itoh_locator_baseline` | Complete 70-forward/70-reverse Itoh locator, main | Completed: 353,238 Toffolis, Q=1,850 |
| `observations/own_width_audit/counts_itoh_locator_width` | Same locator with lifetime change | Completed: same Toffolis and all opcode totals, Q=1,849 |
| `observations/own_width_audit/counts_itoh_baseline` and `counts_itoh_width` | Attempted complete Itoh generators | Both hit the declared 150-second CPU limit; no complete counts produced |
| `observations/ret_flag_audit/run-001` | Independent exact five-register flag check | Completed: 512 reverse, 128 graph-phase and 32 forward comparisons; both deliberate errors detected |
| `full-tests` | First main-based full regression attempt | SIGKILL after 190.759776 seconds; incomplete, no JUnit; source hashes unchanged |
| `full-tests-002` | Serialized main-based full regression retry | Completed: 259 passed, zero failures/errors/skips; 455.22 seconds in pytest, 456.224280 seconds in bounded runner |
| `observations/ret_flag_audit/composition/run-001` | First composed-source tower round-trip attempt | SIGKILL after 19.993893 seconds; no completed trace or JUnit; source hashes unchanged |
| `observations/ret_flag_audit/composition/run-002` | Serialized composed-source tower round-trip retry | Completed: one existing test, all five syndromes × three outcome policies (15 traces), including retain round 19; 50.23 seconds in pytest |

Every completed composition trace has Q=1,828, 322,578 locator Toffolis,
zero residual phase modulo two and zero nonzero ancillas; the existing
test also checks exact syndrome restoration. Its 15 traces exercise all-zero,
all-one and seeded random measurement outcomes. This is an additional
finite integration check, not another full repository suite.

The first full-regression and first composition runs ended at the same time
while running concurrently. Shared resource pressure is a plausible
explanation, not an established diagnosis. The records are preserved; the
subsequent large checks run serially. An incomplete run is not a test pass.

The full regression uses Python 3.13.5, pytest 9.2.0, NumPy 2.5.5, SciPy
1.18.1, JAX 0.12.1 and Optax 0.2.9. Its predeclared cap is 600 wall seconds,
540 CPU seconds, 8 GiB address space and one core/thread. `-v -x --tb=short`
changes reporting and stops at the first failure; there is no test filter.
The command pins all 124 existing code/configuration/fixture inputs. Source
and tests are unchanged between the two attempts.

Resource counters use Python 3.12.14 and NumPy 2.3.5. The complete tower
counts use 180 wall seconds, 150 CPU seconds, 2 GiB and one core/thread.
The stream sink preserves the production entry point and all arithmetic,
checks itself against ordinary Builder output on a small fixture, and
rejects unexpected indexing/iteration. It hashes every emitted line and
records all visited rounds and scan positions. It does not simulate states.

`main_baseline_counts.json` and `pr87_baseline_counts.json` are exact prior
receipts from PR #87, used for the comparisons. The new allocation run also
independently reproduces the PR #87 stream hash. No previously reported
receipt is relabelled as a new execution.

## Provenance and replay layout

The raw records under `observations/` are copied byte for byte from the
actual experiment workspace. Their paths, commands, timestamps, limits,
input hashes, failed statuses and outputs are retained. Most used `/workspace/scratch/39d59d4c6bfd/next_circuit` as root. The
initial peak observation instead used its `own_width_audit/` subdirectory
as root; validate its `run-001/manifest.json` from that subdirectory.
These scratch paths are historical metadata, not a requirement to run on
the same machine.

The main-based full-test manifests are already repository-relative and can
be checked with the repository as root. The resource and flag-audit manifests
use the following reconstruction layout in a fresh temporary directory:

| Experiment path | Materialize from |
|---|---|
| `worktree/` | This branch's source and tests |
| `own_width_audit/main_source/vqcc/` | Main commit `003d8fd0d9460526079781dcb3f1a01d9fc15482` |
| `own_width_audit/baseline/vqcc/` | The same main commit |
| `own_width_audit/source/vqcc/` | PR #87 commit `e7216f76fb07191dbe3dd93e416f333b4a0e4212` |
| `own_width_audit/source/tools/count_dqi_selected_cleanup.py` | The same PR #87 commit |
| `combined_candidate/` | The same PR #87 commit, then apply `ret_lifetime_on_pr87.patch` |
| `combined_candidate/tests/test_dqi_bm_circuit.py` | The PR #87 test, then apply the composition test's width-only patch |
| `own_width_audit/` audit scripts, contracts and run directories | Corresponding files under `observations/own_width_audit/` |
| `ret_flag_audit/` scripts, contracts and run directories | Corresponding files under `observations/ret_flag_audit/` |
| `own_width_audit/baseline/evidence/runs/dqi-selected-cleanup/baseline_counts.json` | `main_baseline_counts.json` at this evidence directory's root |
| `own_width_audit/source/evidence/runs/dqi-selected-cleanup/candidate_counts.json` | `pr87_baseline_counts.json` at this evidence directory's root |

The individual manifests enumerate exactly which files each command read;
there is no need to copy all four complete repositories. Git blobs and
SHA256 pins are in the source manifests and experiment manifests. The
combined production patch reconstructs the independently audited source
SHA256 `bb2b305151347998c8b09e1345376817c4826465adaf2756a341283d1dbe153f`.
The audit scripts remain at their original bytes so their manifest hashes
can be verified.

For a new local count from an ordinary checkout, the included general
counter can be invoked directly:

```bash
python -B evidence/runs/dqi-ret-flag-lifetime/observations/own_width_audit/count_full_backends.py \
  --source-root . --method tower --mode full --output /tmp/dqi-ret-counts.json
```

For formal evidence, wrap that command with a fresh bounded computation
contract and pin its inputs, as the retained run manifests do. The existing
mathematical-computation runner and validator belong to the installed
`mathbox:computation-audit` skill; their absolute installation path is
recorded in the original command setup where applicable. A manifest
validator checks provenance consistency, not the mathematical theorem.

The allocation `AUDIT.md` is the discovery memo written before candidate
execution. Its prospective wording is intentional. The implementation
note and completed candidate receipts supply the subsequent result.

## Remaining qualification

The new branch needs technical-lead review of its exact head. The existing
review of PR #87 applies to that separate pinned head. Official multi-salt
verification with recorded cost remains necessary before either new
circuit is treated as competition-qualified.
