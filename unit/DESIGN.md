# Unit 0: a basic unit designed from the ground up

Written by Claude (technical lead), 2026-11-23, at the founder's
invitation. A design page: the design comes first, with its predictions,
and code comes after. "Unit 0" is a working name for the first unit of
Involute.

This page was first written in the TriNet repository (branch
`claude/new-unit`, commit a3c7360, not merged) and moved here when the
founder started Involute. References to TriNet's files and results point
to https://github.com/jasonelias144-svg/TriNet; the results are sections
of its `experiments/README.md`.

Claims carry the labels of TriNet's `docs/NEURON-CATALOG.md`:
**Established**, **Reported**, **Leading theory**, **Contested**,
**Open**, **Our reading**, **Our proposal**, and **Our result** (shown
here, by proof or exhaustive test).

## Why this page

The founder, 2026-11-23, in conversation with Claude:

> "Also, consider TriNet was just one idea. We can explore others. Maybe
> start with a two-channel. My point is that we do not need to be locked
> into TriNet. The whole fault I am exploiting is this very fact that
> once a particular neuron architecture was established as standard, it
> became costly to change and everyone continued build long from there.
> I don't want us to make the same mistake of investing so much in
> TriNet that we forget it as one option mentioned casually."

> "I have you my ideas of how to build a basic neuron in different ways,
> but I would rather, at this point, let you design it from the ground
> up. Not starting with TriNet, but starting with an invitation to build
> something from scratch that takes everything we have learned and
> utilizes that knowledge to design a new basic neural processing unit.
> And then we can build from there."

Earlier the same day, on images:

> "the three-channel neuron was meant to be efficient for image
> processing because of the ability to associate a pixel with a neuron.
> But if the pixels have already been flattened in the data, to
> accommodate single channel neurons, then we would not expect to see the
> benefit. I would be curious with the same image data, but for TriNet,
> the training data is formatted to take advantage of its architecture,
> instead of training with data that was processed for a different neuron
> topology."

The fault the founder names has a name in the field: the hardware
lottery (Hooker, 2021), when a research idea wins because it suits the
software and hardware of the day, not because it is better than the
alternatives.

## What we have learned

The evidence this design starts from:

1. **An error-correcting fast memory learns recall in the text.**
   TriNet's memory is written by the delta rule: it writes the
   difference between what it sees and what it would have predicted.
   One TriNet of 33,748 parameters learns the harder task, where a small
   Transformer, untuned, did not ("Stage A"). The rule is the
   Widrow–Hoff rule (1960). As a memory inside a sequence model it is a
   "fast weight programmer" (Schlag, Irie & Schmidhuber, 2021), and
   DeltaNet and Gated DeltaNet train it at scale (Yang et al., 2024;
   Yang, Kautz & Hatamizadeh, 2024). **Established** for the rule; for
   this task, our result.
2. **Seeds differ more than models.** With three seeds no TriNet variant
   was shown better than another ("What Stage A shows"). Every
   comparison here needs five seeds or more.
3. **A loop over characters is slow on a GPU.** TriNet's step time
   hardly changes with the batch, and its memory runs out first ("Speed
   on a GPU"). If the gates read only the input, not the memory, the
   update can be computed in parallel chunks (Yang et al., 2024).
4. **A phase can be learned, but read as Re(qF) it costs on longer
   texts.** Complex retention learned the task when its angles started
   near zero, was not better, and lost 0.8 to 11.0 points at 260
   characters, where TriNet lost at most 2.6 ("Complex retention").
   Rotary positions in Transformers also extrapolate poorly to longer
   texts (Press, Smith & Lewis, 2022; **Reported**).
5. **A matrix written by the delta rule reads more cleanly than a
   hologram's superposition.** In our simulation a hologram's read-out
   falls as 1/√n with n memories, and 64 × 64 matrices of the same
   4,096 numbers read more cleanly ("Writing and reading a hologram").
6. **Not yet known: which of TriNet's other parts matter.** The fair
   comparison now running takes out the receptor bus, the reading of
   surprise, the gates, the shunt, the delay line and the clamp, one at
   a time. Its predictions were written before any result was read
   ("The fair comparison", TriNet's branch `claude/fair-comparison`).

## Principles

Each comes from the evidence above or is labelled a choice.

1. **The unit carries its own small memory, written by correcting its
   errors** (evidence 1, 5).
2. **Two inputs:** evidence from below, and context from above. In the
   cortex, pyramidal cells take input from below on their basal
   dendrites and feedback from above on their apical dendrite (Larkum,
   2013; **Established** for the anatomy, **Leading theory** for its
   role). Here the context steers what the unit looks for and how
   strongly it answers.
3. **Two outputs: what it found, and how surprised it was.** These are the
   founder's two channels, each given a job. The surprise is the size of
   the memory's error, which the unit computes anyway. A level above can
   use it to set boundaries (TriNet's `docs/NEURON-CATALOG.md`, "Levels of
   text").
4. **Divide as well as add.** Divisive normalization, a response divided
   by the pooled activity around it, is found in many systems of the
   brain (**Established**); that it is a canonical computation is a
   **Leading theory** (Carandini & Heeger, 2012). It gives invariance to
   brightness and scale. Multiplication gives gating (Dauphin et al.,
   2017; Shazeer, 2020).
5. **Fit the hardware without being captured by it.** Every part is
   written as matrix products and parallel scans. Anything that must wait
   for the step before it waits only at chunk boundaries: for example,
   context from above arrives one chunk late (evidence 3). A choice.
6. **Every feature is a dial whose "off" is a simpler unit,** so each
   part can be taken out and measured (evidence 2, 6). A choice.
7. **One interface at every level,** so units compose into larger units:
   the fractal design of TriNet's `docs/NEURON-CATALOG.md`. A choice.
8. **A phase only where it pays,** tested on texts longer than training
   (evidence 4).

## What the unit is

A unit here is a small population of neurons sharing one memory, not a
single neuron. **Our reading:** a single artificial neuron is a weighted
sum and a nonlinearity, and changing the nonlinearity alone (ReLU, GELU,
SwiGLU) has moved results by small amounts; what a population stores
between steps, and how, has moved them far more (evidence 1). The
founder's cells (TriNet's `docs/NEURON-CATALOG.md`, "The general cell")
stay in play as the unit's nonlinearity, one dial among the others.

### Inputs and outputs

- In: `x_t`, evidence from below (width d), and `c_t`, context from
  above (width d_c; zero where there is no level above).
- Out: `y_t`, what it found (width d), and `s_t`, its surprise (one
  number).

### One step

With a memory S (d_k × d_v), starting at zero:

    h_t  = SiLU(conv4(x)_t)                   short causal convolution
    k_t  = l2(SiLU(W_k h_t))                  key, length 1
    v_t  = W_v h_t                            value
    q_t  = l2(SiLU(W_q h_t + U_q c_t))        query: context steers it
    a_t  = sigmoid(A h_t + b_a)               decay, one per key row
    b_t  = sigmoid(w_b·h_t + u_b·c_t + b_b)   write strength, one number

    D_t  = diag(a_t) S_{t-1}                  the memory, faded
    e_t  = v_t − k_t D_t                      the error: what it missed
    S_t  = D_t + b_t · k_tᵀ e_t               the delta rule
    s_t  = |e_t| / √d_v                       surprise

    o_t  = q_t S_t                            the read
    n_t  = o_t / √(σ² + mean(o_t²))           divided by pooled activity
    y_t  = W_o (n_t ⊙ SiLU(W_g h_t + U_g c_t))   gain from context

`l2(·)` scales a vector to length 1; σ is learned. A block adds `y_t`
to its input and a small MLP after it, as Gated DeltaNet's blocks do.

The gates (a_t, b_t) read the input and the context, never the memory,
so the whole sequence can be computed in chunks (principle 5). The
surprise is an output, not an input to the gates. That is the
difference from TriNet, whose gates read surprise; the fair comparison's
`trinet-no-surprise` arm tests whether the difference costs anything.

### The three channels

Between two levels the unit has three kinds of connection: content up
(`y`), surprise up (`s`), and context down (`c`, the level above's `y`).
**Our reading:** this is one way to give the founder's three channels
each a job. It is not TriNet's red, blue and yellow, and it is not
claimed to be.

### Levels

A second unit reads spans of the first one's output: it takes the mean of
`y` over each span, and its own `y` returns to the first unit as `c` for
the next span. A span ends where the first unit's surprise passes a
threshold (learned), or, as the control, every n characters. This is the
experiment of TriNet's `docs/NEURON-CATALOG.md`, "Levels of text", with
the boundaries set by surprise.

### What is not new

**Our reading.** The memory is the gated delta rule (evidence 1; Yang,
Kautz & Hatamizadeh, 2024), with a decay per key row as in RWKV-7 (Peng et
al., 2025); the short convolution, the normalized keys and the output gate
are Gated DeltaNet's too. What may be new is the interface: context from
above in the query, the gates and the gain; surprise as an output;
boundaries from surprise; and the input formats for images. Most new units
lose to tuned standard ones, so this design is built to find out quickly
and cheaply which of these ideas earn their place.

## Dials

| Dial | Off (simpler) | On | Tests |
|---|---|---|---|
| Memory | no memory: a gated MLP | the delta-rule memory | T1 |
| Write | adds `k_tᵀ v_t` (Hebbian) | corrects the error (delta rule) | T1 |
| Decay | one number per step | one per key row | T1, T2 |
| Convolution | none | over the last 4 steps | T1 |
| Context | `c_t = 0` | from the level above | T4 |
| Division | none | divided by the pooled activity (σ learned): the read, and for images each pixel's channels | T3 |
| Phase | real memory | rotating memory (as complex retention) | T2 |
| Cell | SiLU | the founder's cells, from the catalog | T1, T3 |
| Boundaries | every n characters | where surprise passes a threshold | T4 |

## Tests, in order

Each against the plain unit (the delta-rule memory, with every other dial
off), the `gated-delta` model, a tuned Transformer of the same size and
TriNet, on the same harness, five seeds or more.

- **T1, recall:** the harder task, at Stage A's size (about 33,700
  parameters), on Kaggle's CPU sessions.
- **T2, length:** trained on texts of about 125 characters, tested at
  260 and 500.
- **T3, images:** CIFAR-10 at full size and with 1,000 and 5,000
  training images. Two formats of the same images: each pixel's red,
  green and blue kept as three channels with their own weights (the
  founder's format), and the usual mixed one. Then colour under
  brightness from 0.05 to 20 times.
- **T4, levels:** real text at the character level, one unit against
  two levels, with spans set by surprise or fixed; bits per character
  at the same compute.
- **T5, speed:** the chunked form on Kaggle's T4, against the step form
  (equal to it within rounding, tested) and the Transformer, as in
  "Speed on a GPU".

## Predictions, written before any code

**Our proposal**, each to be checked:

1. On T1, unit 0 is within the noise of `gated-delta` (as the fair
   comparison's predictions define it): its memory is the same rule.
2. With the Hebbian write it scores more than 10 points below the delta
   rule. (Fairly confident: a sum forgets an old value only by fading
   everything, so it trades the overwritten values against the old
   ones.)
3. A decay per key row and the convolution are each within the noise on
   T1. (Weakly held; the fair comparison's `trinet-no-delay` bears on
   the second.)
4. On T2, unit 0 loses at most 3 points from 125 to 260 characters, as
   TriNet does. With the phase dial on, it loses more, as complex
   retention did.
5. On T3's brightness test, with each pixel's channels divided by their
   pooled activity, the accuracy changes by less than 2 points from 0.05
   to 20 times; with no division and no other normalization of the
   input, it falls by more than 20 points at the extremes. (A sanity
   check: the division cancels a common scale, up to the small σ.)
6. On T3, the founder's format does better than the mixed one with
   1,000 training images, by more than the spread over seeds. (About
   even chances.)
7. On T4, spans set by surprise give fewer bits per character than fixed
   spans at the same compute. (About even chances.)
8. On T5, at the `1m` size and 512 characters, the chunked form trains
   within 3 times the Transformer's characters a second, where the
   Transformer trained 86 times faster than TriNet's loop.

## The quantum form

The founder, 2026-11-23: "can we make a clean pivot and turn this
competition into a way of developing our neural unit that you designed?"
(STATUS.md, Decided). The answer is the same unit with a second back end:
a fault-tolerant quantum computer, where cost is counted in Toffoli gates
and logical qubits, and every step must be reversible.

### Why the competition is its test

**Our reading,** untested: three of the most expensive operations of the
unit's quantum form are the competition's three tasks. (The unit's d × d
matrix products are another, which the competition does not cover.)

| The unit's operation | On a quantum computer | The competition task |
|---|---|---|
| Divide the read by the pooled activity | An inverse square root, 1/√(σ² + mean o²) | `invsqrt`: phasing by 1/√x |
| Correct an error from a mismatch | **Our proposal:** if the memory keeps only a compressed fingerprint (a syndrome) of the error, infer the error from it, then clean up | `dqi`: Reed–Solomon syndrome decoding |
| Load learned weights, then rotate | Lookup tables (QROM) and controlled rotations | `dfthcsos`: lookup tables and Givens rotations |

How close each match is:

- `invsqrt` writes 1/√x into a phase and discards the value. The unit
  needs the value itself, then a multiplication, so only the core (the
  lookup and the Newton step) is shared.
- The unit can compute its error directly. Decoding from a fingerprint
  is needed only if the memory keeps syndromes, which is a design choice
  of ours, not a necessity.
- In `dfthcsos`, the Givens rotations act on the orbitals' amplitudes;
  they are not kickmix circuits, and the task prices them by formula.

**Our proposal.** `dfthcsos` loads a molecule's coefficients into
rotations; a quantum unit could load its weights the same way. A lookup
table pays only when a quantum register chooses the weight; fixed
classical weights can be compiled in as constants. So techniques the
competition produces could become parts of the unit. They are priced and
verified on the competition's instances, not yet in the unit.

### What changes

**Our proposal,** with the facts it rests on labelled.

1. **The cost model** is Toffolis × qubits, not arithmetic operations or
   memory bandwidth. Every dial is priced in those units.
2. **The output is a phase.** The natural activation on a quantum computer
   is a phase written onto the state (phase kickback), as the `invsqrt`
   task does; reading it needs interference in the layers after it.
3. **Nonlinearity** follows the competition's pattern: compute into
   scratch qubits, apply the phase, uncompute. **Established:**
   measurement-based uncomputation removes the Toffoli from uncomputing
   an AND, which halves the cost of computing and uncomputing it
   (Gidney 2018; the competition overview, "What makes a circuit
   expensive"). For wider scratch values a phase correction remains.
4. **Weights are coarse,** −1, 0 or +1, so that multiplication becomes
   addition; learned tables are loaded by lookup; every approximation is
   made within a stated tolerance, as the competition allows.
5. **Memory must pay for forgetting** (below): writes become XORs, and the
   staging of their clean-up (pebbling) becomes the memory's design.
6. **Surprise becomes a fingerprint** of the error, and correcting from a
   fingerprint is decoding.
7. **Testing uses kickmix.** A unit built from reversible gates, phases
   and measurement-based uncomputation can be checked on a classical
   computer by fuzz testing, as the competition checks circuits.
   **Established** (the competition overview): by linearity, a circuit
   that gives the right output and the right phase on every basis input,
   with clean scratch qubits, is right on every superposition. Fuzz
   testing does not show "every input": it bounds the fraction ε of
   inputs that fail, and the output is then within 2√ε of the ideal.
   Parts priced by formula, such as `dfthcsos`'s rotations, are outside
   this check.
8. **The honest limit.** **Established:** such a unit can be simulated
   classically on each input, so it gives no quantum speed-up by itself.
   **Open:** its use, as a learned part inside a quantum algorithm, for
   example a learned phase oracle.

### The delta rule over GF(2): writing is erasing

**Our result** (`unit/gf2_delta.py`, tested in `tests/test_gf2_delta.py`).
Over GF(2), with a key k (a row of d_k bits) and a value v, the delta rule
is S′ = S + kᵀ(v + kS) = (I + kᵀk)S + kᵀv. Let P = kᵀk; then
P² = kᵀ(kkᵀ)k = (k·k)P, and k·k is the parity of k's weight.

- **Odd weight:** (I + P)kᵀ = 0, so the update is not invertible, and
  kS′ = v exactly. The write is a perfect overwrite, and it erases.
- **Even weight:** P² = 0, so (I + P)² = I; and (I + P)kᵀ = kᵀ, so a
  second write of the same v gives back S. Also kS′ = kS. It is
  reversible, and it writes nothing that its own key reads.

So a write that can be read back must erase, and on a quantum computer
erasing costs fresh qubits or a measurement. This ties to the book *A
Mathematical Theory of Opposites*: Chapter 23 (involutions) and §28.4 (an
inverse that depends on the field). The test checks every write against
the closed form, and both cases exhaustively for small sizes; the
algebra holds for all sizes. That a write that can be read back must
erase holds over any field.

### Predictions for the quantum form, written before any circuit

**Our proposal**, each to be checked with kickmix. (Made precise at
review, 2026-11-23, before any circuit was built.)

1. A 1/√x phase with a 12-bit input and relative error 2⁻¹², built with
   the competition's techniques, costs at most a fifth of the qubits ×
   (Toffolis + T/4) of the `invsqrt` circuit in the day-1 public best
   (2026-11-23: 37 qubits, 34.07 times better than the reference;
   22-bit input, error 2⁻²⁴). (Fairly confident: qubits × Toffolis grows
   about as the cube of the bit width, which alone gives about 1/8.)
2. A binary memory with d_k = d_v = 8 that keeps its last w = 4 writes
   reversibly needs more logical qubits than all the rest of the unit
   (8 inputs of 8 bits, a 12-bit normalization). (Fairly confident.)
3. With weights held in qubits, a multiply–accumulate of an 8-bit input
   into a 12-bit sum costs at least four times fewer Toffolis with a
   weight of −1, 0 or +1 (2 qubits) than with a 4-bit weight. (About
   even chances: a schoolbook count gives three to four times.)
4. A whole unit that keeps no write history (w = 0), with 4 inputs of
   8 bits, an 8 × 8-bit memory, a 12-bit normalization and a phase
   output, fits in at most 128 qubits, the width limit of `dfthcsos`'s
   circuits, when built with the competition's techniques. (About even
   chances: the registers alone take 108 qubits, leaving 20 for
   scratch.) If prediction 2 holds, a unit that keeps 4 writes does not
   fit: its memory would need more than 64 qubits, and its 8 inputs
   another 64.

### Order of work for the quantum form

1. **The library:** each technique the competition produces, as a tested,
   reusable part.
2. **A first unit,** composed from the library, checked with kickmix and
   priced.
3. **By 2027-01-20:** the priced unit, and these predictions checked.

## Guard rails

- Every unit is compared with the plain unit, on the same harness and
  seeds.
- No speed work beyond the chunked form until a unit wins on T1 to T4.
- Predictions are written before results, and results that go against
  them are kept and reported.
- TriNet stays one option among others: it is an entry in every
  comparison, not the starting point of this design.
- What the work is for, its names, and anything published stay the
  founder's decisions.

## Order of work

1. The fair comparison's results, which may add dials (for example, if
   the receptor bus is shown to help).
2. Unit 0 in PyTorch, one step at a time, with tests: causal, the cache
   equal to a full pass, each dial's "off" equal to the simpler unit.
3. T1 and T2 on Kaggle's CPU sessions.
4. The chunked form, tested equal to the step form, then T5.
5. T3 and T4.

The code lives in `unit/` in this repository. The classical form's tests
(T1 to T5) use TriNet's tasks and scoring, copied here when they are
needed; they wait until after the competition (STATUS.md). The quantum
form comes first.

## Sources

- Carandini, M., & Heeger, D. J. (2012). Normalization as a canonical
  neural computation. *Nature Reviews Neuroscience*, 13(1), 51–62.
- Dauphin, Y. N., Fan, A., Auli, M., & Grangier, D. (2017). Language
  modeling with gated convolutional networks. *ICML 2017*.
  arXiv:1612.08083.
- Gidney, C. (2018). Halving the cost of quantum addition. *Quantum*, 2,
  74. arXiv:1709.06648.
- Hooker, S. (2021). The hardware lottery. *Communications of the ACM*,
  64(12), 58–65. arXiv:2009.06489.
- Larkum, M. (2013). A cellular mechanism for cortical associations: an
  organizing principle for the cerebral cortex. *Trends in
  Neurosciences*, 36, 141–151.
- Peng, B., et al. (2025). RWKV-7 "Goose" with expressive dynamic state
  evolution. arXiv:2503.14456.
- Press, O., Smith, N. A., & Lewis, M. (2022). Train short, test long:
  attention with linear biases enables input length extrapolation.
  *ICLR 2022*. arXiv:2108.12409.
- Schlag, I., Irie, K., & Schmidhuber, J. (2021). Linear Transformers
  are secretly fast weight programmers. *ICML 2021*. arXiv:2102.11174.
- Shazeer, N. (2020). GLU variants improve Transformer. arXiv:2002.05202.
- Widrow, B., & Hoff, M. E. (1960). Adaptive switching circuits. *IRE
  WESCON Convention Record*, Part 4, 96–104.
- Yang, S., Wang, B., Zhang, Y., Shen, Y., & Kim, Y. (2024).
  Parallelizing linear Transformers with the delta rule over sequence
  length. *NeurIPS 2024*. arXiv:2406.06484.
- Yang, S., Kautz, J., & Hatamizadeh, A. (2024). Gated delta networks:
  improving Mamba2 with delta rule. arXiv:2412.06464.
