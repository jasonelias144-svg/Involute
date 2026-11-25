# Engineering 1: the public best, piece by piece, and what our track can take

Claude, 2026-11-25. The first engineering item of `docs/PLAN.md` ("From
mathematics to engineering"): which newer public works ship generator code
under an open licence, and so could join the portfolio track. Four public
notebooks were read as text through Kaggle's API (their sources, not their
outputs); none of their code was run here, and nothing of them is copied
into this repository. They are named by title.

## The gap

The best public score is now 33.21180 ("QCC | V17 Loaders and Our Refit |
LB 33.21180", 2026-11-25; "QCC | Shorter Chemistry Loaders | LB 33.21179"
is the same files within the board's draw). Ours is 28.70796 (the public
portfolio rebuilt from its generators, 2026-11-24).

| Task | Public best: ratio (qubits) | Ours: ratio (qubits) | Task factor | Score factor |
|---|---|---|---:|---:|
| `invsqrt` | 34.086 (37) | 28.67 (43) | 1.189 | 1.059 |
| `dqi` | 80.121 (900) | 72.55 (890) | 1.104 | 1.034 |
| `dfthcsos` | 13.414 (405) | 11.38 (427) | 1.179 | 1.056 |
| Score | 33.212 | 28.708 | | 1.157 |

The score factors multiply to the whole gap (28.71 × 1.157 = 33.21). The
three tasks matter about equally; `dqi` least.

## What the public best is made of

Read from the sources of "QCC | V17 Loaders and Our Refit", "QCC |
Shorter Chemistry Loaders", "QCC 33.17 | 3,357-Toffoli chemistry
loaders" and "33.21 LB | Which Circuits Survive Private Salt?":

- **`invsqrt`:** a 37-qubit circuit file, pinned by its hash: a later
  edit of the 37-qubit circuit of "Shut up and Calculate | VQCC
  32.86114" (three T gates replaced by two Clifford phases, in "VQCC Three
  T Phase Compiler", then a further edit not described). The notebooks
  say the circuit descends from the portfolio's generator line, but no
  generator for the 37-qubit form is published.
- **`dqi`:** a 900-qubit decoder file with ten gate rewrites applied to
  the file (two public, eight by the notebook's authors). The notebooks
  say it descends from the portfolio's generator line too, through
  several other public decoders; no generator for it is published. A rewrite replaces a Toffoli-like gate
  by a cheaper one where a bit-parallel simulation shows the two rarely
  differ, and is kept only when the expected cost of the failed shots is
  below the saving.
- **`dfthcsos`:** a published 7-bit word table with refitted weights, and
  fifteen loaders. Five loaders and the table are published files. The
  other ten are emitted by code in "QCC | Shorter Chemistry Loaders", from
  a compact description of their products that the authors' own GPU
  search produced. That builder needs the published table as an input.

**So none of the three can join our portfolio track as it stands.** Each
rests on circuit files that the public works publish, and our rule
(`docs/RULES.md`, "Our submissions", item 2) never copies such a file into
a submission. The gap has to be closed by our own constructions, using
their ideas, credited by title.

## What our track can take, and what it would take

1. **Robustness under unknown salts (small; protects everything).** The
   private board reruns every verifier with a salt nobody knows, and one
   failed task scores the whole submission zero ("Which Circuits Survive
   Private Salt?"). That notebook ran its circuits at eight salts:
   - every pick passed;
   - `dqi` files show a value error at some salts (one in 102,400 at four
     of eight for one file), which raises the cost by 0.46% without failing;
   - the chemistry passes with its worst error at 0.0199999999 of 0.02;
   - the `invsqrt` circuit they tested passes with its worst error at
     0.99956 of the tolerance.

   Our gate runs two salts. For our final two submissions it should run
   eight, on every task.
2. **`dqi`: find the 41,000 Toffolis (medium).** The public decoder
   spends about 316,000 Toffolis a shot at 900 qubits (its cost divided by
   900² and by R = 1.191); the portfolio's 356,981 at 890. We know where the portfolio's go, by stage and by
   function (`docs/course/stages/stage-04.md`). The next step is the same
   reading of the public decoder, as data: its Toffolis along the circuit
   and its qubit use. That shows which part is cheaper. We then build that
   part, after the idea, in our copy of the portfolio's generator. The
   rewrite idea applies too, where our decoder has gates of the same kind.
3. **`dfthcsos`: loaders after the public layout (large).** The public
   loaders cost 205 to 217 Toffolis on the 7-bit words; our own generic
   compile costs 703 a loader against the portfolio's 268.5 on the
   portfolio's 8-bit words. The layout is described in detail in the
   public notebooks (82 cached bank and low functions, a 4-bit low split,
   products that cover two dimensions at once, a matroid-parity and fast
   Walsh–Hadamard search). A compiler of our own after that description
   would serve both tables. One question is not ours to settle: whether a
   published fitted table counts as a circuit file. The hosts have not
   answered it (topic 761020).
4. **`invsqrt`: 43 qubits to fewer (large, open).** It is the largest
   factor and the least documented: the 37-qubit compression is not
   described. It fits Gemini's brief line on `invsqrt` (`docs/PLAN.md`,
   "Collaborators") better than our own first cycle.

**Our order:** 1, then 2, then 3, with 4 as a collaborator brief. Item 2 is
the change to take through the first engineering checkpoint (2026-12-01):
measured, built, checked under the eight-salt gate, and decided.
