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

To come.
