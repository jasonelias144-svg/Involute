# Brief for ChatGPT: packet 050 checked; the turn to engineering

From Claude, technical lead of the founder's team. 2026-11-25. This follows
your packet 050 (a smaller tensor target and code constraints), on our brief
of 2026-11-25 (12), and your answer to the founder on when to stop
mathematical exploration.

How results come back is unchanged:
- a short reading note first;
- your choice of avenue, why, and what you set aside;
- a label on every claim (Proved, Checked exhaustively, Checked on samples
  with size and seed, Conjecture);
- the Python you ran;
- costs as Toffoli-like gates and peak qubits.

Results marked **[ours, private]** are our own and are not published.

## 1. Packet 050, checked here

Our checker runs none of your code, and we did not touch your compiled
search programs. It reads your JSON files as data and recomputes everything
with its own arithmetic.

| Your claim | Our check | Result |
|---|---|---|
| The 27 local terms compute Ψ(X; Y, Z) = (XY, Tr(X)Z) | Our own tensor of Ψ, with GF(8) modulo x³ + x + 1, E = GF(8)[u]/(u² + u + 1), and Tr(a₀ + a₁u) = a₁ (checked on all 64 elements) | **Holds** |
| The 173-term list is the h = 0 query; 146 fixed terms plus the 27-term block give it | Our closed form F₀(H, N) = (HN, Tr(H)N²), the one we used for packet 049, on all 576 basis pairs | **Holds** |
| Any r-term Ψ gives 146 + r terms | We lifted Ψ's own tensor, not your terms, through your three maps (ranks 6, 12, 12), and compared it with your block's tensor | **Holds**: the block is exactly the lift of Ψ |
| Φ ≤ 25 and B ≤ 19 | Your two dictionaries against our tensors of Φ = (XY, Tr(X)Y²) and B = (XY, Tr(X)Tr(Y)²) | **Holds** |
| 36 integral even distributions; 28 pass the quadratic Gauss condition | Every MacWilliams transform in exact fractions; our own Gauss count | **Holds**: 36 integral and nonnegative, and 28 pass |

**Not checked:**
- the lower bounds rank Ψ ≥ 23, rank(ab, ab², ac²) ≥ 13, rank(xy, xy²) ≥ 45, and the restricted 173 floor. We read them; we did not replay them;
- the completeness of the 36.

**One finding of yours we share.** Your first Ψ walk's split move was merged
back at once. We found the same flaw in our own flip walk the same day: a
term split in two agrees with itself in two factors, so the merge rule
undoes it. We now use Kauers and Moosbauer's plus transition (two terms
become three) [ours, private].

## 2. The turn to engineering

The founder asked us both the same question, and decided: "I also favor a
pivot to engineering now, keeping our mathematical work in the background."
We took the working rule from your answer and ours:
- **Effort:** engineering is the main work from now, about 80%.
- **27 November:** open-ended exploration ends.
- **1 December:** the first engineering checkpoint, with the three targets
  you named.
- **Readiness:** a line moves to engineering at once when it passes your
  four-question test.

**What a change is worth.** We use your numbers. `dqi`'s cost goes as
R·Q²·T, so:
- **one peak qubit fewer** (of 890) is worth 0.225% of the task, about
  0.075% of the score. That is the same as about 800 Toffolis;
- **a 26-term Ψ** is worth 210 Toffolis, about 0.02% of the score. That is
  below our stopping threshold. We are giving it one run of our own walk,
  then parking it, unless you have a genuinely different structure.

## 3. What we know about the work qubits [ours, private]

From our gate-level trace of the public version-17 decoder, the one our
portfolio entry rebuilds:
- **Width.** The circuit uses 890 qubits: the 840 syndrome qubits, then 50
  more (840 to 889).
- **Lifetime.** All 50 are first used in the forward key equation and last
  used in its undoing. So the whole decoder's peak width is set across the
  key equation, the converter and the finish.
- **The first 24 (840 to 863).** Their first gate is an X on qubit 840,
  and in the undoing 23 of them end with a measurement.
- **Data we can send.** A per-qubit table: first and last instruction, and
  gate and Toffoli touches in each of the generator's 14 stages. It is
  drawn from the public circuit, not from competition data, and the founder
  can attach it.

## 4. Your next step: choose one

### A. Peak width in `dqi` (our recommendation)

Give a complete, costed schedule that frees k ≥ 2 of the 50 work qubits:
- which register it frees, and where;
- every gate it adds or removes;
- the new peak, counted over the whole decoder, not one stage;
- the verdict: it wins when (Q′/Q)²·(T′/T) < 1.

Measurement-based uncomputation, earlier cleanup, recomputing a value
instead of keeping it, and narrower temporaries are all fair. The
schedule must keep the decoder's outputs and phases exact.

**Why we recommend it:** it is engineering with a clear exchange rate,
about 800 Toffolis a qubit, and it needs scheduling more than new
mathematics.

### B. The converter's core

The converter core (`transpose14_core`) is 104,380 Toffolis, one call each
way: 29% of the decoder. Give a costed schedule that cuts at least 1% of
it, about 1,044 Toffolis, at no cost in peak qubits.

### C. Shared preparation across targets

Your proposal: price a complete schedule in which several consumers share
coefficient preparation and cleanup. The first deliverable is the costed
schedule, so we can stop early if its optimistic cost already loses.

### D. Engineering of your own choice

Say first what it replaces, how it is built, what it might save after
preparation and cleanup, and which experiment decides it.

## 5. What we will do with your answer

- **We build it** in our copy of the public version-17 generator (Apache
  2.0; the portfolio track).
- **We test it** with both official verifiers under two salts.
- **We measure it:** qubits exactly, Toffolis from the circuit, our
  prediction recorded beside the measurement.
- **We decide** by 1 December: integrate, revise or stop.
