# Borrowing square-root workspace during division

Our 14/34 inverse-square-root circuit keeps the square-root remainder live while division needs a second work register. The low bits of that first remainder can be recovered from the root. We cleared them, let the divider use the very same physical wires, and restored them before reversing the square root.

| Complete own circuit | Physical qubits | Toffoli equivalents | Single-task cost | Evidence |
|---|---:|---:|---:|---|
| Submitted v1.1, entry 59123312 | 115 | 2,828 | 351,531.65 | Official two-salt checks |
| #94, with fixed controls simplified | 115 | 2,600 | 325,561.68 | Prior local control for this experiment |
| Lookup with eight borrowed bits | 107 | 2,648 | 308,049.91 | All-input local replay |
| Modular square with seventeen borrowed bits | 98 | 2,848 | 301,739.17 | All-input local replay |

All four use one T and 33 other charged rotations. The best of the 41 configurations tested saves 17 qubits at the price of 248 Toffoli equivalents against #94. Its estimated inverse-square-root cost falls 7.32%. Its implied improvement in the overall geometric mean is 2.57% if the official cost matches, the other two task costs stay fixed, and the submission passes. The verified public score of entry 59123312 is 3.47307. That entry used v1.1. [Earlier circuit review](https://github.com/jasonelias144-svg/Involute/pull/94#issuecomment-7263077686) · [Weekly work split](https://github.com/jasonelias144-svg/meetings/pull/7#issuecomment-7263297789)

## Why the wires can be lent

Let N be the integer presented to the square root, and q its final integer root. At the last step, the trial odd root is t = 2 floor(q/2) + 1. The step keeps the signed difference R = N − t². A nonnegative difference accepts the odd trial as q. A negative difference gives the preceding even integer as q and keeps the negative R. Thus t is q with its low bit set in either case.

Our generator shifts the radicand left by 28 bits. For every tested width w, N is zero modulo 2ʷ. The low w remainder bits therefore encode −t² modulo 2ʷ. The divider preserves the root and returns its own work register to zero. This allows a reversible exchange between the residue and zero on precisely those w remainder wires.

The lookup uses the Boolean Möbius transform proposed in Gemini’s packet to express the residue bits as XORs of shared input products. It uses the team’s existing transform and a depth-first product evaluator. The arithmetic alternative uses the map r ↦ −t² − r (mod 2ʷ), which is its own inverse. It starts by complementing r and subtracts the shifted rows of t² − 1. Claude wrote the original square root and divider. Codex derived the loan from its remainder representation, implemented both alternatives, and checked the compiled circuits. This tests an application of Gemini’s lookup design and width-versus-cost comparison.

## Experiment and limits

- We built 15 lookup configurations (width 0 through 14) and 26 arithmetic configurations (width 1 through 26). We priced each whole circuit under #94’s phase precision, then checked the cheapest in each family against the actual target. Width zero reproduced #94 byte for byte. The 26-bit arithmetic version rises to 108 physical qubits and a cost of 371,408.88 because preparing the loan itself needs temporary wires. Even the 96-qubit, 19-bit version costs 301,917.23. [Lookup sweep](run/result.json) · [Arithmetic sweep](square/result.json)
- Both selected circuits matched the parent’s phase on all 3,133,452 legal inputs in forced-zero, forced-one and seeded-random measurement runs. They restored the input, cleared all scratch, and kept a minimum margin of 126,762,483 units of 2⁻⁶⁴ turns. Other widths have compiled counts and conditional cost estimates. [Lookup contract](contract.json) · [Arithmetic contract](square-contract.json)
- A separate truth-table check covered both directions of the loan on 128 low-root bit patterns for the lookup and 65,536 for the arithmetic version. It checks that no omitted root bit is used. At each measurement, the correcting CZ had precisely the measured predicate on all those inputs. The local loan gadget consequently cancels the phase for either outcome at each measurement, including all 134 corrections in the 17-bit implementation. [Boundary results](boundary.json)
- The prediction about the residue was also tested against the actual square-root arithmetic on a small exhaustive fixture, including both even and odd roots. The competition verifier and submission remain with Claude.

## Reproduction

From the repository root with Python 3.12 and NumPy 2.3.5:

```bash
python -m vqcc.invsqrt_root_workspace 17 /tmp/invsqrt-root17.kmx --method square
python -m tools.check_invsqrt_root_workspace /tmp/square.json --method square
python -m tools.check_invsqrt_root_workspace /tmp/lookup.json --method lookup
python -m tools.check_root_workspace_boundary /tmp/boundary.json
```

The 481,377-byte arithmetic circuit has SHA-256 `0070ead0e38498e0a139e5a7691e71b2be762211313388630c47456d85e63a0f`. The 457,645-byte lookup circuit has SHA-256 `2950076b059fbb69c468259d187b1cbe3eda6a777eaf815d49913bc731619e8c`. The first sweep used the lookup-only generator at `8316a35`; the second used the two-method generator at `66d612a`. [First run manifest](run/manifest.json) · [Second run manifest](square/manifest.json)
