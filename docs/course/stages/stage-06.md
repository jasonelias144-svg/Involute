# Stage 6: chemistry II, angle loading, table lookup, Givens rotations

Planned for 2026-11-28; started 2026-11-24, when stage 5's measurement
was done. The readings are in `docs/course/SYLLABUS.md`. As with stage 5,
the handout waits until the founder is ready for the next sessions with
ChatGPT and Gemini.

The assignment: the portfolio's 15 loaders cost 4,028 Toffolis per pass.
Predict what one loader would cost at 7-bit words, before pricing it.
Fit 3 waits for the GPU quota (Saturday 2026-11-28).

## Known beforehand

- **The portfolio's loaders** (`evidence/runs/portfolio-rebuild-2.json`):
  15 files, `angle_k_0` to `angle_k_14`, 258 to 291 Toffolis a call
  (268.5 on average) and 127 qubits each (128 for k = 0), 4,028
  together. The table is (8, 143, 44) with 8-bit words: 1,220 rows of
  75 words.
- **The verifier counts each loader twice,** forward and back. Our cost
  model's three other terms for that shape at 8 bits come to 6,662, and
  6,662 + 2 × 4,028 = 14,718, the T in the ledger (`docs/LEDGER.md`).
  With J = 5 words a loader, 75 / 5 = 15 loaders.
- **The public best at 7 bits** is (9, 127, 46), J = 5, T = 13,290. Our
  model's other terms there come to 6,500. So its loaders cost
  (13,290 − 6,500) / 2 = 3,395 a pass, 226.3 a loader on average. This
  is worked out from the ledger, not measured file by file. I worked it
  out while preparing this note, before writing the predictions.
- **The public rebuild script,** read as text: it loads the table,
  1,220 × 75 words, and pads it to 1,232 rows. Each loader is emitted
  from a "plan" that carries a "padding completion" and "explicit high
  coefficients". Loader 0 has its own emitter. Each loader must fit in
  128 qubits. The public notes describe the loaders as Boolean functions
  of the address: the algebraic normal form over GF(2), with the high and
  low address bits split so that one Toffoli can cover two terms, and a
  chain of loaders built through "dead words"
  (`docs/analysis/public-approaches.md`).
- **Our own loader** (`vqcc/dfthcsos_v1.py`) is one unary-iteration
  lookup per batch: rows − 2 Toffolis each way, whatever the words hold.
  For 1,220 rows that is 1,218 a call.
- **Counting, not yet done for this table:** with 11 address bits and a
  high/low split (h high bits, l = 11 − h low ones), a generic compile
  costs about (2^h − h − 1) + (2^l − l − 1) Toffolis for the monomials,
  plus one for each pair of a high monomial and an independent
  combination of low monomials. Random 40-bit words would need about
  2^h × 40 of the latter. At h = 3 that is about 570, and it would need
  256 qubits of low monomials, twice the cap. Within the 128-qubit cap,
  this counting gives about 1,000 to 1,400.

## Predictions, committed before the pricing

Written by Claude on 2026-11-24, before compiling or pricing any
loader. This commit's hash goes into the prediction log.

**Prediction 1: the saving is in the table, not the compiler.** A
generic compile of the portfolio's own table that uses the
algebraic normal form, splits the address, and keeps within 128 qubits
(ours, without the plans) costs at least 2.5 times the public's 268.5 a
loader at 8 bits: 700 Toffolis or more one way. So most of the public's
saving comes from words chosen with the loaders in mind (the padding
completion and the weights refitted to a fixed table), not from the
compiler. Confidence: medium.

**Prediction 2: the table's bits are simpler than random.** Over the
1,232 padded rows, with the rows the address never reaches left free, the
table's output bits have far fewer algebraic-normal-form terms than
random bits would. The median is at most half of what random words with
the same free rows give. Confidence: low.

**Prediction 3: the answer to the assignment.** One loader at 7-bit
words:

- **The public compiler, with the table rebuilt for it:** about 7/8 of its
  8-bit cost, 225 to 245 Toffolis a call. The public best's 226.3 average
  is at the bottom of that range.
- **Our generic compile:** 0.85 to 0.92 of its own 8-bit cost, because the
  monomials' cost does not shrink with the word.
- **Our unary-iteration lookup:** 1,218, unchanged.

**Prediction 4: where the 15 loaders differ.** Loader 0 (291, its own
emitter) is the dearest because its words include the first rotation
of every row, which varies most. The spread among loaders 1 to 14
(258 to 286) follows how many distinct words each one's five columns
hold. Confidence: low.

## Measurement

**Runs:**
- **"Involute stage 6 price 2"** (2026-11-24, 356 s; script `tools/kaggle/stage6_price.py`, which embeds `vqcc/loader_anf.py`; metrics in `evidence/runs/stage6-price.json`). It priced our own compile for each of the portfolio's 15 loaders, at the table's 8-bit words and rounded to 7 bits. It also priced random words of the same shape, three draws at each width. Every compile was checked by simulating its gates on all 1,220 addresses.
- **Run 1** stopped while loading the embedded module (fixed in 83ce4ed, with a test).
- **"Involute stage 6 table 3"** (`tools/kaggle/stage6_table.py`) copied the table's words out. Two tables are in the dataset; the published one matches the manifest's hash (`7b1ab431…`). It is analysed here with `tools/stage6_bits.py` (`evidence/runs/stage6-bits.json`) and is not kept in the repository.

**The compile priced is ours**, from the public description only: the algebraic normal form of each output bit, the address split into 5 high and 6 low bits, and one product for each basis element per high monomial. It does not share products across high monomials. It does not use the public loader plans either, which were not read.

### Our compile against the public loaders

| One loader (5 words, 1,220 rows) | Toffolis a call |
|---|---:|
| The public loaders (manifest) | 258 to 291, 268.5 on average |
| Our compile, the published table at 8 bits | 704 for every loader |
| Our compile, the table rounded to 7 bits | 654 to 704, 691.2 on average |
| Our compile, random 8-bit words | 794 |
| Our compile, random 7-bit words | 704 |
| Unary iteration (`vqcc/dfthcsos_v1.py`) | 1,218 |

Each of our compiles needs 109 to 114 qubits, within the 128-qubit cap.

### What the table holds that random words do not

- **Bits 6 and 7.** In every column, bit 7 equals bit 6 XOR the product of two low address bits, on every row. The pair depends only on the word's place within its loader: (0, 1), (0, 2), (1, 2), (0, 3) and (1, 3) for the five words of each of the 15 loaders. Bit 7 is the angle's half-turn, so this says: every angle lies in one half-turn, [−π/2, π/2), except on the quarter of the rows where the two address bits are both 1, where it is shifted by π. The research table in the same dataset (`0698a4f2…`) has the same structure.
- **What that is worth to our compile:** 90 Toffolis a loader. Bit 7 then needs no product of its own for any high monomial, 18 × 5 = 90. Randomising bit 6 or bit 7 raises the cost from 704 to 794. Randomising any of bits 0 to 5 leaves it at 704. Dropping bit 0 gives 614.
- **Bit 0:** its normal form has 195 terms (median per column), against about 610 for the other bits and for random words. Our compile does not use this: randomising bit 0 changes nothing.
- **Bits 1 to 5:** they look random by both measures.

So the table was built with its loaders in mind, in at least two ways that a generic compile can see. But the structure our compile can use explains only 90 of the 704 − 268.5 ≈ 436 Toffolis that separate it from the public loaders. The rest is in a better compiler, in structure our measures do not see, or in both. This stage cannot tell them apart.

### Against the predictions

| | Predicted | Measured | |
|---|---|---|---|
| 1. The saving is in the table, not the compiler | a generic compile costs at least 2.5 times the public's 268.5 at 8 bits (700 or more) | 704, 2.62 times | the number right; the reason not established: the table is built for its loaders (bits 6 and 7, bit 0), but what our compile can use of that is 90 of about 436 Toffolis |
| 2. The bits are simpler than random | the median normal-form terms per output bit at most half of random words' | about the same as random over all bits (605.5 against 604.5); bit 0 alone is a third (195 against about 610); bits 6 and 7 are related by one product | wrong as stated; two structures found that it did not predict |
| 3. One loader at 7 bits | the public compiler about 7/8 of its 8-bit cost (225 to 245); ours 0.85 to 0.92 of its own; unary iteration 1,218 | public: not measured (no 7-bit table for its compiler; the public best's 226.3 is a different table); ours: 0.887 on random words, 0.982 on the table rounded to 7 bits (rounding breaks the bit 6 and 7 structure), 0.872 with bit 0 dropped; unary iteration 1,218 | ours right on random words and on the table's top 7 bits, wrong on the rounded table; the public part untested |
| 4. Where the 15 loaders differ | loader 0 dearest, because its first rotation varies most; the spread follows distinct words per column | loader 0 is dearest (291); but its first column has the fewest distinct words of all 75 (215); the public cost correlates with distinct words at r = 0.51 (0.66 without loader 0); our compile costs the same, 704, for all 15 | partly: right that loader 0 is dearest, wrong about why; the spread's link to distinct words is weak (15 loaders) |

## What changes

- **Our own loaders are 2.6 times the public's.** Their table costs us 704 a loader where its own compiler pays 268.5. Our plain unary-iteration loaders pay 1,218. For `dfthcsos`, using the public compiled loaders (Apache 2.0), as the portfolio does, stays far ahead of anything we can build now.
- **Two table levers for our own fits.**
  - Use the π gauge to keep each angle in one half-turn, with the exceptions on a simple set of rows. That is worth about 13% of a generic loader.
  - Choose the free low bit to make its normal form sparse. The second may matter to a monomial-based compiler, though not to ours.
- **The next question is the compiler.** One option is to read the public loader compiler and its plans as text, as stage 4 read the `dqi` generator. The other is to improve ours, by sharing products across high monomials (one Toffoli covering two terms, as the public notes say). The first is faster; the second keeps us independent. I recommend reading first.

## Records

- `vqcc/loader_anf.py` with `tests/test_loader_anf.py`: our compile and its checks (10 tests).
- `tools/kaggle/stage6_price.py`: the pricing run, as run in "price 2".
- `tools/kaggle/stage6_table.py`: the run that copied the table out.
- `tools/stage6_bits.py` with `tests/test_stage6_bits.py`: the bit analysis.
- `evidence/runs/stage6-price.json` and `evidence/runs/stage6-bits.json`: their outputs.
