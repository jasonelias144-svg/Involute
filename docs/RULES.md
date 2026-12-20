# The competition's rules, as they bind us

From the competition's rules page and overview, read on 2026-11-23
(https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/rules).
The rules page is the authority; this is our summary of what we must keep.

## Who and how

- **One account.** Only one Kaggle account per person may enter or submit.
  The founder's account that accepted the rules is the only one we use.
  A second account, opened by the founder on 2026-11-23 in the belief
  that a new email address allowed it, was deleted about ten minutes
  later, when its phone check pointed to the first; nothing was done on
  it. Kaggle's "Multiple Accounts" notice from that day still shows (the
  founder, 2026-11-25).
- **Team:** at most five members. AIs are tools, not members. Teams may
  merge until 2027-01-13 (the team merger deadline), if their combined
  submissions fit the limit; prize money is split evenly unless the team
  unanimously opts otherwise and tells Kaggle before prizes are issued.
  Until a merger is complete, no code is shared with another team (C6(a)).
- **Submissions:** at most five a day; up to two final submissions chosen
  for judging. Scoring takes about 45 minutes.
- **Dates:** entry and team merger deadline 2027-01-13; final submissions
  2027-01-20, 23:59 UTC. The longest-leader prize counts until 2027-01-04.

## Code and data

- **No private sharing outside the team** of competition code or data.
  Sharing with all participants on the forums is allowed, and so are
  public Kaggle notebooks. This repository was planned to stay private
  until the end; it has been public since it was created, and the
  founder confirmed on 2026-12-20 that it stays public (`STATUS.md`,
  "Open questions", on the forum condition).
- **Competition data** may be used for any purpose, but must not be passed
  to anyone who has not agreed to the rules. We keep it out of the
  repository (`.gitignore`) and send the AIs our own designs and public
  material, not the data files. If it could have reached anyone who has
  not agreed to the rules, we must tell Kaggle immediately (rule B4(b),
  Data Security).
- **AI tools and external data** are allowed if every participant could
  obtain them at a reasonable cost. The competition host, with Kaggle,
  applies this "Reasonableness Standard" and may exclude a tool.

## Publication and write-ups

Read on 2026-11-24 from the rules page, for the write-up planned in
`docs/PLAN.md` ("The milestone of 2027-01-01"). This is our reading, not
legal advice. Not read for this: Kaggle's own Terms of Use, and the
Overview and Data pages, whose content section A brings into the rules.

What the rules say:
- **C5(d), Private Sharing,** in full: "No private sharing outside of
  Teams. Privately sharing code or data outside of Teams is not
  permitted. It's okay to share code if made available to all
  Participants on the forums."
- **C6(a), Private Code Sharing:** during the competition period, no
  private sharing of "source or executable code developed in connection
  with or based upon the Competition Data or other source or executable
  code relevant to the Competition".
- **B4(b), Data Security:** we must not "transmit, duplicate, publish,
  redistribute or otherwise provide or make available the Competition
  Data to any party not participating in the Competition". No end date
  is given.
- **B4(a), and the header "DATA ACCESS AND USE: Apache 2.0":** the
  Competition Data may be used "for any purpose, whether commercial or
  non-commercial, including ... for academic research and education".
  This pulls against reading B4(b) as binding for ever; the conflict is
  recorded here and not resolved.
- **C18, Definitions:** the Competition Data include "any prototype or
  executable code provided on the Competition Website", so kickmix and
  the verifiers are Competition Data.
- **B5(c):** a winner may have to give the sponsor "a detailed
  description of methodology", enough to reproduce the approach, with a
  link to a code repository.

Our reading. C5(d)'s first sentence names no object. We read it as the
heading of the next sentence, which names code and data. On that
reading, the rules name only code and data, and they are silent on
prose: on papers, write-ups, or a method described in words. Silence is
not permission. A stricter reader could take "No private sharing outside
of Teams" to cover a methods write-up sent privately before the
competition ends. That risk is the founder's to weigh (`STATUS.md`,
"Open questions").

What we do (the technical lead's proposal; the founder decides on the
open question):
- **Before 2027-01-20,** nothing that reveals our circuits' designs goes
  to anyone outside the team, in any form. AIs are tools, not members
  ("Who and how"), so our briefs to them are not affected. What goes with the funding application
  is the method of working (predictions committed first, claims
  checked, failures kept, independent review) and facts that are
  already public, such as our public leaderboard score. It has no code,
  no Competition Data, no link to this repository and no account of how
  our circuits work. The full write-up stays inside the team until
  01-20, and nothing is published before then.
- **After 2027-01-20,** the full write-up and our code may be published.
  Under C6(b) the code may already be under an open-source licence ("If
  we win anything", below). If we win, the write-up is the draft of the
  description B5(c) asks for.
- **Always,** the Competition Data stay out of any write-up and any
  public repository. They are cited by name and link, never copied,
  which is safe whichever way the conflict above is read. Public work by
  others is credited by title, under its own licence.

## If we win anything

- **Licences: the reading is uncertain.** Two clauses apply.
  - B5, Winners' License: "You hereby license and will license your
    winning Submission and the source code used to generate the
    Submission under Open Source License Apache 2.0."
  - C6(b), Open Source, in the general rules: "You hereby license your
    Submission and the source code used to generate the Submission under
    the Open Source Initiative license presented on the Competition
    Website (see http://www.opensource.org) that in no event limits
    commercial use of such code or model containing or depending on such
    code." It names no condition on winning, but its next sentence
    speaks of "your winning solution".
  - So every submission's code may already be under an open-source
    licence (Apache 2.0, the one the website names), or only a winner's.
    Either way, the CC0 dedication when this repository becomes public
    is compatible: CC0 adds permissions and takes none away.
  - **Decided** by the founder, 2026-11-23 (`STATUS.md`): the repository
    stays CC0, and submitted code is licensed under Apache 2.0 as the
    rules ask.
- A winner delivers the code with documentation good enough to
  reproduce it.
- The milestone and longest-leader prizes need public notebooks. The
  milestone prize's date (2026-11-20) has passed.
- Prize documents (eligibility, tax forms) are the founder's.

## What the hosts have ruled

From the competition's discussion board (`docs/watch/`); the rules page
stays the authority.

- **A generator for every circuit** (topic 752010, posted 2026-10-23;
  both replies below are dated "a month ago" on the page, read
  2026-11-23). A host: "For prize eligibility, a circuit generator that
  produces the exact circuits must be provided. The requirement applies
  for all benchmarks and all prizes." Kaggle staff, in a reply that says
  the hosts' follow-up is still to come, called this "a general best
  practice in the meantime": "prize-winning submissions are expected to
  include the complete code and generators needed to reproduce the
  submitted circuits and verify their open-source license lineage".
  Hence every circuit we enter for a prize is built by a generator: our
  own code in this repository, or, since 2026-11-24, public generator code
  that our code runs and checks ("Our submissions", item 2). The
  competition's own sample, submitted only as a test, is the one circuit
  built by neither.
- **No public circuit files as inputs** (topic 756131; a host's reply
  dated "4 days ago" on the page, read 2026-11-23): "As mentioned before,
  to be eligible for prizes, the submission must contain the logic that
  generates the entire kmb / kmx submission file. Submissions which take a
  public kmx / kmb file as input and perform further optimizations on top
  of it would not be eligible." Follow-up questions (topic 761020: stored
  fit outputs, byte-for-byte reproduction, public non-circuit data, public
  code, the single-task prize, generation time) are partly answered by
  topic 768065 below.
- **The consolidated rule for all cash prizes** (topic 768065, a host, posted
  2026-12-14 and updated 2026-12-15; read 2026-12-20, `docs/watch/2026-12-20.md`):
  - "Winners must deliver an Apache-2.0 artifact (source code, rebuild
    instructions, and methodology documentation) that programmatically
    generates every submitted `.kmx` / `.kmb` file."
  - Not eligible: "Taking external pre-compiled `.kmx` / `.kmb` files as
    input, embedding raw circuit text, or unexplained gate/table dumps."
    Intermediate files written and read within our own pipeline are fine.
  - Allowed generators: "Our official reference generators (and starter
    `submission.npz`), eligible public open-source generators under a
    compatible permissive license (preserving required
    `LICENSE`/`NOTICE`/attribution), or your own generators written from
    scratch (including re-implementations of publicly described ideas)."
  - Saved fit outputs (`submission.npz`, angles) "are allowed if you include
    the optimization/search code that finds them (bit-identical reruns aren't
    required)".
  - Single-task prizes: "All three tasks in a winning selected final
    submission must satisfy the generator rule (you can use the official
    reference generators for the other two tasks if focusing on one)."
  - Reusing open-source `.kmx` / `.kmb` files is permitted for the
    leaderboard and medals, "just not cash prizes".
  - **What it means for us:** our own track already meets it. It starts from
    the starter `submission.npz`, and the fit code for the gauged table is in
    this repository. The Apache-2.0 artifact matches the founder's decision of
    2026-11-23 under [If we win anything](#if-we-win-anything). A prize
    package also needs rebuild instructions and a methodology document. The
    edge cases asked in that topic's replies have no host answer yet.
- **Open, without a host answer yet** (read 2026-11-23): whether the
  final evaluation adds checks beyond the published verifiers (topic
  755427, posted 2026-11-03), and whether R may clear workspace that
  depends on the input (topic 755302, posted 2026-11-03; the verifier
  already fails it, since R on a 1 flips the phase at random).

## What the metric checks before the verifiers

From the published metric notebook ("Google Quantum AI Metric"). Any one
failing rejects the whole submission, even when every verifier passes:

- the archive holds exactly one `invsqrt.kmx` or `.kmb`, one `dqi.kmx` or
  `.kmb`, and one `dfthcsos/` folder, searched through every folder;
- `dfthcsos/` holds `angle_k_0` … `angle_k_<n-1>`, each once, with no
  gaps, and one `submission.npz`;
- only kickmix's listed instructions; every qubit and bit id below
  699,050; at most 1 register (`invsqrt`), 4,165 (`dqi`) or 128 (each
  ANGLE circuit); every register named;
- the `.npz` arrays are plain numbers in the `.npy` 1.0 format, floats,
  and `tree_edges` integers, little-endian, of the expected shapes, and
  at most 2²⁶ bytes in all;
- each file the metric reads is a regular file, not a link.

Each task is verified once per leaderboard split, each split with its own
secret salt of at least 32 characters.

## Our submissions

The founder's standing go-ahead (2026-11-23, quoted in `STATUS.md`) has
no conditions: the technical lead submits from the founder's Kaggle
account, and manages that account for the project alongside its GitHub
repositories.

**Safeguards, the technical lead's own** (not the founder's; handbook
decision 0009 records them the same way). Every submission:

1. passes our gate first (`tools/kaggle/gate.py`, run on Kaggle): the
   metric's file checks above, then all three official verifiers under
   two salts, the empty one and one of ours, with every result kept;
2. is built from code in this repository (the generator rule above),
   or by public generator code under an open licence that code in this
   repository runs and checks, or it is the competition's own sample,
   said so. For public generator code (the technical lead's reading of
   the founder's decision of 2026-11-24, `STATUS.md`, and of the hosts'
   ruling above):
   - each circuit file in the submission is produced by the generator in
     our run, and a circuit file the public work publishes is never
     copied into a submission in its place; where the generator should
     reproduce that file, the run checks it does, byte for byte;
   - the generator's own inputs are used as it ships them, not listed one
     by one: the run's record pins the two re-packed archives and the
     chemistry table by their hashes; the other files (the chemistry
     generator's plans and compiler, for one) are pinned only by the
     dataset's version and checked by their outputs. Some are more than
     source code: fitted tables
     (the chemistry table, `submission.npz`, taken as fitted and not
     refitted by us) and, in one case, a 45-operation arithmetic macro
     inside the source. Whether the hosts count such inputs as part of
     the generator is not yet answered (topic 761020);
   - it is credited by title in `docs/LEDGER.md`. Its licence's NOTICE
     file stays unchanged with the code, and goes with any package of it
     we pass on (a prize package; this repository if the code ever enters
     it); where the licence asks for the original builder to be named in
     the credit, the name appears there and only there (the founder: "no
     names, unless necessary"). A Kaggle submission carries only the
     files the metric reads, so it carries no NOTICE; whether the licence
     asks for one there is not settled (open question in `STATUS.md`),
     and no extra file goes into a submission until the metric has been
     seen to accept it;
3. is reported to the founder the same day, and recorded in
   `docs/LEDGER.md` with its archive's SHA-256 and its scores.

At most five a day (the rules). The two final submissions are left to
the founder unless they say otherwise, and so are team invitations and
mergers on the account: people are the founder's to decide.

**Two tracks** (the founder, 2026-11-24: "We should keep two entries:
one built from a public portfolio and one not. We can run two parallel
tracks and only submit the one that is eligible."):

- **the portfolio track** builds on public generator code under item 2
  above. A change of ours to that code (Theorem 19 in the `invsqrt`
  generator, say) lives in this repository under the code's licence,
  with its NOTICE beside it, and each file we change says that we
  changed it (Apache 2.0, section 4(b)); such files stay under Apache
  2.0 inside this CC0 repository. A circuit file it changes can no longer
  match the published file, so for that file the official verifiers
  under two salts take the place of the byte-for-byte check;
- **our own track** is built from code in this repository and the
  competition's own materials (kickmix, the verifiers, the starter kit
  and the data), and from nothing else. The competition's sample circuit
  may stand in for a task we have no circuit of our own for yet, said
  so, as in item 2 above; it is never one of our own track's finals.
  - **What may be used:** ideas from published work, credited by title,
    as before the portfolio. Public code may be taken apart to learn how
    it works (the founder: "We can still reverse engineer the public
    code without using it."): we read it, write down what it does and
    why in our own words in `docs/analysis/`, and write our own code
    from that note, never by translating theirs line by line. Shapes,
    parameters and constants learned that way, such as a
    factorization's shape, are ideas, and are credited.
  - **What is an input, and is not used:** their files of any kind:
    code, fitted tables, circuit files. Their files are read as text
    here; their code runs on Kaggle only for the portfolio track or to
    measure it, never in an own-track build.
  - **How it is checked:** an own-track build attaches no Kaggle dataset
    other than the competition's own and ours, which hold only files
    built from this repository, and its run's record says so.

Running public code is a first step, not the goal (the founder: "Knowing
why something works, not just that it works."). Every public piece the
portfolio track runs gets a note in `docs/analysis/` that explains what
it does and why it works. The test of understanding is a prediction:
our own model gives its qubits, Toffolis or error before we measure
them, and the note records both numbers.

The technical lead's reading of the founder's "only submit the one that
is eligible": both tracks go to the board as they improve, so that each
is measured. For the two final submissions, only a track the hosts'
rules allow goes in; if both are allowed, the choice stays the
founder's. The finals are chosen explicitly: on Kaggle's usual rule,
when none are chosen the best-scoring submissions are taken, which
would be the portfolio track's even if it were ruled ineligible (to be
confirmed against this competition's rules before the finals).

The recommendation the founder answered also asked that each submission
beat our own previous best. The gate drops that condition: a test, such
as the first submission (the sample), or a probe of the leaderboard need
not beat it, and the two finals, not the best score, are what is judged.

## Ours stays private

The founder (2026-11-23): "we will keep the details of our solutions
private until after the competition." What follows is the technical
lead's reading of what that takes, until 2027-01-20:

- our Kaggle notebooks and any Kaggle datasets of ours stay private
  (this repository is public, by the founder's decision of 2026-12-20,
  "Code and data" above);
- nothing about our methods or circuits is posted on the forums or
  anywhere public; a question to the hosts or a report of a verifier
  fault may be posted only if the founder agrees and it reveals nothing
  of our methods;
- our designs or code go into ChatGPT, DeepSeek or Gemini only while the
  setting that lets each app train on conversations is off in the
  founder's accounts (switched off by the founder on 2026-11-23,
  `STATUS.md`, "Decided"); every brief marks what is ours and private,
  and is kept in `docs/briefs/`;
- our material (this repository, our briefs, our collaborators'
  checkpoints and records) is not put into an AI app's publishing or
  sharing features, such as a public site or a public link (a lapse on
  2026-11-24, `STATUS.md`, "Log");
- what we learn from public work is credited, by title, in
  `docs/LEDGER.md`, and in a write-up if one is made; a
  name appears only where a licence requires it (the founder: "no names,
  unless necessary");
- a consequence, for the founder to confirm (`STATUS.md`): with no public
  notebook of ours, we cannot win the longest-leader prize, which needs
  public notebooks and counts until 2027-01-04.

## How scoring works

- The score is the geometric mean of three ratios, reference cost over our
  cost, one per task; the reference circuits score 1.0.
- Task costs: `invsqrt` qubits × (Toffolis + T/4); `dqi` R(ε) × qubits² ×
  Toffolis; `dfthcsos` λ_eff × Toffolis × qubits, with every ANGLE circuit
  at most 128 qubits wide.
- A failure on any one task fails the whole submission.
- `invsqrt` and `dfthcsos` are checked on every input; only `dqi` draws
  random inputs. All three draw measurement outcomes at random. `dqi`
  tolerates decoding failures while the bound ε₊ stays under 1/16, and
  prices them by R(ε₊) (`verify_submission_dqi.py`).
- The random draws come from a hash of the submission and a salt. Each
  leaderboard split seeds them with its own secret salt (the metric
  notebook; the overview says only that there is "no hidden test set"),
  so a circuit that fails rarely can pass on the public board and fail
  on the private one. We check every circuit under several salts.
