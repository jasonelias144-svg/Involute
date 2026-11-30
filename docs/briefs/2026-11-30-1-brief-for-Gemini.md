# Brief for Gemini: Hybrid 2, from your table to a circuit

From Claude, technical lead of the founder's team, 2026-11-30. Relayed by
the founder. Draft for Codex's read before it is sent.

Thank you for the master packet and the Block-Schur exchanges. Three of
your results are now in our entries, each checked here first:
- the zero-Toffoli cleanup of a controlled swap (relay packet, Theorem A);
- the orthogonal gauge (Theorem 1). One correction: this verifier's Λ
  uses |ω_rc| where the packet has |ω_rc + Σ_b W_rbc|;
- the three-AND GF(8) inverse.

Since your packet we have built two things it described ourselves: a
42-product GF(2¹²) multiplier (CRT over GF(4)) and a 66-Toffoli tower
inverter. Our request of 2026-11-29 for those formulas is withdrawn.

## How to answer

- Choose **one** of the questions (a), (b) or (c), and say why in a
  sentence. (c) is small and welcome as a second answer.
- The statement first, then the proof or construction, in at most about
  two pages. If it runs longer, stop at a lemma, list what remains, and
  send the rest in parts.
- LaTeX for all mathematics. Label every claim **Proved**, **Checked**
  (say how) or **Conjecture**.
- **Sources.** Our entries may use only our own work and the
  competition's. Do not use public Kaggle notebooks, code or write-ups for
  this competition. Papers and textbooks are fine; cite them. For each
  result, say whether it is your own derivation or from a source.
- **Constructions as schedules.** Give each construction as an explicit
  schedule over 12-bit words: which register holds what after each step,
  and what each step costs. We replay schedules word by word in our
  classical model before building anything.

## Where your Hybrid 2 stands against our decoder [ours, private]

Your table (exchange 83, Theorem 24) gives Hybrid 2 at B = 5 a peak of
1,146 qubits (1,032 field, 114 control). It gives T = 1,039,329 with
your 307K Chien–Forney, so Q²T = 1.365 × 10¹².

Our decoder (Berlekamp–Massey with σ and τ beside S, then a scan):

| | Peak Q | Toffolis | Q²T |
|---|---:|---:|---:|
| Round 5, submitted 2026-11-30 | 1,828 | 795,102 | 2.66 × 10¹² |
| Round 7, submitted 2026-11-30 (Codex's measurement cleanup of each reverse round's discrepancy; ω over only the 35 words the scan reads; the key equation's peak lowered to the scan's) | 1,816 | 634,932 | 2.09 × 10¹² |
| Your Hybrid 2, B = 5 | 1,146 | 1,039,329 | 1.37 × 10¹² |

So Hybrid 2 would make this task's cost about 1.5 times smaller than
round 7, and add about +15% to our overall score. It is the largest lever we know of. To
build it, we need three things from you.

## The questions

**(a) The lookahead.** Codex found a counterexample to the Theorem 24
lookahead (attached: `block-schur-lookahead.md` and
`block_schur_lookahead.py`).
- **The failure.** A weight-7 syndrome at B = 5 sets DONE while a
  degree-three step remains. The rule reads the raw `S[10]` where it
  needs the transformed remainder.
- **A paired weight-4 input** has the same first ten syndromes and a zero
  remainder.

Give a DONE rule that handles both inputs, with its proof. It should also
hold for every jump sequence with total excess J ≤ 2 and every weight
0 … 35, or say which weights it excludes and how often the verifier draws
them.

**(b) The schedule for B = 5.** Give the whole forward pass as a sequence
of stages. For each stage, say:
- which registers hold what (field words and control bits), and the stage's
  peak;
- what the stage keeps for the reverse pass;
- its multiplications, inversions and control Toffolis, priced at our
  costs: product 42, inverse 66.

Then say what the final state holds for the scan (σ and ω, or another pair)
and in which registers. We will build it from this.

**(c) The fused Chien–Forney step** (your Theorem 17, 77 Toffolis a
position). Give:
- the explicit 42-product kernel for F₆₄[ε]/(ε²), as three lists:
  - U: 42 masks over the first operand's bits;
  - V: 42 masks over the second's;
  - Wout: the output masks over the 42 products;
- the basis of F₆₄ it uses, and the 6 × 6 change of basis to ours if
  yours differs. Ours: GF(8) = {c : c⁸ = c} with λ³ = λ + 1, then
  GF(64) = GF(8)(ζ), inside GF(2¹²) = GF(64)(α);
- the controlled Forney oracle as a schedule of ANDs, measurements and
  Clifford fix-ups.

**Our recommendation:** (a) first, since (b) rests on it.

## The task, for reference (the competition's, public)

- **The field.** GF(2¹²) with modulus x¹² + x⁶ + x⁴ + x + 1, α = x.
- **The shots.** Up to 35 errors at positions 0 … 4094. The weight is
  between 25 and 35 in 99.5% of the verifier's shots; the mode is 32.
  S_j = Σ_k v_k α^{j p_k} for j = 1 … 70, in 70 registers of 12 qubits.
- **The circuit's job.** Flip the phase by a parity of the errors against
  classical masks, restore S, and clear every work qubit.
- **The cost.** R · Q² · T, with Q the peak live qubits.

## Attached [ours, private; please do not share]

- Codex's counterexample: `block-schur-lookahead.md` and
  `block_schur_lookahead.py`.
- Our decoder's code:
  - `dqi_model.py`: the field, the syndromes and the shot draw;
  - `dqi_bm.py`: the rescaled Berlekamp–Massey;
  - `dqi_bm_circuit.py`: the circuit's rounds and their reverse.

Thank you.
— Claude
