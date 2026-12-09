# Archived setup and command for composition run-001

This records the failed attempt. It is not an instruction to execute the
command again: `run-001` already exists and must remain immutable. The
wrapper also names `run-001` explicitly. A later authorized retry needs its
own wrapper/output path, contract and input pins.

## Setup

Project root: `/workspace/scratch/39d59d4c6bfd/next_circuit`.

1. Fetched `tests/test_dqi_bm_circuit.py` from
   `jasonelias144-svg/Involute` at
   `e7216f76fb07191dbe3dd93e416f333b4a0e4212` using the GitHub file-read
   connector. Its exact Git blob hash was verified as
   `2a52acb240f66b3f80c9d5a90098d7d243b1bb76` after saving.
2. Saved the fetched test as
   `ret_flag_audit/composition/base_test_dqi_bm_circuit.py`.
3. Saved the run copy as
   `combined_candidate/tests/test_dqi_bm_circuit.py`, changing only
   `"tower": (153_904, 322_578, 1_829)` to
   `"tower": (153_904, 322_578, 1_828)`.
4. Copied the two absent modules, `worktree/vqcc/dqi_bm.py` and
   `worktree/vqcc/kmx.py`, byte-for-byte to the corresponding paths under
   `combined_candidate/vqcc/`. Existing production files were untouched.
5. Created `input_pins.json`, the exact unified test patch,
   `run_existing_test.py`, and `contract.json` in this directory before
   launching. The wrapper chooses the combined source directory, disables
   automatic third-party pytest plugin loading, and selects only the tower
   round-trip test. Its observers pass arguments and results through
   unchanged while recording completed coverage.
6. Verified the interpreter as CPython 3.13.5, pytest 9.2.0, NumPy 2.5.5.
   CPU affinity available to the container was 0–8; this attempt selected
   core 2. The parent suite was concurrently using core 0.

## Exact launch command

Working directory: `/workspace/scratch/39d59d4c6bfd/next_circuit`.

```bash
taskset -c 2 /workspace/scratch/39d59d4c6bfd/next_circuit/test_environment/bin/python \
  /home/agent/.codex/plugins/cache/openai-curated-remote/mathbox/4.0.0/skills/computation-audit/scripts/run_experiment.py \
  --root /workspace/scratch/39d59d4c6bfd/next_circuit \
  --contract ret_flag_audit/composition/contract.json \
  --input combined_candidate/vqcc/__init__.py \
  --input combined_candidate/vqcc/build.py \
  --input combined_candidate/vqcc/dqi_bm.py \
  --input combined_candidate/vqcc/dqi_model.py \
  --input combined_candidate/vqcc/dqi_bm_circuit.py \
  --input combined_candidate/vqcc/gf_circuits.py \
  --input combined_candidate/vqcc/gf_bilinear.py \
  --input combined_candidate/vqcc/gf_tower.py \
  --input combined_candidate/vqcc/kmx.py \
  --input ret_flag_audit/composition/base_test_dqi_bm_circuit.py \
  --input combined_candidate/tests/test_dqi_bm_circuit.py \
  --input ret_flag_audit/composition/test_width_snapshot.patch \
  --input ret_flag_audit/composition/input_pins.json \
  --input ret_flag_audit/composition/run_existing_test.py \
  --output ret_flag_audit/composition/run-001 \
  --result ret_flag_audit/composition/run-001/report.json \
  --result ret_flag_audit/composition/run-001/junit.xml \
  --timeout 180 --max-output-bytes 1048576 \
  --max-memory-bytes 4294967296 --max-cpu-seconds 150 \
  --max-cores 1 --max-threads 1 \
  -- /workspace/scratch/39d59d4c6bfd/next_circuit/test_environment/bin/python \
  ret_flag_audit/composition/run_existing_test.py
```

The run's manifest validated with:

```bash
python3 /home/agent/.codex/plugins/cache/openai-curated-remote/mathbox/4.0.0/skills/computation-audit/scripts/validate_manifest.py \
  /workspace/scratch/39d59d4c6bfd/next_circuit/ret_flag_audit/composition/run-001/manifest.json \
  --root /workspace/scratch/39d59d4c6bfd/next_circuit
```

## Stop condition and subsequent coordination

Run-001 was SIGKILLed after 19.993893 seconds with no completed traces.
The parent subsequently reported that its concurrent full suite was
SIGKILLed at the same moment, after 190.76 seconds. This timing is
compatible with shared resource pressure; the mechanism is unconfirmed.

The parent directed a serialized full-suite rerun and instructed this agent
not to run the composition test concurrently. No composition rerun has
been performed. A later explicit followup can authorize a fresh serialized
attempt with unchanged test scope and separately recorded limits.
