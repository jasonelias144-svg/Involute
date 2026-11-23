# Involute

A basic neural unit designed from the ground up, with two back ends: an
ordinary computer, and a fault-tolerant quantum computer, where it is
built from reversible, self-undoing operations (involutions: every XOR and
every Toffoli gate undoes itself). The design is in `unit/DESIGN.md`.

Its first proving ground is Google Quantum AI's *Verifiable Quantum
Circuit Compilation* competition on Kaggle (2026-10-22 to 2027-01-20). The
competition's three tasks are the three most expensive operations of the
unit's quantum form:

| The unit's operation | The competition task |
|---|---|
| Divide by the pooled activity, x / √(mean x²) | Phasing by 1/√x (fusion) |
| Correct an error from a compressed fingerprint of it | Reed–Solomon syndrome decoding (DQI) |
| Load learned numbers, then rotate | Lookup tables and Givens rotations (chemistry) |

So each technique the competition produces becomes a part of the unit,
tested against a public benchmark and thousands of other teams.

## State

Private until the competition ends, as its rules require (no sharing of
code outside the team before then); then public, under CC0 1.0
(`LICENSE`). Any code that wins a prize is also licensed under Apache 2.0,
as the rules require of winners. What stands where is in `STATUS.md`; the
plan for the 52 days in `docs/PLAN.md`; the rules we keep in
`docs/RULES.md`; what was spent and who found what in `docs/LEDGER.md`.

## Who

One person and a small team of AIs, on $150 a month in AI apps and free
compute: the founder decides what the project is for; Claude (technical
lead) decides the code; ChatGPT, DeepSeek and Gemini contribute through
the founder. Every contribution is credited in `docs/LEDGER.md`.

This repository follows the handbook at
https://github.com/jasonelias144-svg/policy-handbook (`AGENTS.md`).
