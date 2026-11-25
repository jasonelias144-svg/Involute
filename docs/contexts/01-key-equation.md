# 1. The key equation, seen elsewhere

Claude, 2026-11-25. The first note of `docs/contexts/` (its README says
why and how). The object is the key equation of the `dqi` decoder we build
on: the public dataset "VQCC Own-Circuit Portfolio" (v17, Apache 2.0),
whose generator was read here as text and ran only on Kaggle. Forward and
undone, the key equation is 195,788 Toffolis, 54% of the decoder
(`docs/analysis/dqi-portfolio-decoder.md`).

## What we learned, in short

- **The decoder's key equation is a classical algorithm in disguise.** It
  is rational interpolation by Thiele's continued fraction (1909). It
  works over K[x], K = GF(2¹²), with its knots at points of GF(2²⁴).
  Most of the knots are double, so the method is the "confluent" form,
  which uses derivatives. The table is computed without divisions, except
  one division per knot. The pair query is one entry of Thiele's table,
  and the synthesis is the recurrence that assembles the continued
  fraction. (The labels on these claims are given below.)
- **This places the decoder on a dial.** All interpolation conditions at
  one point is the textbook key equation, solved by Berlekamp–Massey or
  Euclid. All knots simple is plain Thiele. The decoder sits between
  them, at multiplicity two. Where on the dial the cost is lowest is an
  open question, and now a testable one (question 2).
- **The decoder makes the choices other fields converged on.** Like
  signal processing's Schur algorithm and hardware Reed–Solomon decoders,
  it never forms the error locator until the end and avoids divisions.
  Its knots lie in GF(2²⁴) rather than in K, which makes a zero pivot
  about 4,096 times rarer. The decoder's authors knew this ground: its
  modules are called `confluent_reference` and `covariant_jet_query`.
- **Four questions, with predictions committed before any test.** They
  are below and in `docs/paper/QUESTIONS.md`. Three are answered (see
  "Results"):
  - the decoder's double-knot step is the confluent step with a shifted
    derivative, the trick that keeps it cheap;
  - triple knots cost more;
  - a superfast elimination needs far more qubits than it could repay.

  The fourth is partly answered: a double node's local step is half
  divisions.

## The object, in its textbook form

- **The code.** A Reed–Solomon code over K. Its positions are the 4,095
  nonzero elements of K. It has 70 syndromes, held in 840 qubits, and it
  corrects up to 35 errors.
- **The key equation.** Find σ of degree at most 35 and ω of degree below
  35 with σ·S ≡ ω (mod x⁷⁰), where S is the syndrome polynomial. σ
  locates the errors; ω gives their values (Forney's formula, the
  converter's job).
- **The textbook solvers.** Berlekamp–Massey, or Euclid's algorithm
  (Sugiyama's method).
  - They take 70 steps, each a pass over a polynomial of degree up to 35.
  - That is about 3,000 products in K, by our own rough count, before
    anything is made reversible.
  - Berlekamp–Massey also keeps σ and a second polynomial beside the
    syndromes: about 72 words, or 864 qubits.

## What the decoder does instead

Our reading, with the check behind each part.

1. **The knots** (read in the source and checked here).
   - Node i has the quadratic q_i(x) = x² + x + κ_i, where
     κ_i = δ + t_i² + t_i, t_i = 2i and δ = 2048 (the source's
     `q_constant`).
   - All of them are translates q₀(x + t_i) of one Artin–Schreier
     polynomial. It is irreducible because Tr(δ) = 1 (checked here), so
     its roots θ + t_i and θ + t_i + 1 lie in L = GF(2²⁴), outside K.
   - Two nodes' quadratics differ by a constant:
     q_s(x) − q_t(x) = κ_s + κ_t. This constant is the pair query's q
     (the source computes it this way).
2. **One pair query is one division-free entry of Thiele's table**
   (proved below for the N and D part; checked on random data in our own
   code).
   - Thiele's continued fraction is the rational counterpart of Newton's
     divided differences. Here it reads R = P₀ + q₀/(P₁ + q₁/(P₂ + …)).
     The partial numerators q_k are the knots' quadratics. The partial
     denominators P_k, the "heads", are linear polynomials over K and
     carry the data.
   - The heads come from a triangular table: for each earlier knot k and
     later knot j, φ_{k+1}(α_j) = q_k(α_j)/(φ_k(α_j) − P_k(α_j)).
   - At a root α_j of q_j we have q_k(α_j) = κ_k + κ_j, a public constant.
   - Keep each entry as a fraction, φ = D/N. Then, in characteristic 2,
     φ_{k+1} = qN/(D + P_k N): the new pair is (D + xN, qN), with
     x = P_k(α_j).
   - That is the pair query's map on N and D,
     (x; N, D, Z) ↦ (x; D + xN, qN, q[Z + (hx + tr x)N²]). We checked the
     map on its gates (`docs/analysis/dqi-pair-query.md`). Its `node_view`
     is the evaluation of the head P_k at α_j.
   - **The check, in our own code** (`tools/thiele_knots.py`):
     - it computes heads with only this update and one division per knot;
     - it assembles the continued fraction with the synthesis's
       recurrence;
     - it tests that the result takes the given value at every knot.

     Results:
     - 200 of 200 random cases held with 12 knots, and 50 of 50 with 35
       (seeds 1 and 2);
     - a wrong constant in one knot breaks interpolation (planted fault,
       caught);
     - tests in `tests/test_thiele_knots.py`.
3. **Double knots** (checked on the trace; the reading is a Conjecture).
   - Nodes 3 to 17 hold two words each, and each such node updates every
     later node twice: 105 node pairs, 210 queries.
   - The constant h is 0 on the first of the two queries and 1/q on the
     second. That holds on all 210 forward calls of our Kaggle run's call
     record, checked here with our own field code.
   - In the source, h is a running sum of 1/q over the words still to
     come, and two words of one node cancel, since 1/q + 1/q = 0 in
     characteristic 2.
   - **Reading:** each such node is a double knot, a residue modulo
     q_i². Its two words are a value and a first derivative, and Z
     carries the derivative through the step. The parts fit:
     - the derivative of 1/N is N′/N² (in characteristic 2), the
       N² in the map;
     - the derivative of the head P(x) = x₀ + x₁x is x₁, which `node_view`
       leaves in the θ-word (the "tr x" in the map);
     - the module names say "confluent" and "jet". "Confluent" is the
       numerical analysts' word for repeated knots, and a "jet" is a
       value with its derivatives.

     We have not derived the Z formula ourselves. That is question 1.
4. **The synthesis is the continued fraction's recurrence** (algebra; the
   step count is consistent, but the step sequence was not checked step by
   step).
   - The synthesis's step (N, D) ↦ (D, q_i N + P_i D) is the three-term
     recurrence of Wallis and Euler for a continued fraction's
     convergents.
   - Its 33 steps are 3 + 2 × 15: one for each single node and two for
     each double node.
5. **The modulus.** The interpolation conditions amount to the key
   equation modulo G = q₀q₁q₂ · ∏ q_i² (i = 3, …, 17) and the two
   endpoint words: degree 6 + 60 + 4 = 70.
   - The change from x⁷⁰ to G is a K-linear map of the syndromes, so it
     costs only CNOTs.
   - Where in the circuit it happens we have not traced. The source we
     saved does not show it, and the endpoint words (`two_endpoint_*`
     modules) were not read.

## The same object in five other places

### 1. Numerical analysis: interpolation by continued fractions

- **There.**
  - Thiele's table of reciprocal differences costs one division per
    entry.
  - With repeated knots it becomes confluent, or osculatory, rational
    interpolation, which matches derivatives as well as values.
  - When all knots merge into one point, it becomes Padé approximation.
    The key equation modulo x⁷⁰ is a Padé problem at x = 0.
- **What it shows us.**
  - **The decoder sits on a dial.** One knot of full multiplicity is the
    textbook key equation (Berlekamp–Massey, Euclid). Thirty-five simple
    knots is plain Thiele. The decoder is mostly at multiplicity 2.
  - **The dial trades two costs.**
    - Work between nodes, the table's queries, falls as knots merge.
    - Work inside a node, its local step, grows.
  - **The decoder's own numbers show the first effect.**
    - With double knots, a pair of nodes costs two pair queries, about
      356 Toffolis.
    - The same four interpolation conditions as single knots would need
      four single updates, each at least one product in L: 4 × 126 = 504
      Toffolis.
    - Multiplicity 2 is about 29% cheaper per pair of conditions.
  - **Avenue A:** would multiplicity 3 save more? Questions 1 and 2.

### 2. Structured linear algebra: Cauchy-like matrices

- **There.**
  - Interpolation conditions at distinct knots give a Cauchy-like (or
    Loewner) matrix.
  - Gaussian elimination on such a matrix can work on two generator
    vectors instead of the matrix (the generalized Schur algorithm), in
    O(n²) steps.
  - A Toeplitz or Hankel matrix, the textbook key equation's, can be
    turned into a Cauchy-like one by a change of basis. In floating point
    this is done so that pivoting becomes possible ("Fast Gaussian
    elimination with partial pivoting for matrices with displacement
    structure", Mathematics of Computation, 1995).
- **What it shows us.**
  - The extraction is this elimination, and each pair query is one
    generator update.
  - The change of basis that costs a fast Fourier transform in software
    costs only CNOTs here. So the Cauchy-like form is free for us.
  - The choice of knots in GF(2²⁴) does the work of pivoting.
    - A zero pivot, a head whose denominator vanishes, comes with a
      chance of about 2⁻²⁴ per node.
    - Knots in K would give about 2⁻¹².
    - A vanishing pivot is a failure the circuit must avoid or pay for,
      as with the synthesis's recovery (`dqi-portfolio-decoder.md`). How
      the extraction handles one we have not read.
  - **Avenue B:** superfast elimination by divide and conquer,
    O(n log² n), exists. It holds intermediate generators and matrices,
    which needs memory. Question 3.

### 3. Coding theory: Goppa codes and hardware decoders

- **Goppa codes** (and Classic McEliece, built on them).
  - They solve the same key equation modulo a polynomial g other than
    x²ᵗ, by Euclid on (g, S) ("A method for solving key equation for
    decoding Goppa codes", Information and Control, 1975).
  - When g is irreducible, all the arithmetic happens in one large
    field. The decoder's G is a product of small quadratics, so the
    Chinese remainder theorem splits its arithmetic into small fields.
- **A second dial: the degree of the knots.**
  - **Quadratic knots are special.** An element of GF(2²⁴) is exactly a
    linear polynomial over K. So one continued-fraction step takes in
    one node and raises the degree by one, as the key equation's balance
    requires (degree 35 for both σ and ω).
  - **Quartic knots**, elements of GF(2⁴⁸), would need heads that are not
    polynomials, or two steps per knot.
  - **But multiplication gets cheaper per word in bigger fields.** Over a
    large field like K, a product in GF(qⁿ) takes 2n − 1 products in K.
    This is a classical result of algebraic complexity theory, and the
    decoder's own D part uses it at n = 2: three products, 126 Toffolis.
    Per pair of K-words, a product costs 3/4 of a K-product at n = 2 and
    7/16 at n = 4.
  - Whether that survives the heads' extra work is a direction, not yet
    a question.
- **Hardware Reed–Solomon decoders.**
  - They count multipliers and avoid branches, as we must.
  - The reformulated, inversion-free Berlekamp–Massey ("High-speed
    architectures for Reed–Solomon decoders", IEEE Transactions on VLSI
    Systems, 2001) is Schur-shaped: it updates a modified syndrome beside
    the locator instead of taking inner products.
  - So the decoder's shape is the one hardware converged on. The
    difference: hardware removes every inversion, and the decoder keeps
    one per group, 15 in all.
  - Whether an inversion-free local step would be cheaper for us is
    question 4.

### 4. Signal processing and control

- **There.**
  - Prony's method (1795) finds the frequencies in a sum of exponentials
    by finding the filter that annihilates the samples. The syndromes are
    such a sum, S_j = Σ e_i X_iʲ, and σ is that filter.
  - Levinson's recursion (1947) builds the filter step by step from inner
    products.
  - Schur's (1917) works on the data directly. It finds the reflection
    coefficients first and assembles the filter from them at the end.
  - In control theory, finding the smallest linear system that produces
    a given sequence (minimal realization) is the same problem again.
    Berlekamp–Massey was later recognized as a partial-realization
    algorithm.
- **What it shows us.**
  - The decoder is Schur-shaped. The extraction finds the heads, the
    analogue of the reflection coefficients, without forming σ. The
    synthesis assembles σ at the end.
  - **That order is what lets it work in place:** the heads overwrite
    the syndromes. A Levinson-shaped decoder (Berlekamp–Massey) holds σ
    and a second polynomial beside the syndromes, about 864 more qubits.
  - **What a qubit costs.** The score is R · Q² · T. With Q = 890 and
    T ≈ 357,000, one qubit is worth about 2T/Q ≈ 800 Toffolis. So the
    Schur shape is not a matter of taste here; it is forced.

### 5. Algebraic complexity: what a lower bound can say

- **There.**
  - The model that counts only "nonscalar" multiplications, with
    additions and multiplications by constants free, is ours, and ours
    is even more generous: every GF(2)-linear map is free, including
    squaring. (That is why N² costs nothing in the pair query.)
  - In that model, computing the continued fraction of two polynomials
    of degree n takes on the order of n log n multiplications, and fast
    algorithms reach that ("The computational complexity of continued
    fractions", SIAM Journal on Computing, 1983).
- **What it shows us.**
  - At n = 35 the bound cannot rule out a key equation several times
    cheaper than the decoder's, which uses about 2,200 product-equivalents
    forward (91,348 / 42).
  - It does not show that one exists. It also ignores memory, and our
    circuits have 50 working qubits.
  - The room it leaves may be room we cannot afford (avenue B).

## Avenues and questions

Each prediction was written before any test. The predictions are
committed in this change, and their commit is in `docs/paper/QUESTIONS.md`.

| # | Question | How we test it | Prediction |
|---|---|---|---|
| 1 | Does the confluent (double-knot) step, derived by us without divisions in the decoder's coordinates, give the pair query's Z map, q[Z + (hx + tr x)N²], with h = 0 on a node's first word and 1/q on its second? | Derive it, then check it in `tools/thiele_knots.py` against random data and against the closed form already checked on the gates | Yes, up to the decoder's choice of basis for the derivative word; 75% |
| 2 | Is multiplicity 3 cheaper than 2? | Extend question 1's derivation to second derivatives. Count products in L (126 Toffolis each) and divisions, for the extraction's queries and local steps, at multiplicities 2 and 3, with linear maps free | The ratio (3 over 2) lies between 0.85 and 1.10; best guess 1.0, no clear gain. Fewer node pairs are offset by second-derivative terms (N³ and cross terms). Below 0.95 it is worth building |
| 3 | Is a superfast (divide-and-conquer) elimination worth its memory? | Count the working qubits of the smallest layout we can write down | No: it needs more than 100 working qubits beyond the decoder's 50, worth more than 80,000 Toffolis at the score's price, to save under 30,000 |
| 4 | What does a group's fixed part (1,077 or 1,125 Toffolis, 15 groups) hold, and would an inversion-free local step be cheaper? | Tag the local step's calls on Kaggle, as the pair-query read did | The division with its undoing is more than half of the local step after the three single queries; an inversion-free step costs more, not less, because it rescales every later word |

The direction without a question yet: knots of degree 4, and so a
different continued fraction. We will come back to it if questions 1 and 2
show the confluent machinery working.

## Results

Worked on 2026-11-25, after the predictions above were pushed (commit
15a3000, 07:23 UTC).

**Question 1: yes, as predicted** (derivation; checked on samples).
- **The derivation.**
  - Write v = D/N for the value and w = Z/N² + s·v for the derivative,
    where s is a running shift.
  - Then the step φ ↦ q/(φ − P) gives N′ = D + xN, D′ = cN and
    Z′ = c[Z + (s·x + P′)N²], provided the shift moves on as
    s ↦ s + 1/c.
  - So the decoder's h is this shift. It is 0 at a node pair's first
    word and 1/c at its second, and 1/c + 1/c = 0 brings it back to 0.
- **Why the shift is the decoder's trick.**
  - Without it, Z′ = cZ + cP′N² + N(D + xN). The last term is a full
    product of two data words, about 126 Toffolis a query.
  - The shift replaces that term with h·x·N², which joins a product the
    query makes anyway: the h ≠ 0 tables cost only 10 Toffolis more than
    h = 0.
  - So the "basis" we expected is a shift, and it saves, by our estimate,
    about 120 Toffolis on each of the 420 queries.
- **The check.** Our code (`tools/confluent_knots.py`) computes the heads
  with exactly the pair query's map. It checks that the continued
  fraction matches value and derivative at every double knot:
  - 100 of 100 random cases held with 8 nodes, and 30 of 30 with 17
    (seeds 1 and 2);
  - with h = 0 everywhere (a planted fault), all 100 fail.

**Question 2: no, and worse than predicted** (a cost model; the
construction checked on samples).
- **The decoder's coordinates do not extend.** Written the same way, the
  second-derivative coordinate's update has a term c(DY + Z²)/N, so it is
  not even polynomial. We found this by symbolic computation in
  characteristic 2. The repair we worked through, rescaling the jet by N
  at each step, costs at least two more products of data words (N·N′ and
  N²·Z′). We did not find a cheaper one.
- **A working triple-knot construction.** It uses projective jets: two
  3-jets A/B, with no division inside a query. It needs 13 products in K
  a query. Checked: 60 of 60 cases held with 6 nodes, and 10 of 10 with 11.
- **The counts,** for the 33 conditions the decoder's nodes hold:

  | Layout | Queries | Products in K | Toffolis (× 42) |
  |---|---:|---:|---:|
  | Multiplicity 1, the decoder's form (3 a query) | 528 | 1,584 | 66,528 |
  | Multiplicity 2, the decoder: 210 pair queries and 45 single queries at 99 Toffolis (both measured; see question 4) | 255 | about 996 | 41,835 |
  | Multiplicity 2, projective jets (8 a query; the same 45 single queries) | 255 | about 1,786 | 75,015 |
  | Multiplicity 3, projective jets (13 a query) | 165 | 2,145 | 90,090 |

- **One caveat on the first row.** The decoder's single queries cost 99,
  less than one product in L (126), for a reason we have not read. If
  every simple-knot query cost 99, multiplicity 1 would be 52,272: still
  above the decoder's 41,835.
- **The ratio** is about 2.15 against the decoder, and about 1.2 like for
  like (both with projective jets). Our prediction, 0.85 to 1.10, was
  wrong: multiplicity 3 loses.
- **Local steps are not counted.** Triple knots need 11 nodes instead of
  18, each with three heads. Even free, those local steps could not close
  a gap of 48,000 Toffolis.
- **Not ruled out:** a cleverer coordinate for triple knots that we did
  not find.
- **What it teaches.**
  - With projective jets, multiplicity 1 is the cheapest of the three.
  - Multiplicity 2 pays only because of the shifted derivative.
  - The decoder sits at the one point on the dial where we know a cheap
    coordinate exists.

**Question 3: closed, as predicted** (a count).
- A divide-and-conquer elimination applies the left half's 2×2 transfer
  matrix to the right half.
- Held as polynomials over K, the matrix's four entries of degree about 16
  take 4 × 17 × 12 = 816 qubits at the top level, and more in evaluation
  form.
- That is sixteen times the decoder's 50 working qubits. At about 800
  Toffolis a qubit, it is worth more than the whole key equation
  (195,788).
- The most it could save is the queries themselves: the pair queries
  cost 74,760 forward and undone.

**Question 4: partly answered from a record we already had**
(`evidence/runs/stage4-dqi-calls.jsonl`, the stage-4 trace, which keeps
every call with a Toffoli).
- **The early groups' local step** (7 groups) costs 780 Toffolis forward:
  - two inverses of 192 each (`inverse_deferred`), 384 in all: 49%;
  - 396 in other products.
- **The three single queries** cost 99 each (the record's 99-Toffoli calls,
  by our matching), so the group's fixed part is
  780 + 3 × 99 = 1,077, the stage-4 figure exactly.
- **Two inverses per double node** is what our derivation says a double
  knot needs: one for the value's head, 1/N, and one for the derivative's,
  1/(w + P′). The two are sequential, so the batch-inversion trick from
  cryptography (one inverse for two) does not apply directly.
- **In the undoing,** each group's inverse costs 268 or 270
  (`inverse_closed`, 15 calls, 4,036 in all).
- **Against the prediction:**
  - "more than half" is wrong by a hair: 49% forward;
  - its second part, an inversion-free step, is not priced yet;
  - the late groups' local step (about 828 by subtraction) is not broken
    down in the record.

## Where this note stopped

Well inside the time box: about 20 minutes of reading the saved source and
checking, plus the writing, then about 25 minutes for questions 1 to 3,
and question 4 partly from a record already kept. Next in `docs/contexts/` is object 2, products in
GF(2¹²) and its extensions.
