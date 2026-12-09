# PR87 composition integration attempt

## Outcome

**Incomplete: zero whole-circuit traces completed. No passing composition
integration claim is supported by this attempt.**

The child process received SIGKILL (exit status -9) after 19.993893 seconds.
The provenance runner classified the run as `resource-limit`; its residual
risk explicitly says that SIGKILL cannot identify a CPU hard-limit event
versus an external kill. The termination occurred well before the declared
180-second wall and 150-second CPU caps on one core. The available evidence
does not establish the cause. It is not a circuit assertion failure or a
demonstrated counterexample.

The last progress checkpoint recorded CPU affinity `[2]`, zero enumerated
fixtures, and zero completed simulator calls. The test builds/parses the
full forward/reverse tape before requesting its fixture list. JUnit was not
produced. The partial `report.json` retains its last `running` status; the
final `manifest.json` is the authoritative termination record. No rerun or
reduced test was substituted.

## Exactly what was attempted

Selected existing test:

```text
tests/test_dqi_bm_circuit.py::test_forward_then_reverse_restores_everything[tower]
```

The test was fetched from private repository `jasonelias144-svg/Involute`,
commit `e7216f76fb07191dbe3dd93e416f333b4a0e4212`:

- Git blob: `2a52acb240f66b3f80c9d5a90098d7d243b1bb76`.
- Saved original SHA256: `6ff510a9e0bddeaa39c85c84194318a2853bf82abecead60a9db9de56f089fba`.
- Test patch: only the tower width snapshot `1_829` becomes `1_828`.
- Patched SHA256: `5bf194640d1a0bfea62f32146b069653b93945905b682f57a879a7efaed0a827`.

The intended scope was the original five deterministic syndrome fixtures
(weights 0, 5, 30, 35 and a weight-25 case containing a retain round), each
under random, all-zero and all-one measurement outcomes: fifteen complete
70-round forward/reverse traces. The assertions check preserved syndromes,
zero ancillary registers, zero residual phase modulo 2, 322,578
Toffoli-class gates and width 1,828. **None of those fifteen traces completed
in this attempt.**

The combined BM candidate was unchanged:
`bb2b305151347998c8b09e1345376817c4826465adaf2756a341283d1dbe153f`.
Missing unchanged `dqi_bm.py` and `kmx.py` were copied byte-for-byte from the
parent worktree into the isolated combined candidate. No parent worktree
file or production source was edited.

## Provenance and bounds

The contract was written before execution. It declared CPython 3.13.5,
pytest 9.2.0, NumPy 2.5.5, CPU core 2, one numerical thread, 180 seconds
wall time, 150 seconds CPU time, 4 GiB address space and 1 MiB output. The
observer wrapper recorded existing helper outputs and simulator results
without changing their arguments or return values.

All fourteen declared input hashes were unchanged before/after execution.
The failed-run evidence manifest validated successfully. Manifest
validation authenticates the record structure and pinned files; it does
not convert an incomplete run into a passed test.

Artifacts under this directory:

- `contract.json`: predeclared scope, seeds, versions and limits.
- `input_pins.json`: original GitHub test identity and exact source hashes.
- `base_test_dqi_bm_circuit.py`: fetched original test.
- `test_width_snapshot.patch`: sole test modification.
- `run_existing_test.py`: bounded-run wrapper and non-mutating observers.
- `run-001/manifest.json`: validated termination record.
- `run-001/report.json`: last partial checkpoint.
- `run-001/stdout.txt` and `run-001/stderr.txt`: preserved empty logs.

There is no `junit.xml`, and the manifest explicitly records it as missing.

## Consequence

The independent universal local scheduling proof is unchanged. The planned
additional finite check of the combined allocator/measurement-number
integration remains open. Any new attempt should receive a new output
directory and predeclared contract; this failed attempt should remain
preserved.
