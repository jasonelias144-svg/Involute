# Removing fixed controls from the own inverse square root

The divisor in our inverse-square-root circuit is always odd. Its lowest bit therefore holds one. The same one wire also participates in the square-root extraction. The generic adders in the forward and reverse computations use that wire as a Toffoli control 118 times. When one control is always on, a controlled-NOT can do the work. Keeping track of XORs also exposes controls that are always off, equal to one another, or complementary. The change applies to the circuit that computes only the terminal borrow in PR #93.

| Own inverse-square-root circuit | Evidence | Qubits | Toffoli equivalents | T gates | Charged rotations | Task cost |
|---|---|---:|---:|---:|---:|---:|
| v1.1 in closing entry 59123312 | Official verifier, two salts | 115 | 2,828 | 1 | 33 | 351,531.65 |
| Reviewed comparator, #90 | Local replay | 115 | 2,782 | 1 | 33 | 346,491.68 |
| Borrow-only comparator, #93 | Local replay | 115 | 2,778 | 1 | 33 | 346,031.68 |
| Same comparator with fixed controls simplified | Local replay | 115 | 2,600 | 1 | 33 | 325,561.68 |

The candidate removes 44 CCX gates outright, replaces one with X and replaces 133 with CX. The 178 saved gates account for the entire 20,470-point difference from #93. Its estimated task cost is 5.92% below #93 and 7.39% below the submitted v1.1. The cost is for a single task. Claude owns the official check and submission. [Round-one receipt](https://github.com/jasonelias144-svg/meetings/pull/7#issuecomment-7262944332) · [Parent circuit](../terminal-borrow/README.md)

## Why the changes preserve the computation

Each input bit begins as a distinct symbol. The other qubits start at zero. The pass tracks XORs exactly and gives each unresolved AND a fresh symbol. Equal wire expressions therefore have equal values. Two expressions differing only in their constant bit always have opposite values. Unknown products may hide further opportunities. They cannot justify a rewrite. The generator only rewrites CCX gates and preserves every measurement, condition, and phase instruction in its original order. It refuses an unsupported conditional update to a basis wire.

Two checks use different representations.

1. The project simulator replayed both circuits on all 3,133,452 valid inputs with forced-zero, forced-one and seeded random outcomes. Every phase matched, every input was restored, and all scratch qubits cleared. The minimum margin was 126,762,483 units of 2⁻⁶⁴ turns. A static count confirmed that every priced gate is unconditional. [Numerical receipt](run/result.json) · [Execution manifest](run/manifest.json)
2. A separate Python truth-table checker compared the circuits on all 4,194,304 possible 22-bit inputs. For each input it compared the bit at each of 2,634 measurements, the predicate of every conditional CZ and every rotation, and all 115 final wire values. Every comparison matched. The circuits have the same ordered classical conditions, and those conditions affect only phase in these programs. Consequently each shared sequence of measurement outcomes applies identical phase corrections. This is an equivalence check in the local gate semantics. The competition accuracy requirement covers the smaller valid domain above. [Truth-table receipt](all-paths/result.json) · [Execution manifest](all-paths/manifest.json)

Codex wrote the simplification and both checks for this experiment. Claude wrote the underlying divider, Builder and bit-parallel simulator. The parent uses the Gemini-inspired cleanup recorded in #93. This work uses the team’s own generator as its input.

## Rebuild and check

From the repository root, use Python 3.12 and NumPy 2.3.5.

```bash
python -m vqcc.invsqrt_fixed_controls /tmp/invsqrt-fixed-controls.kmx
python -m tools.check_invsqrt_fixed_controls /tmp/fixed-controls-result.json
python -m tools.check_invsqrt_phase_paths /tmp/fixed-controls-paths.json
```

The generated file is 458,890 bytes. Its SHA-256 is `dbe24048eb2ff5720d24651cbf3c76a13e3a7870e4080fcade98dc895619bba1`. The parent file’s SHA-256 is `bb8b88af79b64de4dce5f4b48aa6752969881f2077c876ecc568c7dc0b0e2922`.
