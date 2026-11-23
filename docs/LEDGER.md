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
| 2026-11-23 | | 3 | about 5 | Rules accepted; repository set up; the reference and the public best verified; the public circuits written out as text for analysis; the submission gate run on the sample submission (about 34 minutes), which was then submitted as the first test; our own `invsqrt` v1 and v1.1 gated (about 32 minutes each) and submitted; `dfthcsos` one-body run (about 1 CPU hour); `dfthcsos` fit 1 queued for a GPU since 12:02 UTC, and its CPU version started at 15:10 UTC |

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
| 2026-11-23 | `invsqrt` | 364,975 (115 qubits × 3,173.7: 2,936 Toffolis, 1 T, 35 rotations) | 5.69 | the empty default and `involute-gate-2026-11-23-second-salt`, official shots (200,540,928 each) | ours: v1, built by `vqcc/invsqrt_v1.py` at commit 74fec3b (SHA-256 d09e097b…); the official score, 364,974.73, equals our checker's | Claude; the outline from the design notes of "VQCC Own-Circuit Portfolio" (`docs/analysis/invsqrt-v1.md`) |
| 2026-11-23 | `invsqrt` | 351,532 (115 qubits × 3,056.8: 2,828 Toffolis, 1 T, 33 rotations) | 5.91 | the empty default and `involute-gate-2026-11-23-second-salt`, official shots (200,540,928 each) | ours: v1.1, v1 with 35 division steps, built by `vqcc/invsqrt_v1.py` at commit c76579b (SHA-256 0e2d3084…); the official score, 351,531.65, equals our checker's | Claude (#10) |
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
| 2026-11-23 10:20 | 58773128 | Our own `invsqrt` v1 (built in the notebook by `vqcc/invsqrt_v1.py` from `main` at 74fec3b, its SHA-256 checked: d09e097b…); `dqi` and `dfthcsos` the competition's reference | dad488958679307020aca11fab2ddf5a1910dd5c4e10f149d7faacbbb39c8774 | 75 of 75 file checks and 6 of 6 verifier runs passed, each verifier under the empty salt and `involute-gate-2026-11-23-second-salt` (`invsqrt` 364,974.73 both, 115 qubits, 2,936 Toffolis; `dfthcsos` and `dqi` as the sample). The notebook "Involute submit 3", `tools/kaggle/gate.py` with the candidate overlay, about 32 minutes. Its first try, "Involute submit 2", stopped at reading the file: kickmix refused the angle "1" (fixed in #9) | 1.78529 (seen at 10:52 UTC, 32 minutes after the upload): the cube root of 5.6902, our `invsqrt` ratio, with `dqi` and `dfthcsos` at 1, as expected |
| 2026-11-23 10:59 | 58774535 | Our own `invsqrt` v1.1 (35 division steps; built in the notebook by `vqcc/invsqrt_v1.py` from `main` at c76579b, its SHA-256 checked: 0e2d3084…); `dqi` and `dfthcsos` the competition's reference | ee164b83381b20a4a1da34552a7a2e1e5353fe7d92e89af628784bf595ab4e1f | 75 of 75 file checks and 6 of 6 verifier runs passed, each verifier under the empty salt and `involute-gate-2026-11-23-second-salt` (`invsqrt` 351,531.65 both, 115 qubits, 2,828 Toffolis, 33 rotations; `dfthcsos` and `dqi` as the sample). The notebook "Involute submit 4", about 32 minutes | 1.80776 (seen at 11:30 UTC, 31 minutes after the upload): the cube root of 5.9078, our `invsqrt` ratio, as expected; our best so far |

## Ideas and their outcomes

Every idea tried, kept even when it failed.

| Date | Idea | Source (who did it, or the published work it came from) | Task | Outcome |
|---|---|---|---|---|
| 2026-11-23 | Save a qubit in the public `invsqrt` circuit by relabelling its workspace (37 to 36) | Claude | `invsqrt` | Fails: all 37 qubits are in use at once during 10,262 of 60,767 instructions (all 15 workspace qubits during 18,621) |
| 2026-11-23 | Cheaper rotations through a wider precision margin | Claude | `invsqrt` | Small: at most about 0.9% of C for a ten-fold margin, and the public circuit's margin is already evened out across x; not pursued |
| 2026-11-23 | Our own `invsqrt` v1: normalise, a 26-bit odd divisor from an in-place root, and signed-digit division whose digits are rotated as they appear and decoded, never stored (`docs/analysis/invsqrt-v1.md`) | Claude (design and code); the outline (normalisation by pairs with flags, a root in place, a signed-digit divider whose digits become phase, its signs decoded) from the design notes of the public dataset "VQCC Own-Circuit Portfolio" | `invsqrt` | Our checker, every input: passes (worst 56.2% of tolerance); 115 qubits × C 3,173.7 = 364,975, 5.69 × the reference. The official verifier agrees exactly (364,974.73 under two salts); submitted, public score 1.78529 |
| 2026-11-23 | `dfthcsos`: the baseline's 12-bit angle words rounded to fewer bits (6 to 11), each priced as one ordinary table lookup per batch (what our own loaders cost) at the widest batch under the cap (`docs/analysis/dfthcsos-baseline.md`; Kaggle run "Involute dfthcsos scan 1") | Claude | `dfthcsos` | Fails at every width: error_1 0.22 Ha at 11 bits against the 0.020 limit (0.0032 at 12), error_2 0.052. Plain rounding gains nothing; a word optimizer or our own factorization is needed. **Corrected the same day:** those errors came from rounding the 12-bit words again; encoded freshly (the hosts' encoder) the reference gives 0.0065 and 0.0250 Ha at 11 bits, so it still fails, on error_2 (`docs/analysis/dfthcsos-starter-kit.md`) |
| 2026-11-23 | `invsqrt` v1.1: v1 with fewer division steps, since v1 used 56% of the tolerance (`docs/analysis/invsqrt-v1.md`) | Claude | `invsqrt` | 35 steps pass (worst 75.0% of tolerance), 34 would fail; 351,532 on our checker and the official verifier (351,531.65 under two salts), 3.7% better than v1; submitted, public score 1.80776 |
| 2026-11-23 | `invsqrt`: v1's own levers (adders with one ancilla, adders split in halves, the root's remainder erased as (−Q²) mod 2²⁸ and recomputed) | Claude | `invsqrt` | Priced, not built: at best about 339,000 against v1.1's 351,532 (`docs/analysis/invsqrt-v2-study.md`) |
| 2026-11-23 | `invsqrt` v2: a 12-bit divisor, with the correction carried in the numerator (a table, a truncated product, a square term) | Claude; the outline (a root in place, a small table, a product, a signed-digit divider) from the design notes of "VQCC Own-Circuit Portfolio" | `invsqrt` | An exact model over every input passes at 0.877 of the tolerance (`vqcc/invsqrt_v2_model.py`); a first version is estimated at about 85 to 95 qubits and 2,700 Toffolis, about 260,000 to 290,000 (first estimated at 75 qubits and 220,000; corrected the same day). Weighed against the other tasks before it is built |
| 2026-11-23 | `dfthcsos`: one-body words chosen by an optimizer (single-word moves scored by a closed form of the change in error_1), on the reference's own h1' at 12 down to 7 bits (`vqcc/dfthcsos_words.py`; Kaggle run "Involute dfthcsos one-body 1", `docs/analysis/dfthcsos-starter-kit.md`) | Claude; the encoder and the judge are the hosts' (starter kit, competition verifier) | `dfthcsos` | Works: error_1 4.6 to 6.9 times lower than the hosts' nearest words; the one-body limit passed down to 8 bits (11.4 mHa), missed at 7 (24.5 mHa). The reference still fails below 12 bits on error_2 (25 mHa at 11, 303 at 7), which this cannot lower; rounding also raises λ_eff (49.3 to 62.4 at 7 bits) |
| 2026-11-23 | `dqi`: Berlekamp–Massey in the rescaled form, each round over only ⌈r/2⌉ + 1 coefficients, with a two-entry stack for retain rounds (`vqcc/dqi_bm.py`, #19) | Gu et al., arXiv:2610.22367 (the rescaled form); Claude (the cutoffs, the stack, the measurement) | `dqi` | Measured on 1.98 million of the verifier's random shots: no cutoff failure; two stack entries never overflowed (one entry: 112 shots); structured inputs do break the cutoffs |
| 2026-11-23 | `dqi`: the GF(2¹²) product by a 44-product bilinear formula from a pool of residues, pruned (`vqcc/gf_bilinear.py`, `vqcc/gf_circuits.py`, #22) | Claude | `dqi` | Built: 44 Toffolis, exact on all 2²⁴ pairs (the independent review of #22) and clean in kickmix on Kaggle; Karatsuba would take 54, and the reference's paper counts 51 |
| 2026-11-23 | `dqi`: Ψ = 1/σ′ at the roots by a Euclid on (E, O) with a fixed schedule | the paper above (its design); Claude | `dqi` | Measured with an exploratory script (not kept): 0.27% of shots degenerate, about 17% on the cost through R; kept as design A's first build, a fix to follow (`docs/analysis/dqi-design-a.md`) |
| 2026-11-23 | `dqi`: Ψ by Berlekamp–Massey on O/E, or by divsteps (Bernstein–Yang) from the constant terms | Claude | `dqi` | Measured with exploratory scripts (not kept): both handle every case, but BM needs about 74 words against the 35 free, and the divsteps' cofactors reach degree 17 to 27; neither fits as it stands |
| 2026-11-23 | `dqi` design A0: the scan inverts σ′(β) at every position (Chien's search in place, an open inverse), and the mask's phase is a bilinear form in the masked ω(β) and the inverse's last intermediate, applied as CZs conditioned on classical bits (`vqcc/dqi_scan.py`, `vqcc/dqi_a0.py`) | kickmix's `gf2_phase_by_product` (the phase of a product by conditioned CZs); Claude (the scan, the folded scale and square, recycled bits) | `dqi` | Built and traced: 243 Toffolis per position, the phase at no Toffoli cost; the whole circuit 1,864 qubits, 1,515,083 Toffolis, 79.6 million instructions, about 3.9 times better than the reference if no shot fails; the official verifier next |
| 2026-11-23 | `dqi` design A1: every GF(2¹²) inverse through the tower GF(8) < GF(64) < GF(2¹²), each product a bilinear map with coordinate changes and Frobenius powers folded into its linear forms, the phase kept Hankel through Tr(γβYD⁶⁴) = Tr((γβ)⁶⁴Y⁶⁴D) (`vqcc/gf_tower.py`, `vqcc/dqi_a1.py`) | Claude (the norm-based tower inverse is textbook; its use here, the folded maps and the phase) | `dqi` | Built and traced: the inverse in 78 Toffolis on 40 ancillas (220 on 61 before), 92 a position; the whole circuit 866,918 Toffolis on 1,843 qubits, about 7.0 times better than the reference if no shot fails |
