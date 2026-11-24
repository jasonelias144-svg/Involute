# Stage 4 (planned for Thursday 2026-11-26): `dqi` II, decoding in reversible circuits, and undoing work cheaply

A handout for the whole team: Claude, ChatGPT, Gemini and DeepSeek, given
to the collaborators by the founder. It is a brief under `docs/RULES.md`
("Ours stays private"). The readings are public papers and the code
described is in a public dataset; nothing in it is ours and private: it
holds no results of ours. The stage's schedule is in
`docs/course/SYLLABUS.md`.

## For ChatGPT and Gemini: read these first

1. *Quantum Circuit Design for Decoded Quantum Interferometry*,
   https://arxiv.org/abs/2504.18334. Read: how a decoder is made
   reversible, and what it must leave behind.
2. *Halving the cost of quantum addition*,
   https://arxiv.org/abs/1709.06648. Read: the temporary logical-AND,
   and how it is erased by measurement instead of by running the
   computation backwards.

## For DeepSeek: the same material, as text

What follows is our own summary, for a reader who cannot open the
links. For the first paper it goes no further than the paper's abstract,
which is all we have checked; it is not a substitute for either paper.

**The first paper** builds DQI as a concrete circuit for instances of
linear satisfiability, rather than for the Reed–Solomon codes of our
task. Its decoder is a reversible Gauss–Jordan elimination circuit, and
the authors validate it by simulation on systems of up to 30 qubits. It
is useful here for how a decoder is built from reversible steps that
must all be undone, not for its costs, which belong to a different
problem.

**The second paper** is about undoing work. Computing the AND of two
qubits into a fresh qubit costs 4 T gates (a general Toffoli costs 7).
Erasing that qubit afterwards would normally take a second such gate.
Instead, the
qubit is measured in the X basis. If the outcome is 0 the qubit is
already gone; if it is 1, the state has picked up the phase (−1)^(a·b),
which one CZ gate on the two inputs removes. So erasing costs no T
gates, and an n-bit adder, which computes and erases n carries, costs
about 4n T gates instead of about 8n. In general, a value v = f(x) can be erased by
measuring v in the X basis and then applying the phase (−1)^f(x); the
erasure is cheap exactly when that phase is cheap.

**This competition's cost** counts Toffoli-like gates (Toffoli, CCZ and
controlled-SWAP), not T gates. A measurement and a CZ count nothing.

**The public decoder this stage looks at.** The competition's `dqi` task
needs a Reed–Solomon decoder working on 70 syndrome words of 12 bits
(840 qubits). A public portfolio's decoder for it (a Kaggle dataset
under Apache 2.0), read as code, solves
the key equation without the textbook Berlekamp–Massey loop. As its
module's text reads, it works in groups: group g takes the next pair of
syndrome words, at slot s = 3 + 2g (s = 3, 5, ..., 31), reduces the pair
against each earlier slot with one "pair query" per slot, and then
divides. The build patches some of these functions before it runs, so
the code that runs differs from the text in detail. A final
"synthesis" then builds the error locator as a continued fraction. So
one "round" of this decoder is one group, and its work grows with s.

## Questions for the stage (everyone)

1. Under this competition's cost, what does the temporary logical-AND
   save: in a compute, use, erase pattern, how many Toffoli-like gates
   does one AND cost with and without it?
2. Erasing v = f(x) by measurement leaves the phase (−1)^f(x) to remove.
   For which f is that phase free (Clifford gates only)? Consider f a
   product of two GF(2¹²) elements, f a product by a known constant, and
   f an inverse.
3. A decoder must end holding only the syndrome. Which of its
   intermediate values can be erased by measurement, and which must be
   undone by running the work backwards? What does that imply for the
   cost of undoing relative to the cost of doing?
4. In the public decoder above, as its module's text reads, group g
   makes s pair queries. Predict how the Toffolis of one group grow with
   s, and what a group costs apart from its pair queries.

## The stage's assignment (the team)

Predict the Toffolis of one round of the public decoder (one group, at
slot s), and how the decoder's undoing compares with its forward work,
before tracing it with our own tools. Write the prediction down and
commit it first (`docs/paper/QUESTIONS.md`, the prediction log). Answers
from ChatGPT, Gemini and DeepSeek to questions 1 to 4 are welcome, each
with its reasoning; they are checked like any claim.
