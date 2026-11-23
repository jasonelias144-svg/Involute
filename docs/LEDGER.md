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
| 2026-11-23 | | 0 | | Rules accepted; repository set up |

## Verified results, by task

Every row passed the official verifier; the salts it passed under are
named.

| Date | Task | Cost | Ratio to the reference | Salts | Circuit | Idea from |
|---|---|---|---|---|---|---|
| 2026-11-23 | `invsqrt` | 2,076,774 (260 qubits × 7,987.6 Toffoli-equivalents: 7,735 Toffolis, 1 T, 37 rotations) | 1.00 | the empty default and `involute-check-1`, both at the official 64 shots per input (200,540,928 shots) | the competition's reference circuit (SHA-256 e2bf8eb6…) | Google (the reference); a check of our verifier, which matches the companion paper's numbers exactly |

## Ideas and their outcomes

Every idea tried, kept even when it failed.

| Date | Idea | From | Task | Outcome |
|---|---|---|---|---|
