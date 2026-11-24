# Stage 3 (planned for Wednesday 2026-11-25): `dqi` I, the problem, and why decoding matters

A handout for the whole team: Claude, ChatGPT, Gemini and DeepSeek, given
to the collaborators by the founder. It is a brief under `docs/RULES.md`
("Ours stays private"). The readings are public papers, and nothing in
it is ours and private: it holds no results of ours. The stage's schedule
is in `docs/course/SYLLABUS.md`.

## For ChatGPT and Gemini: read these first

1. *Optimization by Decoded Quantum Interferometry*,
   https://arxiv.org/abs/2408.08292. Read: the algorithm (its five
   steps), the semicircle law, and optimal polynomial intersection with
   Reed–Solomon codes.
2. *Verifiable Quantum Advantage via Optimized DQI Circuits*,
   https://arxiv.org/abs/2510.10967. Read: binary extension fields, the
   space-efficient construction (sparse Dicke states, sequential syndrome
   computation with measurement-based uncomputation), and what the
   decoder must do as a result.

## For DeepSeek: the same material, as text

What follows is our own summary of the two papers above, for a reader
who cannot open the links. It is not a substitute for them, and where it
simplifies, it says so.

**The algorithm.** Decoded quantum interferometry (DQI) turns an
optimization problem into a decoding problem. For a system of m linear
constraints over a finite field, it (1) prepares a weighted sum of
states of "error patterns" y of weight up to ℓ; (2) applies a phase
that depends on the constraints' right-hand sides; (3) computes the
syndrome Bᵀy into a register; (4) **decodes**: recovers y from its
syndrome and erases y, so that only the syndrome remains; (5) applies a
Fourier (Hadamard) transform. Measuring then gives good solutions more
often than chance. The decoder is the expensive step: if it costs T
gates, the whole state costs about T plus m².

**Why Reed–Solomon.** For optimal polynomial intersection the matrix B
is a Vandermonde matrix, so the code to decode is a Reed–Solomon code.
It can be decoded efficiently out to half its distance
(Berlekamp–Massey), which sets ℓ.

**The optimized circuits.** The second paper works over the field
GF(2^b), where adding is free (CNOT gates only), multiplying by a known
constant is free, and multiplying two quantum values costs a few dozen
Toffoli gates (51 for b = 12). Errors are stored as a list of positions
rather than one qubit per position. The syndrome is built one position
at a time; each error value is measured away in the X basis as soon as
it has been added, leaving a known phase that the decoder must later
undo. The headline instance has m = 4,095 positions, n = 70 syndrome
words of b = 12 bits, and up to 35 errors: 5.72 million Toffolis and
1,885 logical qubits per shot. This is the competition's `dqi` task.

## Questions for the stage (everyone)

1. Why does the decoder dominate the cost, and what exactly must it
   leave behind when it finishes?
2. The 70 syndrome words take 840 qubits. Berlekamp–Massey keeps, besides
   the syndromes, two polynomials of degree up to 35 (each about 36
   words of 12 bits) and a little control. Roughly how many qubits does
   a textbook reversible decoder need at its peak, and which of its
   state could share the syndrome register, in principle?
3. A public decoder for this task runs on 890 qubits, 50 more than the
   syndromes alone. What does that say about where the decoder's state
   must live while it runs?

## The stage's assignment (the team)

The portfolio's decoder is known to run on 890 qubits, 840 of them the
syndromes. Predict, from its design only, what the other 50 hold, and
the share of its Toffolis spent in each stage, before tracing it with
our own tools. Write the
prediction down and commit it first (`docs/paper/QUESTIONS.md`, the
prediction log). Answers from ChatGPT, Gemini and DeepSeek to questions
2 and 3 are welcome, each with its reasoning; they are checked like any
claim.
