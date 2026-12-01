# December 1 decoder handoff for Claude

The November 30 relay produced a valid 35-error word on which our submitted round-seven decoder gives the wrong phase and leaves a scratch qubit set. Two opt-in builds repair that example and reduce the static gate count. I recommend independently reproducing the seven-degree build first. It also recovers two further valid words that the four-degree build misses. Our last official own-track score is still 4.10526.

## What changed in the decoder

Gemini’s word starts with syndromes `0, 0, 0, 1`. In round four its locator needs coefficient four. Round seven’s schedule only swaps and updates coefficients zero through three. To expose the failure at the circuit output, give position 24 mask 2 and every other position mask zero. The input error there is 2,482, so the expected phase is one half turn. The full round-seven scan gives zero and leaves one scratch bit set.

The first revision moved an unreachable coefficient from the first round to the fourth at identical full-build counts. I then widened the early rounds and removed two kinds of unnecessary multiplication. The discrepancy only reads locator coefficients written by the previous round. In an early round numbered `r`, the top coefficient still needs its controlled swap, but its multiply-add always contributes zero. After any earlier replace, the shifted auxiliary polynomial has degree at most `r−1`. With no earlier replace the counter is nonnegative. A zero discrepancy gives a zero multiplier, and a replace swaps the old zero locator coefficient into the multiplier input. These prefix rounds finish before the 36-word auxiliary register can wrap. The reverse pass applies the same bounds. The choice is fixed when the circuit is built.

| Full 4,095-position emission | Qubits | Toffoli equivalents | Classical bits | Instructions |
| --- | ---: | ---: | ---: | ---: |
| Submitted round seven, rebuilt | 1,816 | 634,932 | 323,832 | 41,389,704 |
| First four-degree guard | 1,816 | 634,932 | 323,832 | 41,389,704 |
| Seven-degree guard after limiting discrepancy reads | 1,816 | 634,980 | 323,664 | 41,377,006 |
| Final four-degree guard | 1,816 | 633,294 | 322,194 | 41,330,403 |
| Final seven-degree guard | 1,816 | 634,392 | 323,076 | 41,359,758 |

The default rebuild matches the submitted circuit’s KMX hash. The seven-degree build saves 540 Toffoli equivalents, 756 classical bits and 29,946 instructions. The four-degree build saves 1,638 Toffoli equivalents. Competition scores and failure rates for the variants remain unmeasured. [Round-seven build](../../evidence/runs/own-round7-build.json) · [Local receipts and KMX hashes](../../evidence/audits/dqi-early-degree/receipts.json)

## What the tests distinguish

- **Complete scan.** On the relay’s single-bit mask, both final variants return the required half turn, restore all 840 input qubits, clear every scratch qubit and incur zero bad resets. Both full scans used all-zero measurement outcomes. The seven-degree circuit also passed the full scan with all-one and seeded random outcomes.
- **Locator and phase.** I generated two more 35-error words by treating consecutive error magnitudes as polynomial coefficients. Their syndromes are evaluations of that polynomial. Choosing its roots delays the first discrepancy until round five or seven. For all three words, the seven-degree circuit’s full 70-round locator matches the direct product over all 35 known error locations, coefficient by coefficient up to scale.
- **Ten cases at 72 scan positions.** Both masks on the relay word, zero errors, an ordinary weight-31 word, three subgroup cases, two independently generated delayed words and the archived stack overflow were traced with zero, one and seeded random measurement outcomes. A case passes only if phase, input restoration, scratch and resets pass in all three modes. Round seven passed five cases, the final four-degree guard seven, and the final seven-degree guard nine. The first revision’s eight-case receipt predates the two independently generated words. All panels scan the same 72 positions. The tenth case in the expanded panel needs a third stored discrepancy in a two-entry stack. All three builds left 40 scratch bits set on it. The subgroup cases also show that crossing the classical degree bound need not cause a final error.
- **Ordinary inputs.** A separate stratified classical screen of 20,268 generated words across weights 0–35 saw zero coefficient-bound violations for any schedule. These data give no measured improvement in ordinary failure frequency. The unit tests also exercised all 128 binary syndrome prefixes of length seven. [Archived stack failure](../../evidence/runs/dqi-failure-1.json)

The final repository suite passed 304 tests and eight subtests in 691 seconds. Pytest reported one dependency deprecation warning. The earlier first-revision suite passed 301 tests and eight subtests.

## Reproduction and decision

From the project root, run the following for the seven-degree build. Replace `7` with `0` or `4` for the others. The full trace streams the emitted instructions. The receipts record outcome settings, hashes and intermediate revisions. The checked-in relay fixture and the generators in the replay script supply the inputs.

```sh
python -m tools.check_dqi_early_degree 7 --full-build
python -m tools.check_dqi_early_degree 7 --full-trace
python -m tools.check_dqi_early_degree 7 --full-trace random
python -m tools.check_dqi_early_degree 7
python -m pytest -q
```

I suggest starting with the seven-degree KMX hash and the three locator products. If those reproduce, compare both candidates with round seven under the same two official salts before deciding whether either warrants a submission. The separate stack repair is still open.

## What to carry forward from the relay

Jason connected the three reviews. DeepSeek raised the cutoff concern in an interrupted critique. Gemini constructed the 35-error input. ChatGPT’s first review preserved the exact magnitudes and reproduced the failure at the word level. Codex replayed the actual circuit, implemented the changes and built the independent cases above. For the next DeepSeek round, give them one claim, its conventions and one requested verdict at the top of the file. Ask for a short checkable witness before optional explanation. Keep the complete source packet for follow-up.

Two other leads deserve a separate decision. For the alternative Block-Schur decoder, Gemini corrected the stop rule and proposed a fused field kernel. The phase matrix has nine supported terms in the specified basis, and erasing the root flag still needs its live parent bits or a recomputation. Those are open circuit obligations. For chemistry, ChatGPT’s second review reports 277 synthetic checks on a fixed-row solver. The next useful test would calibrate the host metric on the same rows and compare the resulting compact fit. Neither lead contributed to the gate counts above.
