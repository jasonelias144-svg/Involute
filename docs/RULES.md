# The competition's rules, as they bind us

From the competition's rules page and overview, read on 2026-11-23
(https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/rules).
The rules page is the authority; this is our summary of what we must keep.

## Who and how

- **One account.** Only one Kaggle account per person may enter or submit.
  The founder's account that accepted the rules is the only one we use.
- **Team:** at most five members. AIs are tools, not members. Teams may
  merge until 2027-01-13 (the team merger deadline), if their combined
  submissions fit the limit; prize money is split evenly unless the team
  agrees otherwise.
- **Submissions:** at most five a day; up to two final submissions chosen
  for judging. Scoring takes about 45 minutes.
- **Dates:** entry and team merger deadline 2027-01-13; final submissions
  2027-01-20, 23:59 UTC. The longest-leader prize counts until 2027-01-04.

## Code and data

- **No private sharing outside the team** of competition code or data.
  Sharing with all participants on the forums is allowed, and so are
  public Kaggle notebooks. Hence this repository stays private until the
  end.
- **Competition data** may be used for any purpose, but must not be passed
  to anyone who has not agreed to the rules. We keep it out of the
  repository (`.gitignore`) and send the AIs our own designs and public
  material, not the data files.
- **AI tools and external data** are allowed if every participant could
  obtain them at a reasonable cost (the "Reasonableness Standard").

## If we win anything

- The winning submission and the code that made it are licensed under
  Apache 2.0, and we deliver the code with documentation good enough to
  reproduce it. (This repository is CC0 when public; the winning code is
  also given under Apache 2.0, as the rules require.)
- The milestone and longest-leader prizes need public notebooks.
- Prize documents (eligibility, tax forms) are the founder's.

## How scoring works

- The score is the geometric mean of three ratios, reference cost over our
  cost, one per task; the reference circuits score 1.0.
- Task costs: `invsqrt` qubits × (Toffolis + T/4); `dqi` R(ε) × qubits² ×
  Toffolis; `dfthcsos` λ_eff × Toffolis × qubits, with every ANGLE circuit
  at most 128 qubits wide.
- The verifiers draw their random inputs and measurement outcomes from a
  hash of the submission and a salt. The final grading uses a private
  salt, so a circuit that fails rarely can pass on the public board and
  fail on the private one. We check every circuit under several salts.
