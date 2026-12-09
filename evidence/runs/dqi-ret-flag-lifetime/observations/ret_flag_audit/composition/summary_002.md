# Successful serialized composition check: run-002

**Passed:** the exact existing PR87 tower forward/reverse integration test,
composed with the ret rescheduling candidate, completed all fifteen intended
whole-circuit traces. The evidence manifest validated with status
`completed`. No broader test was run by this agent.

## Exact passing scope

| Item | Observed result |
| --- | --- |
| Existing pytest case | `test_forward_then_reverse_restores_everything[tower]` |
| Pytest result | 1 passed, 0 failures/errors/skips |
| Pytest duration | 50.23 seconds |
| Runner duration | 50.467021 seconds |
| Syndrome fixtures | All 5 original deterministic fixtures |
| Retain fixture | Fifth fixture, retain round 19 |
| Outcome policies | Random, all-zero, all-one for each fixture |
| Complete traces | 15 |
| Forward/reverse rounds | 70 in each direction per trace |
| Allocated width | 1,828 in every trace |
| Toffoli-class count | 322,578 in every trace |
| Residual phase | 0 modulo 2 in every trace |
| Nonzero ancillary qubits | 0 in every trace |
| Input syndrome restoration | Verified by the unchanged existing test |
| Import isolation | All 9 project modules loaded from `combined_candidate` |
| Input identity | All 14 declared input hashes unchanged |

The source's first four fixtures have weights 0, 5, 30 and 35. Its fifth is
an existing deterministic search for a weight-25 case with a retain round.
All five returned fixtures and all fifteen actual simulator calls were
recorded by non-mutating observers. The recorded syndrome hashes and full
per-trace results are in `run-002/report.json`.

This is finite integration evidence. Random outcomes mean one seeded
outcome stream per fixture, plus the two constant streams; it does not
exhaust all measurement outcome strings or syndromes. The independent
operator proof supplies the universal local scheduling result. No claim of
full combined-suite coverage or official-verifier acceptance is made.

## Unchanged inputs

Combined BM candidate SHA256:
`bb2b305151347998c8b09e1345376817c4826465adaf2756a341283d1dbe153f`.

Test SHA256:
`5bf194640d1a0bfea62f32146b069653b93945905b682f57a879a7efaed0a827`.

This is the previously fetched test at PR87 commit
`e7216f76fb07191dbe3dd93e416f333b4a0e4212`, with only its tower width
snapshot changed from 1,829 to 1,828. No source or test changed for the
retry. The fresh wrapper differs only in its output directory; the fresh
contract records the authorized 8-GiB address-space cap and serialized
execution.

## Bounds and provenance

CPython 3.13.5; pytest 9.2.0; NumPy 2.5.5. The sole large project process
ran on core 2, with one numerical thread, a 180-second wall cap, a
150-second CPU cap, an 8-GiB address-space cap and a 1-MiB output cap.

- `contract_002.json`: predeclared scope, versions, seeds and limits.
- `input_pins_002.json`: exact source and test identities.
- `run_existing_test_002.py`: fresh wrapper, same existing test and observers.
- `run-002/manifest.json`: validated completed-run record.
- `run-002/report.json`: five fixture records and fifteen trace records.
- `run-002/junit.xml`: one passed test, no failures/errors/skips.
- `run-002/stdout.txt` and `run-002/stderr.txt`: preserved test logs.

Run-001, its inputs, partial checkpoint and failure manifest remain
preserved. Its concurrent SIGKILL supplied no passing coverage. This
separate serialized retry completed successfully; the prior kill's cause
remains unconfirmed.
