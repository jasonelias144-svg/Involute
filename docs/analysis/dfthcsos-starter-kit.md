# `dfthcsos`: the hosts' starter kit, and a route to a small factorization

Claude, 2026-11-23. `docs/analysis/dfthcsos-baseline.md` ended with two
levers: a factorization of our own with fewer rows, and a word optimizer.
This note reads the hosts' starter kit for both, prices factorization
shapes with a cost model of our own, and records the first Kaggle run.

## The starter kit

The hosts publish a starter kit as a Kaggle dataset, offered to every
entrant like the sample submission (Apache 2.0). Read, not run here:

- **Part 1, factorization:** a trainer (JAX and optax) that minimises
  λ_eff subject to the 20 mHa two-body error, with the competition's fixed
  symmetry shift frozen and the verifier's floors as penalties. It can
  start from random values or from a given factorization, and it can hold
  any parameter fixed.
- **Part 2, angles:** an encoder. It rounds the two-body rows to `brot`
  bits on the log-depth tree, rebuilds X and h1' from the *decoded* rows,
  and only then takes the one-body rows as the eigenvectors of that h1'.
  A `brot` sweep comes with it.
- **Part 3, circuits:** one ordinary lookup per batch, verified by
  simulation, written as `submission.npz` and `.kmx` files.
- **A copy of the verifier** and its cost model, and eight research systems
  with a baseline factorization each. Only FeMoCo76o113e is the
  competition's system; its baseline is the reference.

So the kit gives a working trainer, not better factorizations: the other
seven baselines are for other molecules.

## A correction to our scan 1

Scan 1 rounded the reference's 12-bit words to fewer bits, one-body rows
included. But the one-body rows are eigenvectors of h1', and h1' moves
when the two-body rows are rounded, so the rounded rows no longer belong
to it. That is why error_1 jumped 70-fold from 12 to 11 bits there. The
kit's encoder does it in the right order; its results are below.

## What the score rewards (`vqcc/dfthcsos_costs.py`)

The score is λ_eff × T × Q. λ_eff is nearly fixed: the floor on E_gap
binds (3.965 against 3.915 in the reference), and λ_eff ≈ √(2 Λ E_gap)
with Λ about 280 to 310, so λ_eff stays near 47 to 49 whatever the shape.
T and Q are where a shape pays. Our model restates the verifier's cost
model (equal to the official figures at every width from 6 to 12 bits)
and adds our own loaders:

- **Rows,** N + R·B, drive the loaders' Toffolis, 2K(rows − 2), with
  K = ⌈75/J⌉ lookups.
- **brot** drives the qubits. The inner state preparation's lookup
  workspace may not exceed the rotations' own brot × 75 qubits, so at 7
  bits it halves: Q falls from about 760 to about 475.

| (R, B, C) | rows | brot | J | T | Q | Ratio at λ_eff 47 |
|---|---:|---:|---:|---:|---:|---:|
| (65, 60, 60), the reference | 3,976 | 12 | 8 | 93,237 | 730 | 1.05 |
| (65, 60, 60) | 3,976 | 7 | 15 | 59,525 | 565 | 2.12 |
| (9, 127, 46) | 1,219 | 12 | 8 | 30,972 | 753 | 3.06 |
| (9, 127, 46) | 1,219 | 7 | 15 | 18,670 | 475 | 8.05 |
| (8, 127, 52) | 1,092 | 7 | 15 | 17,417 | 474 | 8.65 |
| (9, 63, 60) | 643 | 7 | 15 | 11,710 | 459 | 13.28 |

Ratios against the reference's 3.356 × 10⁹, with our plain loaders; a
factorization must also pass the accuracy limits at that `brot`. The
public best, (9, 127, 46) at 7 bits, is 13.3× with loaders compiled as
Boolean functions of the address (`docs/analysis/public-approaches.md`).

## The one-body rows (`vqcc/dfthcsos_words.py`)

Once h1' is fixed, error_1 depends only on the 76 one-body rows, and
rounding each eigenvector to its nearest words ignores how their errors
combine. Our optimizer moves single words by ±1 while error_1 falls; a
move's effect has a closed form, so a row's 150 moves are scored at
once. On random 76 × 76 matrices at 7, 8 and 10 bits it cuts error_1 by
2.3 to 2.5 times in 30 sweeps, and by about 4 times at convergence (300
sweeps, a minute). Nearest rounding gives error_1 ≈ 0.05 ‖h1'‖_F at 7
bits, so with the optimizer a factorization passes at 7 bits only if
‖h1'‖_F is below about 1.6 Ha (about 3 Ha at 8 bits).

## The plan

1. Train small shapes with the hosts' trainer.
2. Round their two-body rows to 7 bits, then refit the weights (w, W)
   with those rows frozen at their decoded values. With many bases per
   rank (B = 127 > N), the weights have room to absorb the rounding.
3. Choose the one-body words with our optimizer.
4. Judge by the competition's verifier, build our loaders, gate, submit.

## Kaggle run "Involute dfthcsos fit 1" (`tools/kaggle/dfthcsos_fit.py`)

Results to follow.

## Credit

The trainer, the encoder and the verifier are the hosts' (the starter
kit, Apache 2.0). The shape (9, 127, 46) and the idea of loaders compiled
as Boolean functions come from the best public submission, credited as
in `docs/LEDGER.md`. The correction, the cost model, the one-body
optimizer and the plan are Claude's.
