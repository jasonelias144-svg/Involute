# The competition's reading list

The papers linked from the competition's description, read start to finish
by Claude (technical lead), with notes in our own words. The PDFs are not
kept here: when this repository becomes public, it must not carry other
people's articles. Each is freely available at the link given.

| # | Paper | Task | Licence | Notes |
|---|---|---|---|---|
| 1 | Jordan, Shutty, Wootters, Zalcman, Schmidhuber, King, Isakov, Khattar & Babbush (2025). Optimization by decoded quantum interferometry. *Nature* 646, 831–836. https://doi.org/10.1038/s41586-025-09527-5 | `dqi` | CC BY-NC-ND 4.0 | `dqi-nature-2025.md` |
| 2 | Khattar, Shutty, Gidney, Zalcman, Yosri, Maslov, Babbush & Jordan (2025; v2 2026). Verifiable quantum advantage via optimized DQI circuits. arXiv:2510.10967 | `dqi` | arXiv | `dqi-circuits-2025.md` |
| 3 | Rubin, Berry, Kononov, Malone, Khattar, White, Lee, Neven, Babbush & Baczewski (2024). Quantum computation of stopping power for inertial fusion target design. *PNAS* 121, e2317772121. https://doi.org/10.1073/pnas.2317772121 | `invsqrt` | CC BY-NC-ND 4.0 | `stopping-power-pnas-2024.md` |
| 4 | Reiher, Wiebe, Svore, Wecker & Troyer (2017). Elucidating reaction mechanisms on quantum computers. *PNAS* 114, 7555–7560. https://doi.org/10.1073/pnas.1619152114 | `dfthcsos` | free to read; no Creative Commons licence stated | `femoco-pnas-2017.md` |
| 5 | Low, King, Berry, Han, DePrince, White, Babbush, Somma & Rubin (2025). Fast quantum simulation of electronic structure by spectral amplification. *PRX* 15, 041016. https://doi.org/10.1103/pb2g-j9cw | `dfthcsos` | CC BY 4.0 | `spectral-amplification-prx-2025.md` |
| 0 | Khattar, Rubin, Gidney, Broughton, Low & Babbush (2026). Leveraging verifiable structure in quantum circuits to find more efficient compilations with agentic AI. arXiv:2610.23832 | all three | CC BY 4.0 | `agentic-compilation-2026.md` |
| 6 | Gu, Kemeny, Yelin & Lukin (2026). Discovering state-of-the-art quantum circuits with large language models. arXiv:2610.22367 | all three | CC BY-NC-SA 4.0 | `llm-circuits-2026.md` |

Papers given to our collaborators, one with each brief, are logged
separately in `reading-log.md`.

Each note gives: what the paper does, what bears on our task, numbers to
check against, and open questions. Claims are the papers'; our readings
are labelled **Our reading**.

Paper 0 was not among the five papers the founder brought; it ships with
the competition's data and is on arXiv. It is the competition's own paper
and the place to start: it defines
the three tasks, the reference circuits and the scores. Papers 3, 2 and 5
are where each task comes from, papers 1 and 4 the background.

Paper 6 is not on the reading list either. Paper 0 names it as parallel
work on the same problems, and it describes the search method we mean to
run with our own team of models.

Our copies are text extractions of the PDFs. Formulas and some tables came
out scrambled; the notes say where we rebuilt a table from its numbers,
and those tables deserve a check against the PDF before anything rests on
them.

## Further reading from Google Quantum AI

The [competition reading guide](google-quantum-ai.md) pairs each task's source
paper with sections on arithmetic, workspace or lookup circuits. It includes
full-text links and an [importable bibliography](google-quantum-ai.bib).
