# Syllabus

Stages are numbered by the day of the plan they are planned for: day 1
is Monday 2026-11-23, and stages 1 and 2 (the 23rd and 24th) went to the
first entry and to setting the course up. A stage starts as soon as the
one before it is done (`README.md`, "Stages, not days"); the table keeps
the planned date, and gains the actual dates as stages finish.

Every link in this file was checked against its arXiv page on
2026-11-24: the page's title against the title cited. Later weeks get
their readings, checked the same way, by the end of the week before.

Readings are cited by title and link, as our own writing credits work
(`docs/RULES.md`). Whether a reading list should also name the authors
is a question with the founder (`STATUS.md`, "Open questions").

Background for every week: our notes on the competition's own papers,
`docs/references/`, starting with the competition's paper,
arXiv:2610.23832.

## Week 1 (spiral 1, stages 2 to 8): understand the frontier

Each assignment predicts something not yet measured, so that the
prediction can be wrong, and says what is already known. Where a known
figure is given (stages 3, 5, 6 and 8), the prediction is of what explains
it, and the prediction log marks the figure "Known beforehand".

| Stage | Planned for | Topic | Core reading | Assignment |
|---|---|---|---|---|
| 3 | Wed 2026-11-25 (done 2026-11-24) | `dqi` I: the problem, and why decoding matters | *Optimization by Decoded Quantum Interferometry*, https://arxiv.org/abs/2408.08292; *Verifiable Quantum Advantage via Optimized DQI Circuits*, https://arxiv.org/abs/2510.10967 | The portfolio decoder runs on 890 qubits, 840 of them syndromes (known). Predict what the other 50 hold, and the share of its Toffolis in each stage, before tracing it |
| 4 | Thu 2026-11-26 (done 2026-11-24) | `dqi` II: decoding in reversible circuits; undoing work cheaply | *Quantum Circuit Design for Decoded Quantum Interferometry*, https://arxiv.org/abs/2504.18334; *Halving the cost of quantum addition*, https://arxiv.org/abs/1709.06648 (measurement-based uncomputation) | Predict the Toffolis of one decoder round inside the 840 syndrome qubits; then trace it |
| 5 | Fri 2026-11-27 (done 2026-11-24) | Chemistry I: block encodings, factorizations, λ | *Quantum computing enhanced computational catalysis*, https://arxiv.org/abs/2007.14460; *Even more efficient quantum computations of chemistry through tensor hypercontraction*, https://arxiv.org/abs/2011.03494 | Derive the λ_eff floor ourselves (the public portfolio's notes give 46.786) and check it against the official verifier's formula |
| 6 | Sat 2026-11-28 (measured 2026-11-24) | Chemistry II: angle loading, table lookup, Givens rotations | *Encoding Electronic Spectra in Quantum Circuits with Linear T Complexity*, https://arxiv.org/abs/1805.03662; *Trading T gates for dirty qubits in state preparation and unitary synthesis*, https://arxiv.org/abs/1812.00954; *Exact verification of Givens rotation circuits for efficient quantum phase estimation of iron-sulfur clusters*, https://arxiv.org/abs/2610.37847 | The portfolio's 15 loaders cost 4,028 Toffolis per pass (known: the sum of `toffoli_per_call` in `evidence/runs/portfolio-rebuild-2.json`). Predict what one loader would cost at 7-bit words, before pricing it; start fit 3 when the GPU quota renews |
| 7 | Sun 2026-11-29 | `invsqrt` I: fixed-point arithmetic | *Optimizing Quantum Circuits for Arithmetic*, https://arxiv.org/abs/1805.12445; *Windowed quantum arithmetic*, https://arxiv.org/abs/1905.07682 | Predict, from Gemini's Theorem 19 as stated, which input classes would break its slot routing; then check it on every input with an exact model |
| 8 | Mon 2026-11-30 | `invsqrt` II: rotations and their T cost; the week's look back | *Optimal ancilla-free Clifford+T approximation of z-rotations*, https://arxiv.org/abs/1403.2975 | The portfolio circuit spends about 29.2 T per rotation on its 34 rotations (from its gate report: C = 72,440.35 / 43 = 1,684.66, less 1,436.09 Toffolis, times 4, less 1.75 T, over 34). Predict the T per rotation from its angles' precision, then compare; write the look back |

Optional this week: *Halving the cost of QROM*, https://arxiv.org/abs/2605.20334.

## Later weeks, in outline

- Week 2 (spiral 2): finite-field arithmetic and decoding inside the
  registers; rounding and word design for the chemistry table; the
  43-qubit `invsqrt` generator.
- Week 3 (spiral 3): spectral amplification and 7-bit words; what
  separates the portfolio from the frontier on each task.
- Weeks 4 to 6 (spirals 4 to 6): the main attack's subject, chosen at
  the day-14 review.
- Breadth stages, among them: error correction and the surface code
  (*Surface codes: Towards practical large-scale quantum computation*,
  https://arxiv.org/abs/1208.0928); AI search for algorithms
  (*AlphaEvolve: A coding agent for scientific and algorithmic
  discovery*, https://arxiv.org/abs/2506.13131, and the LLM-circuits
  paper in `docs/references/`).
- Weeks 7 and 8 (spirals 7 and 8): robustness and the final.
