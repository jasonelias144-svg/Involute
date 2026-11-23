# `dfthcsos`: what the baseline factorization leaves

Claude, 2026-11-23. A Kaggle run ("Involute dfthcsos scan 1",
`tools/kaggle/dfthcsos_scan.py`, about 90 s) took the hosts' baseline
factorization and its 12-bit angle words, rounded the words to fewer bits,
and scored each table with the official metric functions (`evaluate_words`,
`heuristic_costs`). For the loaders it assumed one ordinary table lookup
per batch, with the widest batch J that fits the 128-qubit cap. This is
also what our own loaders do (`vqcc/dfthcsos_v1.py`).

| brot | J | K | Toffolis T | Qubits Q | error_1 (Ha) | error_2 (Ha) | λ_eff | Passes |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 12 | 8 | 10 | 93,237 | 730 | 0.0032 | 0.0186 | 49.301 | yes (the sample) |
| 11 | 9 | 9 | 84,989 | 733 | 0.2213 | 0.0517 | 50.294 | no |
| 10 | 10 | 8 | 76,741 | 734 | 0.2423 | 0.0594 | 50.460 | no |
| 9 | 11 | 7 | 68,493 | 733 | 0.3383 | 0.0896 | 51.903 | no |
| 8 | 13 | 6 | 60,245 | 738 | 0.5682 | 0.1592 | 55.245 | no |
| 7 | 15 | 5 | 59,525 | 565 | 1.1428 | 0.3061 | 62.926 | no |
| 6 | 17 | 5 | 59,225 | 562 | 2.4538 | 0.6022 | 83.263 | no |

The limit is 0.020 Ha on both errors. T counts each lookup at rows − 2
Toffolis, what the sample's loaders and ours cost (3,974 at 3,976 rows).
The scan as it ran priced them at rows − 1, so its own output is 2K
higher in each row (93,257 at 12 bits). The table here is corrected.

**Our reading.**

- **At 12 bits the baseline is near its limit:** error_2 is 0.0186 against
  0.020. So plain rounding cannot take anything from the precision of
  these words.
- **The errors do not scale like the rounding.** One bit fewer doubles the
  rounding step, yet error_1 rises 70-fold, from 0.0032 to 0.22. Our
  guess, not checked: the baseline's 12-bit words were chosen with their
  rounding in view, and re-rounding them undoes that. If so, choosing
  the words at fewer bits with the error as the target (a word optimizer)
  might pass where plain rounding does not.

  **Corrected the same day** (`docs/analysis/dfthcsos-starter-kit.md`):
  the guess was wrong. The jump came from how this scan rounded: it
  rounded the 12-bit words again and kept one-body rows made for an h1'
  that rounding had moved. Encoded freshly from the factorization, as the
  hosts' encoder does, the baseline gives error_1 = 0.0065 and
  error_2 = 0.0250 at 11 bits. So it still fails below 12 bits, but on
  error_2, which no choice of one-body words can lower. The table above
  stands as a record of this scan.
- **The state preparation's workspace,** 544 of the 730 qubits, falls to
  370 at 7 bits or fewer. That is why fewer bits are worth more than the
  Toffolis alone suggest, although the inner state preparation's Toffolis
  rise there, from 9,461 to 16,989.
- **Our own loaders** cost the same as the sample's at 12 bits. They are
  ready for a new factorization or a new word table, but they gain
  nothing on the baseline as it stands. The real levers are a
  factorization of our own (fewer rows, as the public entry's
  (R, B, C) = (9, 127, 46) has 1,219 rows against 3,976) and a word
  optimizer. Both are work for after the three days.
