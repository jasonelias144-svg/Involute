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
- **"Involute stage 6 price 2"** (2026-11-24, 356 s; script `tools/kaggle/stage6_price.py`, which embeds `vqcc/loader_anf.py`; metrics in `evidence/runs/stage6-price.json`). It priced our own compile on each of the portfolio's 15 batches of five words, at the table's 8-bit words and rounded to 7 bits. It also priced random words of the same shape, three draws at each width. Every compile was checked by simulating its gates on all 1,220 addresses.
  - **What it got wrong:** it priced each loader on its batch. By the verifier's contract (`vqcc/dfthcsos_v1.py`), loader k XORs in the change of batch k from batch k − 1. Only loader 0 loads its batch as it stands. The independent review caught this.
  - The script pairs the first table it finds with the first manifest. It was checked after the run that they match: the table's hash equals the manifest's `real_word_prefix_sha256`, and the 15 public costs equal the manifest's.
- **Run 1** stopped while loading the embedded module (fixed in 83ce4ed, with a test).
- **"Involute stage 6 table 3"** (`tools/kaggle/stage6_table.py`) copied the table's words out. Two tables are in the dataset: the published one (`7b1ab431…`) and a research table (`0698a4f2…`). Neither is kept in the repository.
- **The analysis:** `tools/stage6_bits.py` (`evidence/runs/stage6-bits.json`, which records both tables' hashes), run here on the copied tables. It prices each loader by the contract, at 8 and 7 bits, and analyses the bits.

**The compile priced is ours**, from the public description only: the algebraic normal form of each output bit, the address split into 5 high and 6 low bits, and one product for each basis element per high monomial. It does not share products across high monomials. It does not use the public loader plans either, which were not read. Its counts are checked by simulation. No circuit file was written, and the official verifier has seen nothing of it.

### Our compile against the public loaders

| One loader (5 words, 1,220 rows) | Toffolis a call |
|---|---:|
| The public loaders (manifest) | 258 to 291, 268.5 on average |
| Our compile, each loader's real function (the change of its batch) at 8 bits | 696 to 704, 703.1 on average (704 for loaders 0 to 11; 701, 702 and 696 for 12 to 14) |
| The same, every word first rounded to 7 bits | 654 to 704, 697.5 on average |
| Our compile on each batch as it stands, 8 bits (run 2) | 704 for every loader |
| Our compile, random 8-bit words | 794 |
| Our compile, random 7-bit words | 704 |
| Unary iteration (`vqcc/dfthcsos_v1.py`) | 1,218 |

Each of our compiles needs at most 114 qubits by our count, within the 128-qubit cap (the review's explicit allocation peaked at 113).

### What the table holds that random words do not

- **Bits 6 and 7.**
  - **In every column of the table:** bit 7 equals bit 6 XOR the product of two low address bits, on every row. The pair depends only on the word's place within its batch: (0, 1), (0, 2), (1, 2), (0, 3) and (1, 3) for the five words of each of the 15 batches.
  - **In what loaders 1 to 14 load:** the product cancels in every change of batch, so bit 7 equals bit 6 exactly.
  - **In angles:** bit 7 is the angle's half-turn. So every angle lies in one half-turn, [−π/2, π/2), except on the quarter of the rows where the two address bits are both 1, where it is shifted by π, the same way in every batch.
  - **The research table** in the same dataset (`0698a4f2…`) has the same structure, with the same pairs.
- **What that is worth to our compile:** 90 Toffolis a loader. Bit 7 then needs no product of its own for any of the 18 high monomials used, and 18 × 5 = 90. Measured on loaders 0, 4 and 9, each priced on its batch:
  - randomising bit 6 or bit 7 raises the cost from 704 to 794;
  - randomising any of bits 0 to 5 leaves it at 704;
  - dropping bit 0 gives 614.
- **Bit 0:** its normal form has 195 terms (median per column), against about 610 for the other bits and for random words. Our compile does not use this: randomising bit 0 changes nothing.
- **Bits 1 to 5:** they look random by both measures.

The pattern in bits 6 and 7, the same in every batch, cannot be chance: the table was built with it in mind. Bit 0's sparseness may be another design choice; that is an inference.

The structure our compile can use explains only 90 of the 703 − 268.5 ≈ 435 Toffolis that separate it from the public loaders. **The rest has three possible sources,** and this stage cannot tell them apart:
- a better compiler;
- structure our measures do not see;
- the contract itself. The verifier runs each loader only on the words its registers hold, so a public loader needs to be right only on those (the "dead words" of the public notes; forum topic 760938, `docs/watch/2026-11-23.md`). Our compile is right for every word.

### Against the predictions

| | Predicted | Measured | |
|---|---|---|---|
| 1. The saving is in the table, not the compiler | a generic compile costs at least 2.5 times the public's 268.5 at 8 bits (700 or more) | ours: 703.1 on average, 2.62 times; 696 for loader 14 | consistent, not a test (see below) |
| 2. The bits are simpler than random | the median normal-form terms per output bit at most half of random words' | about the same as random over all bits (605.5 against 604.5); bit 0 alone is a third (195 against about 610); bits 6 and 7 are related by one product | wrong as stated; two structures found that it did not predict |
| 3. One loader at 7 bits | the public compiler about 7/8 of its 8-bit cost (225 to 245); ours 0.85 to 0.92 of its own; unary iteration 1,218 | ours on the table, by the contract: 0.992; on random words 0.887; with bit 0 dropped (loaders 0, 4 and 9, on their batches) 0.872; the public compiler not run at 7 bits (the public best's 226.3 is a different table); unary iteration 1,218 by construction | wrong on the table; within range on random words and on the top 7 bits, but those depend on how the 7-bit words are made; the public part untested |
| 4. Where the 15 loaders differ | loader 0 dearest, because its first rotation varies most; the spread follows distinct words per column | loader 0 is dearest (291), which was known beforehand; its first column has the fewest distinct words of all 75 (215); over loaders 1 to 14, the public cost correlates with the sum of distinct words over the five columns at r = 0.66 (0.51 over all 15; 0.49 over loaders 4 to 14); our compile costs nearly the same for all | the reason wrong; "dearest" not a test; the spread moderately correlated over loaders 1 to 14, its cause untested |

**Why prediction 1 is not a test:**
- It claims a lower bound for any generic compile. 703.1 (on average) is one compile of our own, written after predicting and without sharing products across high monomials, the trick the public notes describe. One compile can only bound generic compiles from above.
- It clears the stated 700 by little, and loader 14 falls below it (696). The frozen text's other threshold, 2.5 × 268.5, is 671.
- The counting under "Known beforehand" put random words at about 1,000 to 1,400 within the cap. They cost 794, so that count was 25 to 45% too high.

## What changes

- **Our own loaders are 2.6 times the public's.** On their table, by the contract, our compile pays 703 a loader where its own compiler pays 268.5. Our plain unary-iteration loaders pay 1,218. For `dfthcsos`, using the public compiled loaders (Apache 2.0), as the portfolio does, stays far ahead of anything we can build now.
- **Two table levers for our own fits.**
  - Use the π gauge to keep each angle in one half-turn, with the exceptions on a simple set of rows. That is worth about 11% of a generic loader on random words (90 of 794).
  - Choose the free low bit to make its normal form sparse. That may matter to a monomial-based compiler, though not to ours.
- **The next question is the compiler and the contract.** One option is to read the public loader compiler and its plans as text, as stage 4 read the `dqi` generator. That would also show how much of the gap is the contract's freedom. The other is to improve ours, by sharing products across high monomials (one Toffoli covering two terms, as the public notes say). The first is faster; the second keeps us independent. I recommend reading first.

## Records

- `vqcc/loader_anf.py` with `tests/test_loader_anf.py`: our compile and its checks (10 tests). Its docstring for `best_plan` says "every choice of low bits"; by default it tries 5 and 6. It is left as run.
- `tools/kaggle/stage6_price.py`: the pricing run, as run in "price 2".
- `tools/kaggle/stage6_table.py`: the run that copied the tables out.
- `tools/stage6_bits.py` with `tests/test_stage6_bits.py`: the bit analysis and the pricing by the contract (4 tests).
- `evidence/runs/stage6-price.json` and `evidence/runs/stage6-bits.json`: their outputs.
