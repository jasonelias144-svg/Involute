# Resources and contributions

What this attempt costs, and who found what. Kept from the first day, so
the final account is honest whatever the result.

## Resources

| Resource | Amount | Notes |
|---|---|---|
| People | one (the founder) | |
| AI apps | $150 a month | Claude, ChatGPT, DeepSeek and Gemini, through their apps |
| Compute | free | Kaggle's free CPU sessions and GPU hours; this session's machine |
| Paid compute | none | |

## Effort, by week

| Week | Founder's hours | Submissions | Kaggle CPU hours | Notes |
|---|---|---|---|---|
| 2026-11-23 | | 1 | about 2.5 | Rules accepted; repository set up; the reference and the public best verified; the public circuits written out as text for analysis; the submission gate run on the sample submission (about 34 minutes), which was then submitted as the first test |

## Verified results, by task

Every row passed the official verifier; the salts it passed under are
named. Rows marked "not ours" are others' public work, checked by us as a
baseline; they are not results of this project. The `dqi` and `dfthcsos`
ratios use the reference costs in the companion paper and the verifier's
scoring notes; our gate run of the sample (below) ran those two reference
circuits too, and agrees (2.444 × 10¹³ and 3.356 × 10⁹).

| Date | Task | Cost | Ratio to the reference | Salts | Circuit | Source |
|---|---|---|---|---|---|---|
| 2026-11-23 | `invsqrt` | 2,076,774 (260 qubits × 7,987.6 Toffoli-equivalents: 7,735 Toffolis, 1 T, 37 rotations) | 1.00 | the empty default and `involute-check-1`, both at the official 64 shots per input (200,540,928 shots) | the competition's reference circuit (SHA-256 e2bf8eb6…) | Google (the reference); a check of our verifier, which matches the companion paper's numbers exactly |
| 2026-11-23 | `invsqrt` | 60,955 (37 qubits × 1,647.4: 1,406.3 Toffolis mean, 8.5 T, 33 rotations) | 34.07 | the empty default and `involute-check-1`, official shots | the best public submission (SHA-256 d2148a7c…), worst error 99.95% of tolerance at x = 252 | public notebooks under Apache 2.0, assembled in the notebook "VQCC 33.102 LB \| DAG Splicing & Visual Guide", whose lineage table names the authors; not ours |
| 2026-11-23 | `dqi` | 3.050 × 10¹¹ (900 qubits; 316,131 Toffolis mean; R = 1.191) | about 80.1 | the empty default (0 failures) and `involute-check-1` (1 failure in 102,400; R = 1.197) | the best public submission (SHA-256 4b572141…) | the same; not ours |
| 2026-11-23 | `dfthcsos` | 2.525 × 10⁸ (λ_eff 46.92 × 13,290 Toffolis × 405 qubits; b_rot = 7, J = 5) | 13.29 | both | the best public submission (SHA-256 ae5bbee8…) | the same; not ours |

## Submissions

Every submission to the competition, in order. Scores are the public
leaderboard's; the gate's results are from `tools/kaggle/gate.py` on
Kaggle, in the version named in each row. Our own circuits are built
from a commit on `main`, named in the row.

| Date (UTC) | Kaggle ref | What | Archive SHA-256 | Gate | Public score |
|---|---|---|---|---|---|
| 2026-11-23 08:57 | 58769931 | The competition's own sample submission (the hosts' reference circuits), as the pipeline's test; not ours | 41abcd81e291477fefcc99cbd56c2bb6661029569e32299ee9f2bea074c23107 | 73 of 73 file checks and 6 of 6 verifier runs passed: each verifier under the empty salt and `involute-gate-2026-11-23-second-salt` (`invsqrt` 2,076,774.23 both; `dfthcsos` 3,355,599,588.3 both; `dqi` 2.4439 × 10¹³ both, R = 1.191, 0 failures). The notebook "Involute submit 1", about 34 minutes, ran an earlier version of the gate: no candidate overlay, no `.npz` shape checks, and a verifier passed on a score above 0 rather than on its PASS status (all six reported PASS) | 1.00000, as the reference circuits score by definition (seen at 09:32 UTC, 35 minutes after the upload) |

## Ideas and their outcomes

Every idea tried, kept even when it failed.

| Date | Idea | Source (who did it, or the published work it came from) | Task | Outcome |
|---|---|---|---|---|
| 2026-11-23 | Save a qubit in the public `invsqrt` circuit by relabelling its workspace (37 to 36) | Claude | `invsqrt` | Fails: all 37 qubits are in use at once during 10,262 of 60,767 instructions (all 15 workspace qubits during 18,621) |
| 2026-11-23 | Cheaper rotations through a wider precision margin | Claude | `invsqrt` | Small: at most about 0.9% of C for a ten-fold margin, and the public circuit's margin is already evened out across x; not pursued |
| 2026-11-23 | Our own `invsqrt` v1: normalise, a 26-bit odd divisor from an in-place root, and signed-digit division whose digits are rotated as they appear and decoded, never stored (`docs/analysis/invsqrt-v1.md`) | Claude (design and code); the outline (normalisation by pairs with flags, a root in place, a signed-digit divider whose digits become phase, its signs decoded) from the design notes of the public dataset "VQCC Own-Circuit Portfolio" | `invsqrt` | Our checker, every input: passes (worst 56.2% of tolerance); 115 qubits × C 3,173.7 = 364,975, 5.69 × the reference. The official verifier's run is next |
| 2026-11-23 | `dfthcsos`: the baseline's 12-bit angle words rounded to fewer bits (6 to 11), each priced as one ordinary table lookup per batch (what our own loaders cost) at the widest batch under the cap (`docs/analysis/dfthcsos-baseline.md`; Kaggle run "Involute dfthcsos scan 1") | Claude | `dfthcsos` | Fails at every width: error_1 0.22 Ha at 11 bits against the 0.020 limit (0.0032 at 12), error_2 0.052. Plain rounding gains nothing; a word optimizer or our own factorization is needed |
