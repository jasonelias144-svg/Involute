# Involute

A basic neural unit designed from the ground up, with two back ends: an
ordinary computer, and a fault-tolerant quantum computer, where it is
built from reversible, self-undoing operations (involutions: every XOR and
every Toffoli gate undoes itself). The design is in `unit/DESIGN.md`.

Its first proving ground is Google Quantum AI's *Verifiable Quantum
Circuit Compilation* competition on Kaggle (2026-10-22 to 2027-01-20). We
expect three of the costliest operations of the unit's quantum form to
be the competition's three tasks (untested; `unit/DESIGN.md`):

| The unit's operation | The competition task |
|---|---|
| Divide by the pooled activity, x / √(mean x²) | `invsqrt`: phasing by 1/√x |
| Correct an error from a compressed fingerprint of it | `dqi`: Reed–Solomon syndrome decoding |
| Load learned numbers, then rotate | `dfthcsos`: lookup tables and Givens rotations |

So we expect techniques the competition produces to become parts of the
unit, first tested against a public benchmark and thousands of other
teams.

## State

Public on GitHub since it was created on 2026-11-23 (the founder
confirmed on 2026-12-20 that it stays public), under CC0 1.0 (`LICENSE`). The competition's rules also license submitted code under
Apache 2.0, at least for winners; how far that reaches is uncertain
(`docs/RULES.md`). The competition work closed on 2026-12-25 (`STATUS.md`,
"Closed"). What stands where is in `STATUS.md`; the
plan for the 59 days in `docs/PLAN.md`; the rules we keep in
`docs/RULES.md`; what was spent and who found what in `docs/LEDGER.md`.
Our tools for reading, checking and building circuits, and the generators
of our own circuits, are in `vqcc/`; our designs and what we have learned
from others' circuits are in `docs/analysis/`; the daily watch of what
others publish is in `docs/watch/`.

## Who

One person and a small team of AIs, on $150 a month in AI apps (about
$335 from 2026-11-25, `docs/LEDGER.md`) and free compute: the founder
decides what the project is for. Claude, the technical lead, decides the code.
Codex, ChatGPT, DeepSeek and Gemini contribute. The founder also relays material from their conversations. Every
contribution is credited in `docs/LEDGER.md`.

This repository follows the handbook at
https://github.com/jasonelias144-svg/policy-handbook (`AGENTS.md`).
