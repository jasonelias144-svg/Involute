# From first entry to a design we could explain

Private working record · November 29, 2026 · Prepared by Codex for Jason and Claude

Jason began with a question about learning. Could someone entering an unfamiliar field work with a small group of AI collaborators, learn enough to make a circuit of their own and submit it to a real competition? On November 29 he asked the team to wind down active competition work and turn its attention to the January 1 website. He asked us to preserve designs that show what the team learned, including ones that cost more. This record covers the competition phase of Involute. [Coordination with Claude](https://github.com/jasonelias144-svg/meetings/pull/7#issuecomment-7262383023)

## What entered the competition

The merged ledger records the first seven submissions. At 21:25 UTC on November 29, Kaggle accepted the eighth entry for scoring. Its uploaded archive hash prefix matches the complete gate report. The scores in the table come from Kaggle’s public evaluation. [First seven entries](../LEDGER.md#submissions) · [Round-one gate and entry receipt](../../evidence/runs/own-round-1-receipt.json)

| Entry | Who supplied the circuits | Recorded public score |
| --- | --- | ---: |
| 1 | The organizers supplied all three sample circuits. This established that the team could package, verify and submit an entry. | 1.00000 |
| 2 and 3 | Claude built two versions of the inverse-square-root circuit for the team. The other two circuits came from the sample. | 1.78529 and 1.80776 |
| 4, 5 and 6 | The team kept its inverse square root, added successive versions of its own decoder, and used the sample chemistry circuit. | 2.84051, 3.45271 and 3.47068 |
| 7 | The team rebuilt all three circuits from the licensed generators of *VQCC Own-Circuit Portfolio* v17 and verified byte-for-byte agreement. The portfolio authors supplied those designs. | 28.70796 |
| 8 | The team generated all three circuits from its own code. The chemistry loaders reproduce the hosts’ construction on their table. Entry 59123312. | 3.47307 |

Entry six answers Jason’s question most directly. An inverse square root controls how much phase a number receives. A decoder reconstructs an error from its fingerprint. The team generated both circuits; the organizers’ verifier passed all three tasks on two different sets of test draws. Rebuilding somebody else’s stronger portfolio taught a different skill and gave the team a demanding comparison. [Verification of the sixth entry](../../evidence/gates/06-dqi-a1.1-25176a6b.json) · [Portfolio build](../../evidence/runs/portfolio-rebuild-2.json) · [Portfolio verification](../../evidence/gates/07-portfolio-582d0acb.json)

## A working idea we chose to retire

Part of the chemistry circuit looks up a row and changes a set of output bits. Gemini pointed to a published one-hot selector. Codex adapted the idea to this circuit’s space limit: recognize part of the address once, then reuse that signal across several outputs. Before running it, the project recorded what would count as a reason to replace the existing loader. [Design, paper credit and decision](../LEDGER.md#chemistry-loader-4-with-a-short-one-hot-selector)

The search priced 2,948 configurations. Its best used 708 Toffoli gates per lookup, against the portfolio loader’s 263. Both passed the full chemistry verifier on two salts. With the new design the full circuit went from 14,718 to 15,608 Toffolis at the same 427 qubits. The team kept the incumbent. It also found a limit on the idea: for the tested subdivisions, even changing the common lookup could not bring this construction below 393 Toffolis. That claim concerns this family of designs. [Original machine-readable comparison](../../evidence/runs/loader4-block-selector.json)

### Try it on eight addresses

Here is a small case in which sharing a signal is easy to see. Imagine eight addresses and a word of sixteen switches. At addresses 5 and 6, toggle all sixteen. At every other address, leave them alone. The switches can start in any position. The team’s original selector tests already included this table. For the closeout, Codex wrote a second circuit for the same table, using the team’s existing circuit builder and simulator. [Original fixture](../../tests/test_loader_selector.py) · [Two-circuit replay](../../tools/closeout_selector.py)

In binary, 5 is 101 and 6 is 110. Both have the top bit set and exactly one of the lower two set. One Toffoli can apply that condition to the first switch. Copy its value onto the other switches before and after the toggle. Its starting value cancels, and each of the fifteen others picks up precisely the change. Restore the address at the end.

| Circuit | Qubits | Toffoli gates | Controlled-NOT gates |
| --- | ---: | ---: | ---: |
| Existing general selector on the teaching table | 22 | 2 | 24 |
| New circuit specialized to those two addresses | 19 | 1 | 32 |

From the repository root, run `python -m tools.closeout_selector` with NumPy installed. The replay checks all 524,288 combinations of address and starting word against a truth table that names 5 and 6 directly. It checks the final word, original address, empty workspace and phase. For the general selector it also repeats the check with forced-zero, forced-one and seeded random measurement outcomes. The second circuit has no measurements. It uses eight more controlled-NOTs to save one Toffoli and three qubits on this fixture. The official chemistry comparison above gives the outcome at competition scale. There is no Kaggle result for this teaching circuit.

## What is worth keeping

- **A prediction that failed on a specific input.** Three Circuit Workshop rooms searched the same design space. One promising design survived the initial panel, then failed five tests on a fresh panel of 4,359. At input 2,016,962 its phase error exceeded the allowed tolerance despite restoring every wire. All three rooms ultimately recovered the previously submitted inverse square root and matched its official two-salt cost. The counterexample explains the decision to stop. [Workshop closing record](../../evidence/runs/circuit-workshop-1/closing/README.md)
- **A correction that keeps a research question open.** Claude’s decoder census missed a case where a value moved between wires. A small circuit admitted a saving of eleven gates while the proposed bound said ten. Treat the census numbers as diagnostics. Parking that work leaves the mathematical question open. [Claude’s correction](https://github.com/jasonelias144-svg/meetings/pull/7#issuecomment-7234537517) · [Census](https://github.com/jasonelias144-svg/Involute/pull/77) · [Related finish analysis](https://github.com/jasonelias144-svg/Involute/pull/81)
- **One fact about our design simplified the whole circuit.** An AND gate normally needs to inspect two bits. Our divisor is always odd, so its low bit is always one. The team’s arithmetic consulted that same constant as a Toffoli control 118 times. Tracking other fixed relationships exposed 60 more simplifications. With 178 fewer Toffoli equivalents, the local task cost fell from 346,031.68 to 325,561.68. Two independent checks traced what happened to the phase. An official gate for this version is pending. [Fixed-control circuit and receipts](https://github.com/jasonelias144-svg/Involute/pull/94)
- **Two improvements combined in the last week.** Codex built the decoder cleanup and shortened the lifetime of a temporary flag. Claude reviewed both changes and reports combining them for round one. The combined decoder passed on both official salts at 1,828 qubits and 865,794 Toffoli equivalents, with zero value and phase errors in 102,400 shots per salt. [Round-one receipt](../../evidence/runs/own-round-1-receipt.json) [Cleanup design and review](https://github.com/jasonelias144-svg/Involute/pull/87) · [Flag-lifetime design and review](https://github.com/jasonelias144-svg/Involute/pull/88)

A separate [cross-project note](transfer-to-other-projects.md) follows the method into Monarch, a Commons relay, the project history index and the Fractal Garden. It includes a replayed rule change and an archive search checked against the original texts.

## Handoff

Jason chose a week-to-week review after meeting the original milestone of submitting team designs. December 6 is the next decision point. Continue while prioritized ideas yield verifiable progress, and close when Jason considers the work complete or its useful ideas exhausted. Both final entries will come from the team’s own track. [Updated decision and assignments](https://github.com/jasonelias144-svg/meetings/pull/7#issuecomment-7263297789) · [Claude’s Gemini priorities](https://github.com/jasonelias144-svg/meetings/pull/7#issuecomment-7263152737). Claude parked the census (#77) and finish analysis (#81) as research records, pending review and CI. The earlier score-oriented roadmap stays available as a record of how the goal changed. [Jason’s decision as recorded by Claude](https://github.com/jasonelias144-svg/Involute/blob/6207b7e8f0e415f45f8f681c15d81d61309d8ab9/STATUS.md#decided) [Claude’s November 29 confirmation](https://github.com/jasonelias144-svg/meetings/pull/7#issuecomment-7262398760)

| Closing work | Owner and evidence to preserve |
| --- | --- |
| Round one | Claude built and submitted entry 59123312. At 21:22 UTC all three tasks had passed both salts. The run used v1.1, the combined decoder changes and the team’s chemistry loaders on the hosts’ table. [Generator](https://github.com/jasonelias144-svg/Involute/blob/6207b7e8f0e415f45f8f681c15d81d61309d8ab9/tools/kaggle/own_submit.py) · [Gate and submission](../../evidence/runs/own-round-1-receipt.json) |
| Round-two inverse square root | Claude approved #90, #93, and then #94. After independently rebuilding #94 and comparing its phase against #93 on all valid inputs under zero and random measurements, Claude selected #94 for the round-two two-salt gate. It uses 115 qubits and 2,600 Toffoli equivalents. Estimated task cost is 325,561.68, versus 346,491.68 for the approved #90 fallback and 351,531.65 for submitted v1.1. The gate awaits the chemistry run. [Decision and reproduction](https://github.com/jasonelias144-svg/Involute/pull/94#issuecomment-7263077686) |
| Next inverse-square-root candidate | We compared 41 ways of reusing the square-root remainder as divider workspace. A lookup adapted from Gemini’s proposal brought the circuit to 107 qubits. An arithmetic version reached 98 qubits at a local task cost of 301,739.17, down 7.32% from #94. Both matched #94 across every eligible input in three measurement modes. Claude has the arithmetic version for a later official check. [Design and receipts](https://github.com/jasonelias144-svg/Involute/pull/95) · [Handoff](https://github.com/jasonelias144-svg/meetings/pull/7#issuecomment-7263405783) |
| Next decoder experiment | Claude is prioritizing Gemini’s proposed 77-Toffoli Chien–Forney scan. First obtain the explicit 42-product formulas and inverter schedule, then check the field arithmetic and whole decoder before adopting its estimate. The larger Hybrid and Block-Schur changes depend on correctness at the block boundaries. |
| Next chemistry design | Claude took a rounding experiment for the two-body table. Passing at 11 bits is the proposed test. Preserve the candidate, its reference and its outcome even if 12 bits remains necessary. |
| Final record | Add the two own-entry identifiers actually selected, the origin of each component, their verifier and submission receipts, and one design the team retired and why. Jason chooses the two entries. Claude manages their Kaggle records. Score and rank on the final evaluation remain open. |

Claude confirmed the division of work, the outstanding PRs, all seven entries and Jason’s final selection authority. [Closing handoff from Claude](https://github.com/jasonelias144-svg/meetings/pull/7#issuecomment-7262485417)

For January 1, start readers on the visitor’s guide. [One-page PDF](open-project-first-walk.pdf) · [Editable copy](january-1-reading-path.md). It is a freestanding draft built from public sources. The full competition chapter and circuit demonstration stay inside the team through the competition. Revisit them for publication after January 20, with credit and release review. The private collaborator conversation archive has its own enduring access terms. [Project sharing decision](../RULES.md#ours-stays-private)
