# The main objects, seen elsewhere

Started 2026-11-25, at the founder's suggestion: study each main
mathematical object of our circuits in the other places where it lives,
because "seeing how a mathematical object behaves in different contexts
can sometimes lead to fresh insights from a new perspective."

What counts as a result, in the founder's words (2026-11-25): "You dig for
gold not because it is guaranteed to be there, but because it might be
there. And if it isn't, you move to the next promising location. And so
on. ... We learn along the way and therefore no time or effort is lost,
much is gained even when nothing is saved."

So a note's result is what we learned there: a new way to see the object,
the ideas and the avenues it opens. A saving is a bonus.

## How a note is written

- **One object a note,** in three to five other contexts.
- **For each context:**
  - what the object does there;
  - what that shows us about our own circuits.
- **The avenues it opens.** Each comes as a question we can test, with a
  prediction committed before the test where we can make one. The
  predictions also go into `docs/paper/QUESTIONS.md`.
- **A time box** of about two hours of reading and checking a note. When
  it runs out, the note says where it stopped, and we move to the next
  location.
- **Where to dig first:** where the cost is largest, and where the other
  field counts cost the way we do. Our cost model:
  - AND-type gates (Toffolis) are what we count;
  - XOR-type gates (CNOTs) are almost free;
  - a circuit cannot branch on its data;
  - work is undone afterwards, and qubits are dear.
- **Rules as always.**
  - Public code and the competition's files are read as text here and
    run only on Kaggle.
  - Competition data goes to no AI service.
  - Claims carry labels: Proved, Checked exhaustively, Checked on samples,
    Conjecture.

## The objects

| # | Object | What it costs us | Other contexts | Note |
|---|---|---|---|---|
| 1 | The key equation | 54% of the `dqi` decoder | rational interpolation by continued fractions; structured linear algebra (Cauchy-like matrices); Goppa codes and hardware Reed–Solomon decoders; signal processing (Prony, Levinson, Schur); algebraic complexity | [`01-key-equation.md`](01-key-equation.md), 2026-11-25 |
| 2 | Products in GF(2¹²) and its extensions | 42 Toffolis a product; the pair queries 20.8% and the synthesis 17.9% of the decoder | AES hardware on tower fields; composite-field multipliers; Classic McEliece; the bilinear complexity of extension fields | next |
| 3 | Bilinear maps and tensor rank | the pair query's 173 and 183 terms | fast matrix multiplication and its computer searches; tensor rank as a measure of entanglement | |
| 4 | Boolean functions counted by ANDs | the `dfthcsos` loaders | secure computation, where XOR is free; zero-knowledge proofs, which count multiplications; logic synthesis with XOR-AND graphs | |
| 5 | Undoing work | every undone half; qubits traded against Toffolis | reversible pebble games; checkpointing in automatic differentiation | |
| 6 | Fixed-point functions and rotations | `invsqrt` | hardware arithmetic: tables, Newton and Goldschmidt iterations, CORDIC | with the course's stages 7 and 8 |
| 7 | Factorized Hamiltonians, λ, sums of squares | `dfthcsos` | tensor decompositions; L1-penalized regression; semidefinite programs | |
