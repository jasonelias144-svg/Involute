# What the other participants share, and what we learn from it

Claude, 2026-11-23, at the founder's request: "let's see what we can learn
from them without copying their code, just the way they approach solving
the problems." We read public work only, as data: none of it was run
here, and none of it is copied into this repository. Ideas we use later
are credited in `docs/LEDGER.md` to the work they came from, by its title,
as for every other source. (Changed on 2026-11-24: the founder decided
that we start from the public best, and public generator code may now be
built on, as `docs/RULES.md` says. This note's own reading stays as it
was: none of it was run here.)

## Where the work is shared

- **Kaggle notebooks and datasets** are where the frontier is. On
  2026-11-23 the best public score is 33.17 (up from 33.10 two days
  earlier). The top notebooks are mostly *compositions*: each takes the
  best public circuit per task, adds a small change, and carries a long
  credit chain. Several say they were written with teams of AI agents.
- **Datasets of generator sources.** At least one participant publishes
  the programs that build their circuits, with design notes, under
  Apache 2.0: the dataset "VQCC Own-Circuit Portfolio" (4,111 files,
  including the `invsqrt` generator whose line the public 37-qubit
  circuit, not ours, descends from). This is the richest source of method.
- **GitHub.** We found nine repositories naming the competition and read
  five READMEs. They lag the Kaggle frontier: the best shows a combined
  score near 24. Two are useful as tools: "kickmix-engine", a fast
  independent re-implementation of the simulator in Rust, which says it
  reproduces the official scores exactly, and "google-quantum-kaggle",
  whose tool list (fast exact `invsqrt` checker, liveness and role
  tracers, an angle-refit LP) is much like ours.
- **Notebooks that explain rather than package.** The most useful are
  "QCC 33.1702 | Ablation, Floors, Human vs AI, Next?", "QCC | DQI
  Zero-Test Cuts | LB 33.17067" and "Three fewer T gates for inverse
  square root" (titled on Kaggle "VQCC Three T Phase Compiler").

## `invsqrt`: how the best circuits are built

From the generator's design notes in "VQCC Own-Circuit Portfolio"
(these describe the 43- to 48-qubit versions; the 37-qubit circuit is a
later compression in the same line):

1. **Normalise by pairs, with the exponent in binary.** Controlled swaps
   shift x left by an even number of places, n = x · 4ᵏ, and four flag
   qubits hold k. A later version does the shift in polynomial residues
   (modulo X⁸ + 1 and X² + X + 1) to save gates.
2. **A square root that consumes its input.** The 22-bit normalised
   input is turned, in place, into a 12-bit root and a signed 10-bit
   residual (digit-by-digit square root), so the root's result fits in
   the input's 22 qubits; the notes give a local peak of 41 qubits there,
   flags included. 198 Toffolis there, forward and back.
3. **A small fitted table.** A 64-bin table of intercepts and slopes
   (six address bits), loaded by a Boolean circuit, gives a coefficient
   for the next stage.
4. **A product and a signed-digit divider,** which the notes say
   "computes phase". Our reading, consistent with our teardown: its
   bits are rotated as they are produced, so the whole result is never
   held at once. The divider's sign history is
   decoded from the root bits instead of being stored, with a proof per
   identity.
5. **An exact integer phase model.** The angles are fitted to the
   circuit's exact integer arithmetic and the margin is tracked in units
   of 2⁻⁶⁴ turns, which explains the evened-out margin we measured.
6. **Measurement-based clean-up everywhere,** with every phase "debt"
   from a measurement recorded and repaid, and a ledger of expected
   Toffolis per component (for example, at 48 qubits: normalisation 97.5,
   root 198, everything else 1,288.5).

Smaller published gains on the 37-qubit circuit: two Clifford phases in
place of three T gates (T 8.5 to 5.5, a full-domain proof), and a
19-bit "conditional phase fusion".

## `dqi`: what moved last

- The 33.17 step: in a 24-bit zero test built as a chain of Toffolis,
  `CCX a b t` becomes `CX a t` at positions 17 to 24. This is *not
  exact*: position j is wrong with probability about 2⁻ʲ, so the authors
  rewrite only where the expected cost of failed shots (one failed shot
  raises the `dqi` cost by about 0.46%) is below the Toffolis saved.
  They found the candidates with a bit-parallel value simulator that
  counts, for every Toffoli, the shots on which a cheaper gate would
  differ.
- The decoders of 889 to 901 qubits come from a long chain of product
  reuse, measurement reordering and rare-branch cuts; the README of one
  GitHub repository describes measuring a pole flag early and
  recomputing it later to cut the peak from 893 to 892 qubits.

## `dfthcsos`: what moved last

- Loader circuits compiled as Boolean functions of the address (the
  algebraic normal form over GF(2), with high and low address bits
  split, so that one Toffoli can cover two terms), and a chain of
  loaders built through what their authors call "dead words".
- Splicing blocks of loaders from different authors where their
  boundary tables agree, and refitting the weights with the table fixed.
- The factorization sits at all three accuracy limits; a smaller table
  (C from 46 to 45) is reported to stall above the error limit.

## How they work

- **Teams of AI agents with strict roles.** A parent agent assigns a
  narrow branch (for example, "normalisation and the root only"),
  freezes everything else, sets a time window, and demands for any
  candidate: an exact map over the whole input domain, every measurement
  phase proved, a complete cost ledger, and an independent review before
  it is built.
- **Searches with an exact judge.** Two kinds are documented:
  - *Window rewrites:* 137 windows cut from a real circuit, each given
    with its exact entry facts (constants and XOR relations true on every
    reachable state), its dead wires, its cost and a proven lower bound.
    Language models propose cheaper equivalent windows overnight and an
    exact checker accepts or rejects each. The worked example: two CCZ
    gates sharing a control become one CCZ and a CZ, since
    ab + ac + bc = (a + c)(b + c) + c.
  - *Cut searches:* thousands of single and paired gate deletions,
    screened on random trajectories: in the dataset's record, 17 of 4,166
    deletions survived 256 trajectories, and every one of them failed on
    another 3,072.
- **Closed routes are recorded,** with the search that closed them, so
  no one repeats them.

## What the frontier says about itself

From the ablation notebook (its own reading of published costs):

- "Almost all the score came from whole new circuits," not from
  polishing: the documented polishing ideas of one release together
  were worth about a hundredth of a point; one new design added 3.4.
- The only hard floor is the 22 input qubits of `invsqrt`. Every other
  floor is a tested floor: "Floors move when someone changes the design,
  not when someone deletes a gate."
- Its recommendation: "Do not delete single gates any more ... Put effort
  into re-designs that remove structure (a wire, a repeated block, a
  table stored twice)."
- Prices at the 31.69 level: one `invsqrt` qubit +0.27 points; one
  `invsqrt` Toffoli-equivalent +0.0065; one `dqi` qubit +0.023; one
  `dqi` Toffoli +0.000031; the leaderboard noise about ±0.03 points,
  because the shots are drawn from the file's hash.

## What we take from this

**Our reading.**

1. **Our own teardown agrees with theirs.** We found no polish left in
   the public `invsqrt` circuit; they say the same of all three tasks,
   and they tested more. Gains will come from new designs.
2. **The method is the lesson, and we can run it.** An exact, fast judge
   plus many proposals: we now have the judge for `invsqrt` (`vqcc/`,
   every input in about a minute). Next: the window-rewrite loop, with briefs
   for ChatGPT, DeepSeek and Gemini in the same form (a window, its exact
   entry facts, its cost, a checker).
3. **Inexact rewrites priced against failed shots** are a real lever in
   `dqi`, but failures are nearly free only while they stay well below
   one per run of 102,400 shots. One failure raised R from 1.191 to 1.197
   (`docs/LEDGER.md`); a rate of 10⁻³, about 100 failures a run, would
   give R ≈ 1.40 by R(ε) = ln 2 / −ln(½ + 2√ε) (`docs/references/`),
   some 17% more on the `dqi` cost. In `invsqrt` and `dfthcsos` every
   input must pass, so the lever does not apply there.
4. **The `invsqrt` design space is mapped:** root in place, a small
   table, a divider whose bits are rotated as they appear. A new design
   would have to beat that whole chain, not one stage of it.
5. **Licences.** The generator dataset's NOTICE asks that any work
   derived from it, at any remove, name its builder first. We use ideas,
   not code, so that does not bind us; if we ever build on its code, it
   will, and we will follow it.

## Sources

Kaggle notebooks and datasets (by title; read 2026-11-23): "VQCC
Own-Circuit Portfolio" (dataset; generator README files and design notes
read), "QCC 33.1702 | Ablation, Floors, Human vs AI, Next?", "QCC | DQI
Zero-Test Cuts | LB 33.17067", "VQCC Three T Phase Compiler", "LB 22.99 |
invsqrt 101 - 62 qubits", "Shut up and Calculate | VQCC 32.86114", "VQCC
33.102 LB | DAG Splicing & Visual Guide", and the competition's public
notebook list ranked by score and by votes. GitHub (README pages):
"kickmix-engine", "google-quantum-kaggle",
"Verifiable-Quantum-Circuit-Compilation",
"Google-Quantum-AI-Verifiable-Quantum-Circuit-Compilation",
"quantum-circuit-compilation". Their numbers are the authors' own; we
checked none of them except where `docs/LEDGER.md` says so.
