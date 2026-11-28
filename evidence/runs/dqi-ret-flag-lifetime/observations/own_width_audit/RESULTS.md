# Retain-flag lifetime audit: final resource results

Date: 2026-11-28. Private project evidence for `jasonelias144-svg/Involute`.

## Result

The retain-flag scheduling change reduces the complete tower circuit from **1,829 to 1,828 qubits**, measured as allocated width, peak live allocation, and referenced width. It preserves every per-opcode count, the named quantum and classical interfaces, and complete generation coverage. It works both on original main and when combined with PR87's selected inverse cleanup.

| Source / scope | Width before → after | Toffoli-class before → after | Body instructions before → after | Classical bits before → after |
|---|---:|---:|---:|---:|
| Main, complete tower circuit | 1,829 → 1,828 | 866,634 → 866,634 | 47,210,135 → 47,210,135 | 503,022 → 503,022 |
| PR87, complete tower circuit | 1,829 → 1,828 | 865,794 → 865,794 | 47,214,335 → 47,214,335 | 503,862 → 503,862 |
| Main, complete Itoh–Tsujii locator only | 1,850 → 1,849 | 353,238 → 353,238 | 9,969,370 → 9,969,370 | 324,306 → 324,306 |

The tower runs emitted all 70 forward rounds, all 70 reverse rounds, and all 4,095 scan positions. The Itoh–Tsujii locator runs emitted all 70 forward and all 70 reverse rounds, with zero scan positions. All three comparisons have equal conditioned and unconditioned opcode totals as well as equal aggregate totals. Exact before/after rows for each opcode are in `comparison_run/comparison.json`.

At unchanged repetition factor, the width change alone multiplies the static Q²T cost by `3341584 / 3345241`, a **0.109319478% reduction**. Combining it with PR87 multiplies original main's static cost by `482187229616 / 483183264799`, a **0.206140249% reduction**. These are derived resource ratios, not observed competition scores.

## What changed and why it is valid

The original forward round creates `ret = nz AND sign` before the inverse workspace reaches its peak. The revised schedule creates `ret` immediately before `_push`, after that workspace closes. In the reverse round, `ret` is no longer needed after `_pop`; the revised schedule applies its deferred measurement phase correction and erases it there, before reopening the inverse workspace.

The mathematical generator still emits the same number of instructions of each opcode. The order and physical wire reuse change, so the exact KMX stream hashes appropriately differ.

`AUDIT.md` contains the original source audit, exact peak attribution, and the phase-sensitive commutation argument. The deferred Z correction must move together with retain erasure. The temporary sign flips surrounding replacement-flag erasure must be treated as a complete block: commuting through either X in isolation would be invalid. That complete block is diagonal in the retained controls and resets a different target, so the corrected retain erasure commutes with it for each measurement outcome, including on superpositions entangled with other registers.

The original PR87 peak observation streamed the complete generator without changing its KMX hash. Only forward and reverse locator phases reached 1,829; the next largest observed phase was scan at 1,816. The original `AUDIT.md` is retained as a pre-implementation proposal; this note records the subsequent candidate measurements.

## Itoh–Tsujii qualification

Two full Itoh–Tsujii attempts were made under separate predeclared contracts. Both reached their 150 CPU-second limit and exited with SIGXCPU, status `resource-limit`. Neither produced a complete count receipt. Their manifests, output, and contracts are preserved in `counts_itoh_baseline/`, `counts_itoh_width/`, and `contracts/`.

The successful follow-up establishes the **complete locator** width reduction from 1,850 to 1,849. It does not establish a complete Itoh–Tsujii A0 Toffoli total. No such total is claimed here.

Source lifetime bounds on unchanged nonlocator phases support 1,849 as the revised whole-circuit width: with 1,750 persistent wires, normalise/unnormalise use at most 1,835 total, scan at most 1,833, and omega/unomega at most 1,751. For the scan bound, the root chain uses 11 wires, the held Itoh inverse uses 60, and the masked field value uses 12; inverse construction peaks below their combined maximum. Field-position advances are linear operations with no quantum allocation. This is a source argument combined with a complete locator measurement, not a completed full Itoh stream measurement.

## Pinned sources

Original main: `003d8fd0d9460526079781dcb3f1a01d9fc15482`.
Original PR87: `e7216f76fb07191dbe3dd93e416f333b4a0e4212`.

All paths below are relative to the enclosing `next_circuit/` directory.

| Source root | Role | `vqcc/dqi_bm_circuit.py` SHA256 |
|---|---|---|
| `own_width_audit/main_source/` | Original main reconstruction | `711a4db8419549756da7c5fb00f824c8893c56718f5df86c1e9ac8f2d2fa01a1` |
| `own_width_audit/source/` | Exact original PR87 source | `9e3faf2cb60bca83e9435bb16ec53078bdd12fa5874145eda99f1ec9697e9069` |
| `worktree/` | Main plus retain scheduling change | `8263a9eaaf80789f395787f7893a4118a9b4dd3a85715803b5f07f3b60890214` |
| `combined_candidate/` | PR87 plus retain scheduling change | `bb2b305151347998c8b09e1345376817c4826465adaf2756a341283d1dbe153f` |

The original main `gf_tower.py` SHA256 is `7c05dba9435c72259d7db2bc703c4f4238dc42a5feb56caf31952b094331e15d`; PR87's is `7f7d9c329abbf84eb4cb336c1b4cddf7870af46f3fb025dcabb971f723f4f97a`. The main candidate changes only the BM production module. The combined candidate retains PR87's tower module.

`all_source_blobs.json` records fetched source Git blob identities and SHA256 hashes. `comparison_run/comparison.json` records the 34 distinct source/counter paths used by the six count runs and their SHA256 hashes. Individual manifests pin all execution inputs and confirm they remained unchanged. The scratch execution roots were not Git checkouts; source provenance comes from these exact file hashes and the repository reconstruction map, rather than a manifest-level working-tree commit.

## Reproduction and publication inventory

Preserve these paths under `own_width_audit/`:

- `RESULTS.md`, `AUDIT.md`, `all_source_blobs.json`, and `source_manifest.json`.
- `count_full_backends.py`: the actual-stream counter, adapted from the published selected-cleanup counter only to select tower or Itoh–Tsujii and full or locator mode. It does not change the production generator.
- `compare_counts.py`: exact before/after assertions and ratio calculation.
- `contracts/`: the two complete tower contracts, two complete Itoh attempt contracts, two Itoh locator contracts, and the comparison contract.
- `counts_main_width/`, `counts_combined/`, `counts_itoh_locator_baseline/`, and `counts_itoh_locator_width/`: completed count JSON, bounded-run manifests, stdout, and stderr.
- `counts_itoh_baseline/` and `counts_itoh_width/`: preserved incomplete full attempts, including their resource-limit manifests and captured progress.
- `comparison_run/`: the comparison JSON, its bounded-run manifest, stdout, and stderr.
- `manifest_validation.json`: successful schema/provenance validation of all seven new manifests. Successful validation of a resource-limit record means it accurately records a failed attempt; it does not convert that attempt into a completed count.
- `source/evidence/runs/dqi-selected-cleanup/candidate_counts.json` and `baseline/evidence/runs/dqi-selected-cleanup/baseline_counts.json`: pinned complete PR87 and original-main baseline receipts.
- `observe_peaks.py`, `peak_contract.json`, and `run-001/`: original complete peak-attribution experiment and manifest.

The source reconstruction must also supply the eleven `vqcc` modules listed in each count contract at the corresponding source root. Original `source/`, `baseline/`, and `main_source/` copies remain available locally. Parent-owned `worktree/` and `combined_candidate/` contain the frozen candidate sources. Preserve their pinned BM versions when reconstructing; exact imported-file hashes are available in the manifests and comparison JSON.

Commands are recorded as argument arrays in each run's `manifest.json`; their working directory is the enclosing `next_circuit/` directory. Production counts used Python 3.12.14 and NumPy 2.3.5. Each counting run used one CPU core and one thread with a 2 GiB address-space limit. Tower counts completed in 51.78 and 52.35 seconds under 180 wall/150 CPU-second caps. Locator counts completed in 17.94 and 17.88 seconds under 90 wall/60 CPU-second caps. The comparison used 30 wall/20 CPU-second and 256 MiB caps.

No additional full Itoh run is required for this handoff. Resource counts do not establish state equivalence or official verifier acceptance. The parent task owns the independent proof review, full test suite, and any later submission gate. This audit made no production edits and performed no remote publication, merge, or competition job.
