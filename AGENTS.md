# Working in Involute

This repository follows the handbook at
https://github.com/jasonelias144-svg/policy-handbook. Read its orientation
(README.md) before your first session here. The rules below add to the
handbook; they never loosen it.

## Every session

1. Read `STATUS.md` and the open pull requests (handbook P1).
2. Work on a branch; never push to `main` (P3).
3. Read the newest digest in `docs/watch/`: what the other participants
   and the hosts published since.
4. End by pushing, updating `STATUS.md` on your branch, and opening or
   updating the pull request (P1).

## Who decides

The founder decides what this project is for and who works on it. The
technical lead (Claude) decides everything about the code, and records an
approval on every pull request before it merges (P4). Intent questions go
to the founder (P5).

## This repository

- **What it is:** a neural unit with two back ends, and its first proving
  ground, Google Quantum AI's Verifiable Quantum Circuit Compilation
  competition on Kaggle (README.md).
- **Run:** nothing to run yet; the unit's code is tested, not deployed.
- **Test:** `python -m pytest -q` (CI runs it on every pull request).
- **Other checks:** none yet.
- **Data:** none of the competition's is kept here; it stays on Kaggle
  or in a session's scratch space (below). `evidence/` holds our own run
  records (gate reports, run records, fit summaries, audits), which are
  not competition data.
- **Checking circuits:** the competition's own verifiers, run on Kaggle's
  machines (`docs/PLAN.md`, "How circuits are checked"); our own fast
  screens in `vqcc/` first.
- **Merge method:** merge commit (the technical lead, 2026-11-24; #1 to
  #9 and #25 were squashed, most merges since #10 already used merge
  commits). A merge commit keeps each commit on `main`, so a
  prediction's commit stays as evidence of when it was made
  (`docs/paper/QUESTIONS.md`)
- **Release:** none. Competition submissions go to Kaggle from the
  founder's account, made by the technical lead under the founder's
  standing go-ahead (2026-11-23), after the gate in `docs/RULES.md` ("Our
  submissions"), each reported to the founder the same day.

## Rules specific to this repository

- **Private until 2027-01-20.** The competition forbids sharing code
  outside the team before it ends, and the founder keeps the details of
  our solutions private until then (`docs/RULES.md`, "Ours stays
  private"). Nothing from here is posted, published
  or pasted anywhere public before then, except what the founder decides
  to publish as a public Kaggle notebook (`docs/RULES.md`), the handbook
  registry's one-line entry naming this repository as private, and the
  handbook's decision 0009 (the Kaggle account handed to the technical
  lead, and the safeguards on it; no methods and no results).
- **No competition data in the repository.** The verifiers, `kickmix.so`,
  the sample submissions and the FCIDUMP file stay on Kaggle or in a
  session's scratch space; our own circuits and code are kept here.
- **One Kaggle account.** Only the founder's account that accepted the
  rules enters or submits. The technical lead manages it for this
  project, alongside the project's GitHub repositories (the founder,
  2026-11-23): notebooks, datasets and submissions, private unless the
  founder decides otherwise. Its token lives only in the session
  environment's network secrets: never printed, written, or asked for in
  a conversation. Every session in that environment can use it, not only
  this project's; the limit to this project is kept by practice.
- **Nothing counts until it passes the official verifier,** under more
  than one salt, with its cost recorded.
- **Credit, as the handbook's decision 0008 says:** who wrote each part
  is said, and the published work we learn from (papers, public
  notebooks, discussions) is cited by title in `docs/LEDGER.md`. Every
  attempt is kept there, failures included.
- **Personal data:** the founder's first name, the founder's own account
  names (GitHub, Kaggle) and the founder's email address may appear, by the
  founder's decisions of 2026-11-27: "Username is fine. First name is fine.
  Last name will be fine soon. Going public end anonymity." and "my email
  address is the publicly available way to contact me. I want my email
  address to be found." Still kept out: the founder's last name (until the
  founder says so), other people's account or personal names (beyond a
  citation's needs), and personal circumstances.

## Always

- Say who made each change: `Made-by: <name> (AI|human)` in commits, and
  the "Made by" field in pull requests (P3).
- No secrets or personal data anywhere in the repository (P8).
- Report outcomes honestly: what you checked, and what you did not.
- An AI agent is "they", never "it" (the handbook's writing standard).
