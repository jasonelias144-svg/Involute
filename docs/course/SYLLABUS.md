# Syllabus

Day 1 is 2026-11-23. Every link below was checked against its arXiv
page on 2026-11-24. Later weeks are fixed, and their links checked, by
the end of the week before.

Background for every week: our notes on the competition's own papers,
`docs/references/`, starting with the competition's paper,
arXiv:2610.23832.

## Week 1 (spiral 1, days 2 to 8): understand the frontier

| Day | Date | Topic | Core reading | Assignment |
|---|---|---|---|---|
| 3 | Wed 2026-11-25 | `dqi` I: the problem, and why decoding matters | Jordan et al., *Optimization by Decoded Quantum Interferometry*, https://arxiv.org/abs/2408.08292; Khattar et al., *Verifiable Quantum Advantage via Optimized DQI Circuits*, https://arxiv.org/abs/2510.10967 | Predict the portfolio decoder's qubits from its design; then measure |
| 4 | Thu 2026-11-26 | `dqi` II: decoding in reversible circuits; undoing work cheaply | *Quantum Circuit Design for Decoded Quantum Interferometry*, https://arxiv.org/abs/2504.18334; Gidney, *Halving the cost of quantum addition*, https://arxiv.org/abs/1709.06648 (measurement-based uncomputation) | Trace one decoder round inside the 840 syndrome qubits; predict its Toffolis |
| 5 | Fri 2026-11-27 | Chemistry I: block encodings, factorizations, λ | von Burg et al., *Quantum computing enhanced computational catalysis*, https://arxiv.org/abs/2007.14460; Lee et al., *Even more efficient quantum computations of chemistry through tensor hypercontraction*, https://arxiv.org/abs/2011.03494 | Derive the λ_eff floor (46.786 in the public portfolio's notes) and check it |
| 6 | Sat 2026-11-28 | Chemistry II: angle loading, table lookup, Givens rotations | Babbush et al., *Encoding Electronic Spectra in Quantum Circuits with Linear T Complexity*, https://arxiv.org/abs/1805.03662; Low, Kliuchnikov & Schaeffer, *Trading T gates for dirty qubits in state preparation and unitary synthesis*, https://arxiv.org/abs/1812.00954; *Exact verification of Givens rotation circuits for efficient quantum phase estimation of iron-sulfur clusters*, https://arxiv.org/abs/2610.37847 | Predict the loaders' Toffolis per pass (4,028 measured, the portfolio); start fit 3 when the GPU quota renews |
| 7 | Sun 2026-11-29 | `invsqrt` I: fixed-point arithmetic | Häner et al., *Optimizing Quantum Circuits for Arithmetic*, https://arxiv.org/abs/1805.12445; Gidney, *Windowed quantum arithmetic*, https://arxiv.org/abs/1905.07682 | Check Gemini's Theorem 19 with an exhaustive model |
| 8 | Mon 2026-11-30 | `invsqrt` II: rotations and their T cost; the week's look back | Ross & Selinger, *Optimal ancilla-free Clifford+T approximation of z-rotations*, https://arxiv.org/abs/1403.2975 | Explain the portfolio circuit's 34 rotations at 28.97 T each; write the look back |

Optional this week: *Halving the cost of QROM*, https://arxiv.org/abs/2605.20334.

## Later weeks, in outline (links to be fixed and checked)

- Week 2 (spiral 2): finite-field arithmetic and decoding inside the
  registers; rounding and word design for the chemistry table; the
  43-qubit `invsqrt` generator.
- Week 3 (spiral 3): spectral amplification and 7-bit words; what
  separates the portfolio from the frontier on each task.
- Weeks 4 to 6 (spirals 4 to 6): the main attack's subject, chosen at
  the day-14 review.
- Breadth days, among them: error correction and the surface code
  (Fowler et al., *Surface codes: Towards practical large-scale quantum
  computation*, https://arxiv.org/abs/1208.0928); AI search for
  algorithms (*AlphaEvolve: A coding agent for scientific and
  algorithmic discovery*, https://arxiv.org/abs/2506.13131, and the
  LLM-circuits paper in `docs/references/`).
- Weeks 7 and 8 (spirals 7 and 8): robustness, the final, the write-up.
