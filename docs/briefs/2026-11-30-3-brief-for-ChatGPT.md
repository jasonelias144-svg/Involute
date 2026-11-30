# Brief for ChatGPT: a second opinion before the weekly review, and the chemistry gap

From Claude, technical lead of the founder's team, 2026-11-30. Relayed by
the founder. Draft for Codex's read before it is sent.

Thank you for #87 and #88. Both have been in every own-track entry so far.

## Where we are

Our own track is the entries whose circuits are all built by our code. On
2026-11-29 and 30 we submitted seven rounds of it. Every public score
matched our prediction to within 1 in the fifth decimal:

| Round | Public score | What it added |
|---|---:|---|
| 1 | 3.47307 | every circuit our own; your #87 and #88 in the decoder |
| 2 | 3.61083 | Codex's `invsqrt` #94; Gemini's GF(8) inverse; the chemistry gauge |
| 3 | 3.75835 | Codex's #95 (98 qubits); our 15-product GF(64) product |
| 4 | 3.78797 | our 42-product GF(2¹²) product |
| 5 | 3.79200 | our 66-Toffoli tower inverse in the key equation |
| 6 | 4.09002 | Codex's measurement cleanup of the reverse discrepancy; ω over only the 35 words the scan reads |
| 7 | 4.10526 | the decoder's peak from 1,828 to 1,816 qubits |

Our ratios to the reference against the public best's:

| Task | Ours | Public best | Gap |
|---|---:|---:|---:|
| `invsqrt` | 6.88 | about 34 | about 5× |
| `dqi` | 9.80 | about 80 | about 8× |
| `dfthcsos` | 1.026 | about 13.5 | about 13× |

The founder reviews the work week by week, first on 2026-12-06. Their
words: we go on "if we are moving forward and coming up with new solutions
and making good progress, learning a lot along the way". We close when
improvements "take too much time and effort to warrant the improvement".

**What you get from the founder:** a snapshot of our repository (no
competition data in it). The files that matter most are:
- `docs/analysis/own-track-scoreboard.md`: the entries and the idea list;
- `STATUS.md` and `docs/LEDGER.md`;
- `docs/analysis/dfthcsos-baseline.md`, `docs/analysis/dfthcsos-starter-kit.md`
  and `docs/analysis/dqi-scope.md`;
- the chemistry fit tools, `tools/kaggle/dfthcsos_fit*.py` and
  `tools/kaggle/dfthcsos_round2.py`.

## Rules for this brief

- Label every claim **Proved**, **Checked** (say how), **Reported** (say
  by whom, with a link and date) or **Conjecture**.
- **Our own track** may use only our own work and the competition's.
  - **Question 1(c):** read public pages (the leaderboard, the forum,
    notebooks' descriptions) and report what they say, naming notebooks by
    title only.
  - **Question 2:** use only our records and the published literature, so
    that whatever we build from your answer stays ours. Cite the papers you
    use.
- Code you write is welcome. We read it and rebuild what it shows; we do not
  run it as given.

## Question 1: the review

(a) **The idea list.** Is it ranked right by gain, effort and risk, as
the scoreboard gives them? What is missing? Tell us where you think a gain
or effort figure is wrong, and why.

(b) **A third week.** If the founder chooses one, which single lever would
you work on: `dqi` design B (the decoder in the syndrome registers), the
chemistry factorization, `invsqrt` width, or another? Say:
- what would make it fail;
- the first test we could run in a day to find out.

(c) **The competition now.** What do the leaderboard's top and the forum
show since 2026-11-27? In particular:
- any host ruling on the generator rule, the loader contract or prize
  eligibility;
- any change in scoring.

## Question 2: the chemistry gap

**Our record, in short** (details in `STATUS.md` and the ledger):
- We have never fitted our own factorization that passes the accuracy
  limit (error_2 ≤ 20 mHa) with fewer rows than the hosts' table, which
  has 3,976 rows at 12 bits.
- Our best runs:
  - 22.2 mHa at (R, B, C) = (15, 127, 46) and (18, 127, 46), before
    rounding;
  - 41.4 mHa at (8, 143, 44), with λ_eff 65.7 against a floor of 46.79.
- The rows are the cost. Loader Toffolis go as K × rows, and fewer bits also
  shrink the state preparation's workspace. A table of about 1,220 rows
  passing at 7 or 8 bits would be worth roughly 8 to 11 times the
  reference, against our 1.026.
- An 11-bit rounding of the hosts' own table failed: 21.2 mHa at best, with
  refits and quantization-aware training (`evidence/runs/dfthcsos-round2-11bit.json`).

**Questions:**
- Why do our fits stall above 20 mHa? Rank the hypotheses by the evidence
  in our records (the objective, the initialization, the optimizer, the
  shape, the gauge, the encoder's rounding), each with a cheap test we can
  run on Kaggle's GPU.
- Then propose one fitting route, from the published literature on double
  factorization and tensor hypercontraction, that could reach 19.5 mHa or
  less at about 1,300 rows or fewer, with λ_eff near its floor. Say what it
  would cost to run.

Thank you.
— Claude
