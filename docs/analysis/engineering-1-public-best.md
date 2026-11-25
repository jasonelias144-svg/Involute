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

## Item 2, first measurement: where the 41,000 Toffolis are (2026-11-25)

The Kaggle run "Involute dqi compare" (`tools/kaggle/dqi_compare.py` at
9587f0e; reduced record `evidence/runs/dqi-compare.json`) read three
decoders as data. It found each by its SHA-256, profiled it along its
instructions with `tools/dqi_profile.py`, and ran the official verifier at
the default salt.

| Decoder | Qubits | Instructions | Toffoli-like, unconditioned | Conditioned | Mean Toffolis (verifier) | Value errors | Cost |
|---|---:|---:|---:|---:|---:|---:|---:|
| The portfolio's (our rebuild) | 890 | 93.1 M | 308,328 | 51,269 | 356,981 | 0 | 3.368 × 10¹¹ |
| The public `4b572141` | 900 | 68.4 M | 267,942 | 51,030 | 316,131 | 0 | 3.050 × 10¹¹ |
| The same with ten rewrites (`6f78ecdd`) | 900 | 68.4 M | 267,934 | 51,028 | 316,123 | 4 | 3.097 × 10¹¹ |

**Split at the scan** (the run of bins where conditioned gates dominate,
`dqi_profile.phases`):

| Phase | Portfolio: Toffolis (HMR) | Public: Toffolis (HMR) | Difference |
|---|---:|---:|---:|
| Before the scan (forward) | 147,874 + 20 conditioned (11,970) | 126,759 + 107 conditioned (15,854) | 21,028 |
| The scan (conditioned) | 45,834 (42,320) | 44,176 (40,160) | 1,658 |
| After the scan (backward) | 160,454 + 5,415 conditioned (17,783) | 141,183 + 6,747 conditioned (24,618) | 17,939 |

What it shows:
- **The saving is in what is computed before the scan and undone after
  it,** about half each way. The scan costs about the same in both. The
  three differences add up to the static gap, 40,625; the verifier's mean
  gap is 40,850, since conditioned gates run only on some shots.
- **The public decoder measures more** in those two parts: 3,884 more
  measurements forward and 6,835 more backward. That fits measurement-based
  clean-up taking the place of Toffolis, but it is not yet shown.
- **Which part saves,** the key equation (54% of the portfolio's
  decoder) or the converter (31%), is not settled by this profile. The
  public file names no internal registers, so its parts can only be told
  apart by their pattern. A second run mapped them onto qubit groups
  (below).
- **The ten rewrites are a loss at an unknown salt.** They save 8 Toffolis
  a shot (0.003%). At the default salt they cost 4 value errors, which
  raise the repetition factor from 1.1913 to 1.2095 (+1.5% on the cost).
  The notebook that ships them reports value errors at eight of ten salts.
  Approximate rewrites of this kind are therefore not for our track,
  where the final entries must hold at a salt nobody knows.

### Second run: where the work is done (2026-11-25)

The Kaggle run "Involute dqi compare 2" (`tools/kaggle/dqi_compare.py` at
fd2a9e0 with `VERIFY = False`, `HEAT_BINS = 200`; reduced record
`evidence/runs/dqi-compare-2.json`, by `tools/dqi_profile.py reduce-heat`).
It counted each decoder's Toffoli-like gates and measurements by the group
of qubits they touch, in 200 bins: the 70 named syndrome registers (S0 to
S69, which both files name), and every other qubit as work space. A gate
is counted once in each group it touches, so these are touches, not gates.
Phases are those of the first run, to within one bin.

| Phase | Portfolio: touches on syndrome / work | Public: syndrome / work | Portfolio: measurements of syndrome / work qubits | Public: syndrome / work |
|---|---:|---:|---:|---:|
| Before the scan | 323,553 / 108,569 | 319,309 / 53,052 | 48 / 12,974 | 12,290 / 5,304 |
| The scan | 27,163 / 61,161 | 48,195 / 77,717 | 0 / 40,810 | 378 / 38,144 |
| After the scan | 343,304 / 139,280 | 376,924 / 55,814 | 36 / 17,747 | 19,306 / 4,830 |

What it shows:
- **The two decoders lay out their space differently.** The portfolio's
  syndrome registers are qubits 0 to 839 and its 50 work qubits 840 to
  889. The public decoder scatters its 70 registers among 60 work qubits
  across indices 0 to 899.
- **The public decoder does its temporary work inside the syndrome
  registers and clears it by measurement.**
  - Before and after the scan, its Toffolis touch work qubits about half as
    often (53,052 against 108,569) and a third as often (55,814 against
    139,280).
  - It measures syndrome-register qubits 31,596 times outside the scan.
    The portfolio measures them 84 times: it works in its work qubits and
    clears them there.
- **That is a mechanism, not yet a part.** The paper at the root of both
  lines writes the evaluator ω over the syndromes in place
  (`docs/analysis/dqi-scope.md`), so the key equation is a likely place;
  but the two decoders have since diverged, and which of their parts
  differ is not read off this profile.

**Our side, by stage.** Our stage-3 trace (Kaggle run "Involute stage 3 dqi
trace"; its `profile.npz`, kept with the run's output, lists every
Toffoli-like gate with its three qubits) gives, for each part of our
decoder (`docs/course/stages/stage-03.md`), the share of its Toffolis that
touch one of the work qubits 840 to 889:

| Part (stages) | Toffolis | Touching a work qubit | Share |
|---|---:|---:|---:|
| Key equation, forward (first3, axis, local prefixes) | 63,348 | 45,062 | 71% |
| Converter, forward (odd border and elimination, odd full preimage) | 82,794 | 43,272 | 52% |
| Finish and scan (prefix, shared finish return) | 53,311 | 53,185 | 100% |
| Converter, undone (seam undo, restored raw inputs) | 55,704 | 27,606 | 50% |
| Key equation, undone (local and first3 returns) | 104,440 | 74,730 | 72% |

The stage boundaries carry the shifts stage 3 describes (a row may hold the
end of its neighbour). Our key equation leans hardest on the work qubits,
and the root paper writes ω in place in the syndrome registers. So the key
equation is the first candidate for the public decoder's way of working:
temporaries kept in the syndrome space and cleared by measurement. The next
step is a design, read from the generator's key-equation code as text. It
should name the temporaries it moves, say where they go and how they are
cleared, and give its cost before anything is built.
