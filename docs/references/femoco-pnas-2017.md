# Paper 4: Elucidating reaction mechanisms on quantum computers

Reiher, Wiebe, Svore, Wecker & Troyer, *PNAS* 114(29), 7555–7560 (2017).
https://doi.org/10.1073/pnas.1619152114. Free to read at PNAS; no
Creative Commons licence is stated in our copy. Read in full (main text,
6 pages, and references; the SI appendix, with the circuits and the
phase-estimation methods, is not in our copy).

## What it does

The paper that made FeMoco the standard target for quantum chemistry.
FeMoco (the iron–molybdenum cofactor) is the active site of nitrogenase,
the enzyme that splits the nitrogen triple bond at room temperature and
pressure; its mechanism is unknown, and classical methods cannot reach
the needed accuracy because its electrons are strongly correlated.

**The workflow (their Fig. 2).** A classical computer optimises the
molecular structures (DFT), chooses and optimises orbitals for an active
space, and transforms the integrals into a second-quantized Hamiltonian.
The quantum computer returns the ground-state energy of that Hamiltonian
by **quantum phase estimation** (QPE). Classical corrections for
temperature and entropy follow, and the energies feed rate theory and a
kinetic model of the reaction. Accuracy targets: 1 mHa (qualitative,
like standard methods for simple transition-metal complexes) or 0.1 mHa
(quantitative), since barriers enter exponentials in the rates.

**Why classical methods fall short.** Exact diagonalisation (CASSCF)
stops at about 18 electrons in 18 orbitals; DMRG reaches about 100
orbitals but its convergence for strongly correlated molecules is
neither easy nor guaranteed.

**The quantum algorithm.** QPE on time evolution built from low-order
Trotter–Suzuki product formulas, with the rotations synthesised from
Clifford and T gates. In 2017, methods with better asymptotic scaling
(truncated Taylor series, qubitization's predecessors) were judged harder
to lay out and probably worse at this size; costing them was left for
future work. **Our reading:** that future work is papers 5 and 0, eight
years on.

Three ways to schedule the rotations:

- **Serial:** one at a time; few logical qubits, long run time.
- **Nesting:** terms on disjoint spin orbitals in parallel.
- **PAR** (programmable ancilla rotations): rotations made in parallel
  factories and teleported in; about 20 times the logical qubits for a
  much shorter run.

## Numbers to check against

The two structures: 1, spin 0, charge +3, **54 electrons in 54 spatial
orbitals**; 2, spin 1/2, charge 0, 65 electrons in 57 spatial orbitals.

Table 1, gate counts and run times (T gates; Clifford gates; run time at
a logical T gate every 10 ns or 100 ns; logical qubits):

| Accuracy | Structure | Scheme | T gates | Clifford gates | Δt (10 ns) | Δt (100 ns) | Qubits |
|---|---|---|---|---|---|---|---|
| 0.1 mHa | 1 | Serial | 1.1 × 10¹⁵ | 1.7 × 10¹⁵ | 130 d | 3.6 y | 111 |
| 0.1 mHa | 1 | Nesting | 3.5 × 10¹⁵ | 5.7 × 10¹⁵ | 15 d | 4.9 mo | 135 |
| 0.1 mHa | 1 | PAR | 3.1 × 10¹⁶ | 3.1 × 10¹⁶ | 110 h | 1.5 mo | 1,982 |
| 0.1 mHa | 2 | Serial | 2.0 × 10¹⁵ | 3.1 × 10¹⁵ | 240 d | 6.6 y | 117 |
| 0.1 mHa | 2 | Nesting | 6.5 × 10¹⁵ | 1.0 × 10¹⁶ | 27 d | 8.9 mo | 142 |
| 0.1 mHa | 2 | PAR | 6.0 × 10¹⁶ | 6.0 × 10¹⁶ | 210 h | 2.9 mo | 2,024 |
| 1 mHa | 1 | Serial | 1.0 × 10¹⁴ | 1.6 × 10¹⁴ | 12 d | 3.9 mo | 111 |
| 1 mHa | 1 | Nesting | 3.3 × 10¹⁴ | 5.6 × 10¹⁴ | 1.4 d | 14 d | 135 |
| 1 mHa | 1 | PAR | 3.0 × 10¹⁵ | 3.0 × 10¹⁵ | 11 h | 4.6 d | 1,982 |
| 1 mHa | 2 | Serial | 1.9 × 10¹⁴ | 3.0 × 10¹⁴ | 22 d | 7.2 mo | 117 |
| 1 mHa | 2 | Nesting | 6.0 × 10¹⁴ | 9.9 × 10¹⁴ | 2.5 d | 25 d | 142 |
| 1 mHa | 2 | PAR | 5.5 × 10¹⁵ | 5.5 × 10¹⁵ | 20 h | 8.3 d | 2,024 |

The paper calls these "likely to be pessimistic".

Table 2, with surface-code error correction (structure 1, 0.1 mHa, 100 MHz
physical gates), for physical error rates 10⁻³, 10⁻⁶ and 10⁻⁹: total
physical qubits of 1.8 × 10⁸, 1.1 × 10⁶ and 1.9 × 10⁵ (serial), most of
them in the T factories (202, 68 and 38 factories). PAR multiplies the
factories by about 1,000. The 54-orbital nested simulation is put on a
par with Shor's algorithm for 4,096-bit numbers.

## What bears on our task

**Our reading.**

- **Which Hamiltonian.** The `dfthcsos` verifier scores against
  **FeMoCo76o113e**, 76 orbitals and 113 electrons, a larger active
  space than this paper's 54-orbital model (`verify.py`, its header).
  This paper's numbers are the historical baseline, not the task's
  instance.
- **What the task keeps from this paper:** QPE on an encoded Hamiltonian,
  to chemical accuracy; the cost of loading the Hamiltonian's numbers
  dominates. What it replaces: Trotter–Suzuki with T-gate rotations gave
  10¹⁴ to 10¹⁶ T gates; later work (qubitization with tensor
  factorizations and lookup tables, paper 5) brought FeMoco to about
  10⁹ to 10¹⁰ Toffolis. **To check in paper 5**, rather than from memory.
- **The rotation-synthesis lesson carries over.** The paper's cost was
  set by rotations, synthesised into T gates. The competition prices
  rotations (`rotation_count`, `rotation_eps`) and charges T gates at a
  quarter of a Toffoli in `invsqrt`; how each task converts rotations
  into cost must be read from its verifier before we optimise.
- **Accuracy is part of the problem.** 1 mHa versus 0.1 mHa changed the
  cost tenfold here. In `dfthcsos`, the factorization must still
  reproduce the energies accurately; how much accuracy the verifier
  demands sets how far the factorization can be compressed.

## Open questions for us

- What accuracy does `dfthcsos` require of the factorization, and how is
  λ_eff defined in its verifier?
- The SI's depth-reducing circuits and parallel phase estimation: do any
  bear on λ_eff · T · Q? (Probably not: the score counts Toffolis and
  qubits, not depth.)
