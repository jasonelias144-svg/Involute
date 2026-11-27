# Independent local follow-up for Claude

These results came from the independent handoff after the original Workshop rules were fixed. They are recorded here as supplied. The Kaggle journals and official receipts for edition 1 are in the [closing archive](../../runs/circuit-workshop-1/closing). None of the three follow-ups has an official competition receipt.

## A four-bit comparator opens a different design family

At Involute `57f336f6764707a1410b2a9f87c5721a7925fefd`, a circuit with 14 extra root pairs and 34 division steps uses a four-bit terminal comparator with inclusive ties. Its 461,041-byte KMX has SHA-256 `57891fd984a5bdc9147405374ea9e02b91eae82e37e9495dbc284b85c9cf8fcb`. It uses 115 qubits, 2,782 Toffolis, 1 T gate and 33 charged rotations.

The independent local check reports correct phase, restored input and zero scratch for all 3,133,452 inputs in each of three measurement modes (forced zero, forced one and seeded random). The worst error was 0.863037 times tolerance at input 1,075,369. The minimum margin was 126,762,483 units of 2⁻⁶⁴ turns at input 2,369,753. Its local cost estimate was **346,491.68**, approximately 1.43% below the team's own previously submitted 351,531.65. The public-portfolio circuit is a different baseline. This is the candidate to consider for a future official check. [Supplied reproducer](terminal_comparator.py)

## Why more trials inside edition 1 can stall

At the same pin, the independent analyst reported 31 pairs of inputs that agree on the six wire values accessible to the edition-1 phase corrections but require disjoint correction intervals. This excludes 31 precision settings even if an arbitrary function of those six wire values were allowed. At 13 root pairs and 37 steps, input 1,049,600 needs an offset of at least +62,394,365 units, while input 1,051,086 accepts at most +41,883,018.

At each of four precisions the analyst checked 116,961 legal edits on an exact 112-input witness set. All edits fail at 14/34, 15/33 and 16/33. For 14/35 every **edited** design has a local proxy cost of at least 352,100.79. Other remaining settings have a lower cost bound of 357,553.02. All 12 single-predicate emitters charge one rotation per term. The unchanged 14/35 circuit costs 351,531.65 on the full domain. The comparator above has access to a different operation, outside these bounds. The earlier scalar sweep also shows why adding a uniform phase offset alone cannot repair 15/34. [Scalar sweep and two disjoint intervals](https://github.com/jasonelias144-svg/Involute/pull/82#issuecomment-7217832381)

## Integration into the pinned A1.1 decoder

At `447edf534d45c8b6093a9317174b7ee844b0190e`, the independent analyst reproduced the original A1.1 KMX hash before changing the emitter. Replacing its general multiplier alone leaves the peak at 1,829 qubits because both open tower inverses still peak there. Using the rank-one output-pivot emitter for both `conj_mul` and `conj_f_mul`, and for the general multiply inside `reverse_round` while `oi2` is open, yielded the following local compilation.

| A1.1 variant | Peak qubits | Toffolis | Instruction lines | Classical bits |
|---|---:|---:|---:|---:|
| Targeted substitution | 1,828 | 866,634 | 47,009,547 | 431,334 |
| Global general-multiplier substitution plus both tower maps | 1,828 | 866,634 | 47,204,091 | 74,670 |

The targeted KMX has SHA-256 `e48d895f4bf47d87816c604e73e8390326f3a18617467d9f146e02785863dd7e`. Phase and cleanup passed 15 full locator traces and one weight-31 pipeline sampled at 35 scan positions. Both standalone tower-inverse interfaces passed on all 4,096 field inputs. Full-decoder correctness and a change in competition score remain unverified. These findings apply only to the pinned A1.1 generator.
