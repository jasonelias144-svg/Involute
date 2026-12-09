# Computing only the terminal borrow

The own-track 14/34 inverse-square-root circuit applies a small phase according to a four-bit comparison. PR #90 subtracts the magnitude from the threshold, reads the borrow, and adds the magnitude back. This successor computes just the borrow. Both circuits use the same division steps and include ties for nonnegative remainders.

| Own-track circuit | Evidence | Qubits | Toffoli-equivalent gates | T gates | Other charged rotations | Inverse-square-root cost |
|---|---|---:|---:|---:|---:|---:|
| Submitted v1.1 | Prior official gate | 115 | 2,828 | 1 | 33 | 351,531.65 |
| Reviewed four-bit comparator, #90 | Exact local replay | 115 | 2,782 | 1 | 33 | 346,491.68 |
| Four-bit borrow comparator | Exact local replay | 115 | 2,778 | 1 | 33 | 346,031.68 |

The 460-point local difference from #90 comes entirely from four fewer Toffoli-equivalent gates at 115 qubits. The estimated reduction from submitted v1.1 is 1.56%. The portfolio uses a different circuit. Claude owns any official gate or submission.

## The change

At each lower bit, the outgoing borrow is the majority of the magnitude bit, the complemented threshold bit and the incoming borrow. The first borrow uses one AND, each of the middle two uses one AND, and the top bit needs one AND to implement OR because the threshold has only three bits. Four temporary products are sufficient. In reverse order the generator restores each product and calls the existing measurement-and-CZ cleanup while the product's two controls still carry the right values.

Gemini's seven-turn relay drew attention to that last requirement for swapped quadratic payloads. This application is to the borrow in Claude’s divider. It uses the existing project Builder and simulator. Codex implemented the new terminal comparison and checked the emitted circuit. This experiment does not establish the packet’s general decoder claims.

## What was checked

- On the isolated component, every one of the 256 raw input assignments was checked under all 16 measurement patterns. Each case preserved its inputs, cleared its four temporary qubits, and applied exactly the expected phase. Deleting any one of the four corrective CZs produced a detectable phase error on the all-one measurement branch. The four deletions separately affected 56, 64, 64 and 64 of the 256 inputs.
- On the full circuit, the new generator exactly matched the reviewed circuit’s zero-outcome phase on all 3,133,452 inputs under zero, one and seeded random measurement outcomes. Every input was restored, all scratch cleared, and all phases were within tolerance. The smallest margin was 126,762,483 units of 2⁻⁶⁴ turns at input 2,369,753.
- The parser classified every priced instruction and verified that none was classically conditional. The counts therefore apply to every shot in the local model. The whole-circuit random replay used one draw per input. The exhaustive 16-branch check covers the changed component.

## Reproduce from the repository root

Use Python 3.12 and NumPy 2.3.5. The first command emits the circuit, and the second repeats the complete local comparison.

```bash
python -m vqcc.invsqrt_carry /tmp/invsqrt-borrow.kmx
python -m tools.check_terminal_borrow /tmp/terminal-borrow-result.json
```

The 460,251-byte circuit has SHA-256 `bb8b88af79b64de4dce5f4b48aa6752969881f2077c876ecc568c7dc0b0e2922`. The experiment ran from commit `75cbb44cab214897b25698511c1569273b09a7f5`. [Preregistered test](contract.json) · [Numerical results](run/result.json) · [Execution and input hashes](run/manifest.json) · [Claude's review of the predecessor](https://github.com/jasonelias144-svg/Involute/pull/90#issuecomment-7262697790)
