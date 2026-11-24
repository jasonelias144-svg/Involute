# `dfthcsos`: the hosts' starter kit, and a route to a small factorization

Claude, 2026-11-23. `docs/analysis/dfthcsos-baseline.md` ended with two
levers: a factorization of our own with fewer rows, and a word optimizer.
This note reads the hosts' starter kit for both, prices factorization
shapes with a cost model of our own, and records two Kaggle runs: one
that tests our one-body word optimizer on the reference, and one (still
queued) that trains small factorizations.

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
included. That rounds twice, and the one-body rows are eigenvectors of
h1', which moves when the two-body rows are rounded, so the rounded rows
no longer belong to it. The kit's encoder does it in the right order:
it encodes the two-body rows from the factorization's own vectors,
rebuilds h1', and only then takes the one-body rows. Measured on the
reference (the run below), scan 1 overstated both errors:

| brot | error_1, scan 1 | error_1, kit | error_2, scan 1 | error_2, kit |
|---:|---:|---:|---:|---:|
| 11 | 221.3 | 6.5 | 51.7 | 25.0 |
| 10 | 242.3 | 14.0 | 59.4 | 40.0 |
| 9 | 338.3 | 25.2 | 89.6 | 76.7 |
| 8 | 568.2 | 52.4 | 159.2 | 155.4 |
| 7 | 1,142.8 | 117.0 | 306.1 | 302.7 |

(mHa; the limit is 20.) Scan 1's conclusion stands, but for another
reason: below 12 bits the reference fails on error_2, which comes from
the two-body rows and which no choice of one-body words can lower.

## What the score rewards (`vqcc/dfthcsos_costs.py`)

The score is λ_eff × T × Q. λ_eff has a hard floor: no accepted table
scores below 46.786 × T × Q (a forum commenter's bound, checked in
`docs/course/stages/stage-05.md`).
Before stage 5, we wrote: λ_eff is nearly fixed: the floor on E_gap
binds (3.965 against 3.915 in the reference), and λ_eff ≈ √(2 Λ E_gap)
with Λ about 280 to 310, so before rounding λ_eff stays near 47 to 49
whatever the shape (rounding raises it; see the run below).
T and Q are where a shape pays. Our model restates the verifier's cost
model (all five of its terms equal the official figures for the
reference's shape at every width from 6 to 12 bits, and it gives the
public best's 405 qubits; a small-B case is checked against the
verifier's code, not yet against a run)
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
about 2.1 to 2.5 times in 30 sweeps, and by about 3.8 to 4.7 times in 300
(a minute; still improving). On the reference's own h1' it does better,
4.6 to 6.9 times (the run below; at 8 bits and above it was stopped at
2,000 sweeps, so those gains are lower bounds).

## Kaggle run "Involute dfthcsos one-body 1" (`tools/kaggle/dfthcsos_onebody.py`)

CPU only, about an hour, read only; the script as at commit 5750001,
with `vqcc/dfthcsos_words.py` embedded (SHA-256 330853e8…). On the
reference factorization at
12 down to 7 bits: the hosts' encoder made the words and the
competition's verifier judged them; we built h1' from the decoded
two-body rows and checked it (our error_1 of the hosts' words equals the
verifier's to within 7 × 10⁻¹⁵ at every width); then our optimizer chose
the 76 one-body words (up to 2,000 sweeps, about ten minutes each) and
the verifier judged the table again.

| brot | ‖h1'‖_F (Ha) | error_1, hosts' words | error_1, ours | Gain | error_2 | E_gap | λ_eff |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 12 | 2.026 | 3.19 | 0.46 | 6.9× | 18.6 | 3.965 | 49.30 |
| 11 | 2.026 | 6.48 | 0.97 | 6.7× | 25.0 | 3.968 | 49.32 |
| 10 | 2.025 | 13.97 | 2.14 | 6.5× | 40.0 | 4.017 | 49.62 |
| 9 | 2.048 | 25.16 | 4.40 | 5.7× | 76.7 | 4.222 | 50.88 |
| 8 | 2.099 | 52.35 | 11.38 | 4.6× | 155.4 | 4.841 | 54.51 |
| 7 | 2.227 | 117.04 | 24.49 | 4.8× | 302.7 | 6.330 | 62.41 |

(Errors in mHa; the limit is 20.) What it shows:

- **The one-body rows are no longer the main obstacle down to 8 bits.**
  With our words the reference passes the one-body limit down to 8 bits;
  at 7 it still misses, by 4.5 mHa. Our error_1 here is about
  0.011 ‖h1'‖_F at 7 bits and 0.0054 ‖h1'‖_F at 8. If it scales with
  ‖h1'‖_F for other factorizations too (measured on this one h1' only),
  a factorization passes on error_1 at 7 bits when ‖h1'‖_F is below
  about 1.8 Ha (3.7 Ha at 8).
- **error_2 is the obstacle.** It comes from rounding the two-body rows,
  and it roughly doubles with each bit below 10: 303 mHa at 7 bits,
  fifteen times the limit.
- **Rounding also costs λ_eff.** The rounded rows raise E_gap (3.97 to
  6.33 at 7 bits) and with it λ_eff (49.3 to 62.4), a quarter of the
  score. A refit has to bring E_gap back to its floor as well.

## The plan

1. Train small shapes with the hosts' trainer.
2. Round their two-body rows to 7 bits, then refit the weights (w, W)
   with those rows frozen at their decoded values. With many bases per
   rank (B = 127 > N), the weights have room to absorb the rounding.
   This is now the step that decides: error_2 has to come back under its
   limit, and E_gap back down towards its floor, for λ_eff's sake.
3. Choose the one-body words with our optimizer (ready; whether they pass
   at 7 bits depends on the refit's h1').
4. Judge by the competition's verifier, build our loaders, gate, submit.

## Training the rows on the word grid (`vqcc/dfthcsos_qat.py`)

A refit with the rows frozen can move only the weights. If that is not
enough, the rows themselves have to move, on the 7-bit grid. Our module
keeps each row's angles as continuous numbers in word units, t, and
trains them towards the grid with the hosts' cost as the fit term:

- **soft:** the rows are decoded from t as it is, with a penalty
  μ · mean(sin²(πt)), which is zero on the grid; μ rises during training;
- **straight-through:** t is rounded in the forward pass and the gradient
  passes through the rounding unchanged.

The best point is always judged on the rounded table, which is what the
verifier sees. On a small stand-in problem (8 orbitals, 12 rows, 4 bits,
ten seeds), training then refitting the weights beat rounding then
refitting:
- **soft:** on all ten seeds, by 18% on average (on seed 4, the one the
  tests use: 0.912 against 1.174, and 1.016 before the refit);
- **straight-through:** on nine of the ten (seed 3 tied), by 18% on
  average over all ten. It beat soft on four seeds, so neither mode is
  the clear choice, and fit 2 tries both.

The stand-in has far less freedom than the real fit, so this shows the
machinery works, not what it will gain there.

**Kaggle run "fit 2"** (`tools/kaggle/dfthcsos_fit2.py`, not yet run)
takes fit 1's trained factorizations and judges, at 7 bits:
- the nearest words;
- fit 1's own refit;
- the trained rows with the weights refit: soft training for a few
  values of μ (four on a GPU, two on a CPU), and straight-through.

The one-body words come from our optimizer each time. It was dry-run end
to end here, with stand-ins for the kit and the verifier.

## Kaggle run "Involute dfthcsos fit 1" (`tools/kaggle/dfthcsos_fit.py`)

It tests steps 1 and 2: four shapes on a GPU, or the first shape alone,
with longer time boxes, on a CPU. Two runs, read only:

- "Involute dfthcsos fit 1" (GPU): the script as at 56d971f (SHA-256
  86a9d9c3…); queued since 12:02 UTC on 2026-11-23.
- "Involute dfthcsos fit 1 cpu": the script as at the commit that made it
  device-aware (SHA-256 22368c79…); started at 15:10 UTC, because the GPU
  run had waited three hours.

Both ended by 01:40 UTC on 2026-11-24; the GPU run did start after all.
Part A on both is the reference sweep above. Part B, the trained
factorizations, before any rounding (the trainer's own figures; error_2
is this same ε_fro):

| (R, B, C) | Run | Steps | ε_fro, mHa | Λ (Ha) | λ_eff (Ha) | E_gap (Ha) |
|---|---|---:|---:|---:|---:|---:|
| (9, 127, 46) | GPU | 200,000 | 52.2 | 589 | 68.0 | 3.94 |
| (8, 127, 52) | GPU | 184,000 | 60.5 | 609 | 69.1 | 3.93 |
| (18, 63, 30) | GPU | 139,000 | 91.3 | 492 | 62.2 | 3.94 |
| (9, 63, 60) | GPU | 136,000 | 178.8 | 487 | 61.8 | 3.93 |
| (9, 127, 46) | CPU | 33,000 | 125.0 | 609 | 73.5 | 4.45 |
| (65, 60, 60), the reference | | | 18.6 at 12 bits | 308 | 49.3 | 3.97 |

(The limit is 20 mHa.) Encoded at 10 down to 7 bits, every one fails:
at 7 bits error_2 is 368 to 476 mHa. The 7-bit refit of the weights,
with the two-body rows frozen, brings it down to 261 to 408 mHa, and
E_gap back towards its floor, but nowhere near the limit. What it shows:

- **Training, not rounding, is the first obstacle.** No shape reached the
  limit even before rounding. The best, (9, 127, 46), is 2.6 times over
  it. At the end its error was still falling, but slowly: 53.6 to 52.2
  mHa over the last 30,000 steps.
- **The bases per rank, B, matter most.** In the GPU runs, at B = 127
  the error is 52 to 61 mHa; at B = 63 it is 91 to 179, whatever R and C.
- **λ_eff is higher than our cost model assumed.** It is 62 to 74 Ha, not
  47, because Λ is about 490 to 610 Ha against the reference's 308. The
  trainer weighs λ_eff by ρ = 10⁻⁴, so while the error is above its
  target the cost is almost all error. A factorization at these values
  would score 24 to 36% below the ratios in the table above.

**Fit 2 is not run.** It starts from these factorizations and can only
lose accuracy by moving their rows onto the 7-bit grid. Its question
comes back once a factorization passes before rounding.

## Kaggle run "Involute dfthcsos fit 1b" (`tools/kaggle/dfthcsos_fit1b.py`)

Whether the optimizer or the start holds (9, 127, 46) at 52 mHa. The
hosts' trainer offers L-BFGS besides Adam. Fit 1 used Adam, its rate
decaying from 10⁻³ to 10⁻⁴, from one random start. On Kaggle's two GPUs
at once, with a worker per GPU (`tools/kaggle/dfthcsos_fit1b_worker.py`,
embedded in the launcher and checked by its SHA-256):

| Arm | Shape | Start | Phases (minutes) |
|---|---|---|---|
| a | (9, 127, 46) | fit 1's trained | L-BFGS (50) |
| b | (9, 127, 46) | fit 1's trained | Adam 10⁻³ → 10⁻⁶ (70), then L-BFGS (20) |
| c | (9, 127, 46) | fit 1's random start | Adam 3 × 10⁻³ → 10⁻⁵ (70), then L-BFGS (20) |
| d | (12, 127, 46) | random, seed 0 | Adam 10⁻³ → 10⁻⁵ (70), then L-BFGS (20) |

L-BFGS runs in chunks of about five minutes and stops when a chunk gains
less than 0.5%. Each arm's best factorization is judged by the verifier
at 12 bits (where error_2 is close to the unrounded error) and at 7, with
the hosts' encoder. The script is as at 43d5950 (SHA-256 2ce985fa…). It
was dry-run here end to end, with stand-ins for the kit and the verifier,
and started at 02:05 UTC on 2026-11-24.

It ended at 03:56 UTC, after 1 hour 51 minutes instead of the 3.5 hours
planned, because L-BFGS stopped after its first chunk on every arm.
The trainer's own figures before any rounding, and error_2 as the
verifier judged it at 12 bits with the hosts' encoder:

| Arm | Shape | Adam steps | ε_fro, mHa | Λ (Ha) | λ_eff (Ha) | error_2 at 12 bits, mHa | Ratio if it passed at 12 bits |
|---|---|---:|---:|---:|---:|---:|---:|
| a | (9, 127, 46) | none | 52.2 | 589 | 68.0 | 53.5 | 2.12 |
| b | (9, 127, 46) | 270,000 | 44.0 | 568 | 66.7 | 45.7 | 2.16 |
| c | (9, 127, 46) | 241,000 | 57.9 | 545 | 65.3 | 59.2 | 2.20 |
| d | (12, 127, 46) | 217,000 | 35.8 | 528 | 64.3 | 37.8 | 1.75 |

(The limit is 20 mHa. E_gap is at its floor, 3.93 Ha, on every arm. The
last column uses the verifier's λ_eff at 12 bits and our plain loaders'
T and Q.) No arm passes, at 12 bits or at 7, where error_2 is 365 to 381
mHa. What it shows:

- **L-BFGS does nothing here.** From every arm's best point, 200 steps
  (49 to 69 seconds) changed the error by less than 0.01 mHa, so each arm
  stopped after one chunk.
- **Adam's schedule is worth a little.** Run again from fit 1's point
  with the rate decaying to 10⁻⁶, b came down from 52.2 to 44.0 mHa. Its
  first steps threw the error up to 379 mHa. It was back below 52.2 by
  about step 40,000 and flat from about step 100,000. From the random
  start, a higher starting rate did worse: c, at 3 × 10⁻³ decaying to
  10⁻⁵ over 241,000 steps, ended at 57.9 mHa against fit 1's 52.2.
- **More ranks help most.** (12, 127, 46) reached 35.8 mHa, against 52.2
  for (9, 127, 46) in fit 1, from the same seed and starting rate. Its
  final rate was lower, 10⁻⁵ against 10⁻⁴, so this run does not say how
  much of the gain comes from the ranks. It was still falling slowly at
  the end: 36.1 to 35.8 mHa from step 162,750 to the last, 217,000.
- **At 12 bits the encoder adds about 12 mHa in quadrature.** On the
  four arms, √(error_2² − ε_fro²) is 11.6 to 12.5 mHa. If that holds, a
  factorization passes at 12 bits only below about 16 mHa unrounded. At
  13 bits the added error would be about 6 mHa, if it halves with each
  bit, and our cost model prices 13 bits at 1% more Toffolis than 12
  (31,272 against 30,972 for (9, 127, 46)). Whether the encoder and the
  verifier accept 13 bits is not yet checked.
- **More ranks also cost Toffolis.** λ_eff stays at 64 to 68 Ha. At
  λ_eff 64.5, a factorization passing at 12 bits, with our plain loaders,
  would be worth 2.23 times the reference at R = 9, 1.75 at 12, 1.45 at 15
  and 1.23 at 18. From R = 23 it would score below the reference (0.98),
  so our own training can only pay if it passes with fewer ranks than that.

## Kaggle run "Involute dfthcsos fit 1c" (`tools/kaggle/dfthcsos_fit1c.py`)

Whether the two larger shapes that would still beat the reference if
they passed get under the limit with a longer schedule:

| Arm | Shape | Start | Phases (minutes) |
|---|---|---|---|
| e | (15, 127, 46) | random, seed 0 | Adam 10⁻³ → 10⁻⁵ (150) |
| f | (18, 127, 46) | random, seed 0 | Adam 10⁻³ → 10⁻⁵ (150) |

One arm per GPU, no L-BFGS. The worker is fit 1b's, embedded unchanged,
so each arm is judged at 12 and 7 bits as before. The script is as at
2f804d4 (SHA-256 0472bf63…). It was dry-run here end to end with the
same stand-ins, and started at 04:04 UTC on 2026-11-24.

It ended by 06:55 UTC. Before rounding (the trainer's figures), and
error_2 as the verifier judged it at 12 bits with the hosts' encoder:

| Arm | Shape | Adam steps | ε_fro, mHa | Λ (Ha) | λ_eff (Ha) | error_2 at 12 bits, mHa | Ratio if it passed at 12 bits |
|---|---|---:|---:|---:|---:|---:|---:|
| e | (15, 127, 46) | 397,000 | 22.2 | 506 | 63.0 | 25.0 | 1.48 |
| f | (18, 127, 46) | 337,000 | 22.2 | 451 | 59.4 | 24.5 | 1.34 |

(The limit is 20 mHa.) Neither passes. What it shows:

- **More ranks and a longer schedule got close, then stopped.** Both
  shapes ended at 22.2 mHa, against 35.8 for (12, 127, 46) in fit 1b.
  Arm e was still falling, but slowly: 22.8 to 22.3 mHa from step 258,050
  to step 357,300.
- **The encoder adds the same at 12 bits:** 11.4 and 10.3 mHa in
  quadrature, so a pass at 12 bits needs about 16 mHa before rounding.
- **Even a pass would be worth little now.** 1.48 and 1.34 times the
  reference, against 11.38 for the public portfolio's chemistry entry
  ((8, 143, 44) at 8 bits, λ_eff 46.9, rebuilt byte for byte by our run
  "Involute portfolio rebuild 1").

**Our own training route is closed.** The question worth learning from
is now how the public table reaches the limit at 8 bits with fewer ranks
and a lower λ_eff than any of ours: its dataset ships the code and records
that built it (`table_chain/`, with `PROVENANCE.md`).

## Credit

The trainer, the encoder and the verifier are the hosts' (the starter
kit, Apache 2.0). The shape (9, 127, 46) and the idea of loaders compiled
as Boolean functions come from the best public submission, credited as
in `docs/LEDGER.md`. The correction, the cost model, the one-body
optimizer, the runs and the plan are Claude's.
